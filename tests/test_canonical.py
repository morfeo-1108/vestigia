import pytest

from forense.domain.canonical import canonical_json, sha256_canonical, sha256_file

ABC = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_el_orden_de_claves_no_cambia_el_hash():
    assert sha256_canonical({"a": 1, "b": 2}) == sha256_canonical({"b": 2, "a": 1})


def test_sin_ambiguedad_entre_campos():
    assert sha256_canonical({"x": "ab", "y": "c"}) != sha256_canonical({"x": "a", "y": "bc"})


def test_forma_canonica():
    assert canonical_json({"b": "ñ", "a": [1, 2]}) == '{"a":[1,2],"b":"ñ"}'.encode("utf-8")


def test_hash_de_archivo(tmp_path):
    path = tmp_path / "f.bin"
    path.write_bytes(b"abc")
    assert sha256_file(path) == ABC
    assert sha256_file(path, chunk_size=1) == ABC


# M-02
@pytest.mark.parametrize("chunk_size", [0, -1, -1024, 10**12])
def test_chunk_size_invalido_se_rechaza(tmp_path, chunk_size):
    path = tmp_path / "f.bin"
    path.write_bytes(b"abc")
    with pytest.raises(ValueError):
        sha256_file(path, chunk_size=chunk_size)


# L-02
@pytest.mark.parametrize(
    "data", [{1: "a"}, {"a": {2: "b"}}, {"a": 1.5}, {"a": {1, 2}}, {"a": b"x"}, {None: 1}]
)
def test_solo_se_canonicaliza_json_puro(data):
    with pytest.raises(TypeError):
        canonical_json(data)
