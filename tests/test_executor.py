import os
import sys
from pathlib import Path

import pytest

from conftest import IMAGE
from forense.core.executor.analysis import (
    ToolSpec, build_command, collect_outputs, run, run_process,
)
from forense.domain.errors import (
    EvidenceTamperingError, OutputLimitExceededError, ToolExecutionError,
    UnpinnedImageError, UnsafeOutputError,
)

ABC = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def spec(**overrides):
    data = dict(
        tool_name="mmls", tool_version="4.12", image_ref=IMAGE, argv=("mmls", "/evidence/0"),
        evidence_paths=(Path("/boveda/caso1/disco.E01"), Path("/boveda/caso1/ram.mem")),
    )
    data.update(overrides)
    return ToolSpec(**data)


def out_dir_of(command: list[str]) -> Path:
    mounts = [command[i + 1] for i, part in enumerate(command) if part == "-v"]
    return Path(next(m for m in mounts if m.endswith(":/out:rw")).split(":")[0])


@pytest.fixture
def case(tmp_path):
    evidence = tmp_path / "disco.dd"
    evidence.write_bytes(b"evidencia original")
    work = tmp_path / "trabajo"
    work.mkdir()
    return spec(evidence_paths=(evidence,)), work, evidence, tmp_path


# --- construccion del comando -------------------------------------------------

@pytest.mark.parametrize("image", ["sleuthkit", "sleuthkit:latest", "imagen@sha256:basura"])
def test_se_rechaza_imagen_sin_digest_valido(image):
    with pytest.raises(UnpinnedImageError):
        build_command(spec(image_ref=image), Path("/out"))


def test_el_comando_lleva_todas_las_garantias():
    command = build_command(spec(), Path("/trabajo/out"))
    joined = " ".join(command)
    for flag in ("--network none", "--cap-drop ALL", "no-new-privileges",
                 "--memory 4g", "--cpus 2", "--pids-limit 512"):
        assert flag in joined
    assert "--read-only" in command


def test_cada_evidencia_tiene_su_ruta_y_va_en_solo_lectura():
    command = build_command(spec(), Path("/trabajo/out"))
    mounts = [command[i + 1] for i, part in enumerate(command) if part == "-v"]
    assert [m for m in mounts if "/evidence/" in m] == [
        "/boveda/caso1/disco.E01:/evidence/0:ro", "/boveda/caso1/ram.mem:/evidence/1:ro",
    ]
    assert [m for m in mounts if not m.endswith(":ro")] == ["/trabajo/out:/out:rw"]


@pytest.mark.parametrize("path", ["/boveda/a:/etc", "relativa/disco.dd"])
def test_rutas_que_alteran_el_montaje_se_rechazan(path):
    with pytest.raises(ToolExecutionError):
        build_command(spec(evidence_paths=(Path(path),)), Path("/trabajo/out"))


# --- H-01: enlaces simbolicos -------------------------------------------------

@pytest.mark.parametrize("name", ["stdout.bin", "stderr.bin", "resultado.txt"])
def test_un_symlink_creado_por_el_contenedor_no_modifica_el_host(case, name):
    tool, work, _, tmp = case
    outside = tmp / "outside.txt"
    outside.write_text("ORIGINAL")

    def malicious(command, stdout, stderr, timeout, max_log):
        os.symlink(outside, out_dir_of(command) / name)
        stdout.write(b"OVERWRITTEN")
        return 0

    with pytest.raises(UnsafeOutputError):
        run(tool, work, runner=malicious)
    assert outside.read_text() == "ORIGINAL"


def test_el_host_no_escribe_en_el_directorio_del_contenedor(case):
    tool, work, _, _ = case

    def tool_run(command, stdout, stderr, timeout, max_log):
        stdout.write(b"salida")
        (out_dir_of(command) / "tabla.txt").write_bytes(b"abc")
        return 0

    result = run(tool, work, runner=tool_run)
    assert [o.path for o in result.outputs] == ["tabla.txt"]
    assert result.outputs[0].sha256 == ABC
    assert [l.path for l in result.logs] == ["stderr.bin", "stdout.bin"]
    assert (work / "logs" / "stdout.bin").read_bytes() == b"salida"
    assert not (work / "out" / "stdout.bin").exists()


def test_symlink_a_directorio_y_archivos_especiales_se_rechazan(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    os.symlink("/etc", out / "enlace")
    with pytest.raises(UnsafeOutputError):
        collect_outputs(out)
    (out / "enlace").unlink()
    os.mkfifo(out / "tuberia")
    with pytest.raises(UnsafeOutputError):
        collect_outputs(out)


def test_directorio_de_trabajo_con_contenido_o_symlink_se_rechaza(case, tmp_path):
    tool, work, _, _ = case
    (work / "previo").write_text("x")
    with pytest.raises(ToolExecutionError):
        run(tool, work, runner=lambda *a: 0)
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    os.symlink(real, link)
    with pytest.raises(ToolExecutionError):
        run(tool, link, runner=lambda *a: 0)


def test_evidencia_que_es_symlink_se_rechaza(case, tmp_path):
    tool, work, evidence, _ = case
    link = tmp_path / "enlace.dd"
    os.symlink(evidence, link)
    with pytest.raises(ToolExecutionError):
        run(spec(evidence_paths=(link,)), work, runner=lambda *a: 0)


# --- H-02: la evidencia se revalida al final ----------------------------------

def test_evidencia_intacta_registra_hash_antes_y_despues(case):
    tool, work, _, _ = case
    result = run(tool, work, runner=lambda *a: 0)
    assert result.inputs and result.inputs == result.inputs_after


def test_si_la_evidencia_cambia_durante_la_ejecucion_se_falla(case):
    tool, work, evidence, _ = case

    def mutating(command, stdout, stderr, timeout, max_log):
        evidence.write_bytes(b"evidencia alterada")
        return 0

    with pytest.raises(EvidenceTamperingError):
        run(tool, work, runner=mutating)


def test_la_evidencia_se_revalida_aunque_la_herramienta_falle(case):
    tool, work, evidence, _ = case

    def mutating_then_fail(command, stdout, stderr, timeout, max_log):
        evidence.write_bytes(b"evidencia alterada")
        raise ToolExecutionError("fallo")

    with pytest.raises(EvidenceTamperingError):
        run(tool, work, runner=mutating_then_fail)


# --- M-13: comportamiento de run() --------------------------------------------

def test_codigo_de_salida_distinto_de_cero_se_registra(case):
    tool, work, _, _ = case
    assert run(tool, work, runner=lambda *a: 3).exit_code == 3


def test_el_fallo_de_la_herramienta_se_propaga(case):
    tool, work, _, _ = case

    def failing(*args):
        raise ToolExecutionError("se excedio el tiempo limite")

    with pytest.raises(ToolExecutionError, match="tiempo limite"):
        run(tool, work, runner=failing)


def test_salidas_por_encima_del_limite_se_rechazan(case):
    tool, work, evidence, _ = case

    def big(command, stdout, stderr, timeout, max_log):
        (out_dir_of(command) / "grande.bin").write_bytes(b"x" * 2048)
        return 0

    with pytest.raises(OutputLimitExceededError):
        run(spec(evidence_paths=(evidence,), max_output_bytes=1024), work, runner=big)


# --- M-08: proceso real (sin contenedor) con limites --------------------------

def logs(tmp_path):
    return open(tmp_path / "o", "wb"), open(tmp_path / "e", "wb")


def test_run_process_corta_por_tamano_de_salida(tmp_path):
    out, err = logs(tmp_path)
    flood = [sys.executable, "-c", "import sys\nwhile True: sys.stdout.write('x' * 65536)"]
    with out, err, pytest.raises(OutputLimitExceededError):
        run_process(flood, out, err, timeout=30, max_log_bytes=1_000_000)


def test_run_process_corta_por_tiempo(tmp_path):
    out, err = logs(tmp_path)
    sleeper = [sys.executable, "-c", "import time; time.sleep(60)"]
    with out, err, pytest.raises(ToolExecutionError, match="tiempo limite"):
        run_process(sleeper, out, err, timeout=1, max_log_bytes=1_000_000)


def test_run_process_devuelve_el_codigo_y_la_salida_en_bytes(tmp_path):
    out, err = logs(tmp_path)
    cmd = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\x00\\xff'); sys.exit(4)"]
    with out, err:
        assert run_process(cmd, out, err, timeout=30, max_log_bytes=1000) == 4
    assert (tmp_path / "o").read_bytes() == b"\x00\xff"


def test_run_process_sin_ejecutable(tmp_path):
    out, err = logs(tmp_path)
    with out, err, pytest.raises(ToolExecutionError):
        run_process(["/no/existe/podman"], out, err, timeout=5, max_log_bytes=1000)
