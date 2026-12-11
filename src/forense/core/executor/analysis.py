"""Ejecutor de analisis: herramientas en contenedores aislados. Ver docs/05-ejecutores.md.

Garantias implementadas y probadas con un proceso simulado:
- el host nunca escribe dentro del directorio que controla el contenedor (H-01);
- la recoleccion de salidas rechaza enlaces simbolicos y archivos especiales (H-01);
- la evidencia se hashea antes y despues, y se falla si cambio (H-02);
- stdout/stderr van a disco con limite de tamano, no a memoria (M-08);
- limites de memoria, CPU y procesos en el comando (M-08).

POR CONSTRUIR / SIN PROBAR: ejecucion con Podman real, perfil seccomp, cuota de disco
del directorio de salida durante la ejecucion, registro automatico en la bitacora.
"""

from __future__ import annotations

import os
import stat
import subprocess
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

from pydantic import BaseModel, ConfigDict, Field

from forense.domain.canonical import sha256_fd
from forense.domain.errors import (
    EvidenceTamperingError,
    OutputLimitExceededError,
    ToolExecutionError,
    UnsafeOutputError,
)
from forense.domain.images import parse_image_ref
from forense.domain.models import FileHash, ToolRun, ValidationStatus

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)

Runner = Callable[[list[str], BinaryIO, BinaryIO, int, int], int]


class ToolSpec(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    tool_name: str
    tool_version: str
    image_ref: str
    argv: tuple[str, ...]
    validation_status: ValidationStatus = ValidationStatus.SIN_VALIDAR
    evidence_paths: tuple[Path, ...] = ()
    timeout_seconds: int = Field(default=3600, gt=0)
    max_log_bytes: int = Field(default=256 * 1024 * 1024, gt=0)
    max_output_bytes: int = Field(default=50 * 1024**3, gt=0)
    memory: str = "4g"
    cpus: str = "2"
    pids_limit: int = Field(default=512, gt=0)
    tmpfs_size: str = "1g"


def build_command(
    spec: ToolSpec, output_dir: Path, runtime: str = "podman", name: str | None = None
) -> list[str]:
    """Funcion pura: arma el comando del contenedor con todas las garantias."""
    parse_image_ref(spec.image_ref)
    for path in (*spec.evidence_paths, output_dir):
        if ":" in str(path) or not Path(path).is_absolute():
            raise ToolExecutionError(f"ruta no admitida para montaje: {path}")
    command = [
        runtime, "run", "--rm",
        "--network", "none",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", spec.memory,
        "--cpus", spec.cpus,
        "--pids-limit", str(spec.pids_limit),
        "--tmpfs", f"/tmp:rw,noexec,nosuid,size={spec.tmpfs_size}",
    ]
    if name:
        command += ["--name", name]
    for index, path in enumerate(spec.evidence_paths):
        command += ["-v", f"{path}:/evidence/{index}:ro"]
    command += ["-v", f"{output_dir}:/out:rw", spec.image_ref, *spec.argv]
    return command


def _hash_regular_file(path: Path, label: str) -> FileHash:
    """Abre sin seguir enlaces y exige archivo regular; hashea por el descriptor abierto."""
    try:
        fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC)
    except OSError as error:
        raise UnsafeOutputError(f"no se pudo abrir de forma segura {label}: {error}") from error
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise UnsafeOutputError(f"{label} no es un archivo regular")
        digest, size = sha256_fd(fd)
    finally:
        os.close(fd)
    return FileHash(path=label, sha256=digest, size_bytes=size)


def hash_inputs(paths: tuple[Path, ...]) -> tuple[FileHash, ...]:
    hashes = []
    for path in paths:
        try:
            hashes.append(_hash_regular_file(path, str(path)))
        except UnsafeOutputError as error:
            raise ToolExecutionError(f"evidencia no admitida: {error}") from error
    return tuple(hashes)


def collect_outputs(output_dir: Path, max_total_bytes: int | None = None) -> tuple[FileHash, ...]:
    """Inventario de salidas. Falla cerrado ante enlaces simbolicos o archivos especiales."""
    if stat.S_ISLNK(os.lstat(output_dir).st_mode):
        raise UnsafeOutputError("el directorio de salida es un enlace simbolico")
    results: list[FileHash] = []
    total = 0
    for root, dirnames, filenames in os.walk(output_dir, followlinks=False):
        dirnames.sort()
        for entry in dirnames:
            if not stat.S_ISDIR(os.lstat(Path(root) / entry).st_mode):
                raise UnsafeOutputError(f"salida no admitida (enlace o especial): {entry}")
        for entry in sorted(filenames):
            path = Path(root) / entry
            label = str(path.relative_to(output_dir))
            if not stat.S_ISREG(os.lstat(path).st_mode):
                raise UnsafeOutputError(f"salida no admitida (enlace o especial): {label}")
            item = _hash_regular_file(path, label)
            total += item.size_bytes
            if max_total_bytes is not None and total > max_total_bytes:
                raise OutputLimitExceededError("las salidas exceden el limite de tamano")
            results.append(item)
    return tuple(sorted(results, key=lambda item: item.path))


def run_process(
    command: list[str], stdout: BinaryIO, stderr: BinaryIO, timeout: int, max_log_bytes: int
) -> int:
    """Ejecuta sin shell, con salida directa a disco, limite de tamano y tiempo."""
    try:
        process = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, shell=False
        )
    except OSError as error:
        raise ToolExecutionError(f"no se pudo lanzar {command[0]}: {error}") from error
    deadline = time.monotonic() + timeout
    while True:
        try:
            return process.wait(timeout=0.1)
        except subprocess.TimeoutExpired:
            pass
        too_big = max(os.fstat(stdout.fileno()).st_size, os.fstat(stderr.fileno()).st_size)
        if too_big > max_log_bytes or time.monotonic() > deadline:
            process.kill()
            process.wait()
            if too_big > max_log_bytes:
                raise OutputLimitExceededError("stdout/stderr exceden el limite de tamano")
            raise ToolExecutionError(f"se excedio el tiempo limite de {timeout} s")


def _create_exclusive(path: Path) -> BinaryIO:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC, 0o600)
    return os.fdopen(fd, "wb")


def run(
    spec: ToolSpec, work_dir: Path, runtime: str = "podman", runner: Runner = run_process
) -> ToolRun:
    """Ejecuta la herramienta dentro de work_dir (debe existir y estar vacio).

    work_dir/out   -> unico directorio montado con escritura en el contenedor.
    work_dir/logs  -> stdout y stderr; solo lo toca el host, el contenedor no lo ve.
    """
    work_dir = Path(work_dir)
    mode = os.lstat(work_dir).st_mode
    if not stat.S_ISDIR(mode) or any(work_dir.iterdir()):
        raise ToolExecutionError("el directorio de trabajo debe ser un directorio real y vacio")
    work_dir = work_dir.resolve(strict=True)
    out_dir, logs_dir = work_dir / "out", work_dir / "logs"
    out_dir.mkdir(mode=0o700)
    logs_dir.mkdir(mode=0o700)

    name = f"forense-{uuid.uuid4().hex}"
    command = build_command(spec, out_dir, runtime, name)
    inputs = hash_inputs(spec.evidence_paths)
    started = datetime.now(timezone.utc)
    failure: ToolExecutionError | None = None
    exit_code = -1
    with _create_exclusive(logs_dir / "stdout.bin") as out, _create_exclusive(
        logs_dir / "stderr.bin"
    ) as err:
        try:
            exit_code = runner(command, out, err, spec.timeout_seconds, spec.max_log_bytes)
        except ToolExecutionError as error:
            failure = error
            _kill_container(runtime, name)
    finished = datetime.now(timezone.utc)

    # La evidencia se revalida siempre, tambien cuando la herramienta fallo.
    inputs_after = hash_inputs(spec.evidence_paths)
    if inputs_after != inputs:
        raise EvidenceTamperingError(
            "la evidencia cambio durante la ejecucion: " + _describe_changes(inputs, inputs_after)
        ) from failure
    if failure is not None:
        raise failure

    return ToolRun(
        tool_name=spec.tool_name,
        tool_version=spec.tool_version,
        image_ref=spec.image_ref,
        validation_status=spec.validation_status,
        argv=spec.argv,
        inputs=inputs,
        inputs_after=inputs_after,
        outputs=collect_outputs(out_dir, spec.max_output_bytes),
        logs=collect_outputs(logs_dir),
        exit_code=exit_code,
        started_at=started,
        finished_at=finished,
    )


def _describe_changes(before: tuple[FileHash, ...], after: tuple[FileHash, ...]) -> str:
    return "; ".join(
        f"{b.path}: {b.sha256} -> {a.sha256}" for b, a in zip(before, after) if b != a
    )


def _kill_container(runtime: str, name: str) -> None:
    """Mejor esfuerzo: matar al cliente no siempre detiene el contenedor."""
    try:
        subprocess.run(
            [runtime, "kill", name], stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return
