import hashlib
import io

import pytest

from forense.core.triage import (
    DEFAULT_RULES, TriageRule, prioritize, scan_file_parallel, scan_stream,
)

FILLER = b"\x00" * 37


def image() -> bytes:
    parts = [
        FILLER * 20, b"contacto: ana@example.com ", FILLER * 33,
        b"https://example.org/pago?id=77 ", FILLER * 9,
        b"-----BEGIN RSA PRIVATE KEY-----", FILLER * 41,
        b"wallet 0x52908400098527886E0F7030069857D2E4169EE7 ", FILLER * 5,
        b"Your files have been encrypted", FILLER * 17, b"mimikatz", FILLER * 3,
    ]
    return b"".join(parts)


def summary(hits):
    return [(h.offset, h.rule, h.excerpt) for h in hits]


def test_hash_y_pistas_en_una_sola_pasada():
    data = image()
    copy = io.BytesIO()
    result = scan_stream(io.BytesIO(data), writer=copy)
    assert result.sha256 == hashlib.sha256(data).hexdigest()
    assert result.size_bytes == len(data) and copy.getvalue() == data
    assert {h.rule for h in result.hits} == {
        "correo", "url", "clave_privada", "direccion_eth", "frase_rescate", "mimikatz",
    }
    for hit in result.hits:
        assert data[hit.offset:hit.offset + len(hit.excerpt)] == hit.excerpt


@pytest.mark.parametrize("chunk_size", [64, 67, 128, 251, 1024])
def test_el_resultado_no_depende_del_tamano_de_bloque(chunk_size):
    data = image()
    reference = scan_stream(io.BytesIO(data), chunk_size=1 << 20, overlap=60)
    result = scan_stream(io.BytesIO(data), chunk_size=chunk_size, overlap=60)
    assert summary(result.hits) == summary(reference.hits)
    assert result.sha256 == reference.sha256


def test_coincidencia_partida_entre_dos_bloques():
    rule = TriageRule("marca", rb"MARCADOR-[0-9]{6}", "prueba")
    data = b"a" * 95 + b"MARCADOR-123456" + b"b" * 50
    result = scan_stream(io.BytesIO(data), rules=[rule], chunk_size=100, overlap=32)
    assert summary(result.hits) == [(95, "marca", b"MARCADOR-123456")]


def test_no_hay_duplicados_ni_coincidencias_anidadas():
    data = b"\x00" * 90 + b"usuario.largo@example.com" + b"\x00" * 90
    result = scan_stream(io.BytesIO(data), chunk_size=100, overlap=40)
    assert summary(result.hits) == [(90, "correo", b"usuario.largo@example.com")]


@pytest.mark.parametrize("workers", [1, 3])
def test_paralelo_y_streaming_coinciden(tmp_path, workers):
    data = image() * 6
    path = tmp_path / "disco.dd"
    path.write_bytes(data)
    stream = scan_stream(io.BytesIO(data), chunk_size=1 << 20, overlap=60)
    parallel = scan_file_parallel(path, workers=workers, segment_size=500, overlap=60)
    assert summary(parallel) == summary(stream.hits)


def test_archivo_vacio(tmp_path):
    path = tmp_path / "vacio"
    path.write_bytes(b"")
    assert scan_file_parallel(path) == ()
    assert scan_stream(io.BytesIO(b"")).sha256 == hashlib.sha256(b"").hexdigest()


@pytest.mark.parametrize("chunk,overlap", [(0, 0), (10, 10), (10, 20), (10, -1)])
def test_parametros_invalidos(chunk, overlap):
    with pytest.raises(ValueError):
        scan_stream(io.BytesIO(b"x"), chunk_size=chunk, overlap=overlap)


def test_prioriza_las_regiones_con_mas_peso():
    quiet = b"ana@example.com " + b"\x00" * 984
    hot = b"mimikatz Your files have been encrypted " + b"\x00" * 960
    result = scan_stream(io.BytesIO(quiet + hot))
    ranking = prioritize(result.hits, DEFAULT_RULES, region_size=1000)
    assert [region for region, _, _ in ranking] == [1000, 0]
    assert ranking[0][1] > ranking[1][1]
