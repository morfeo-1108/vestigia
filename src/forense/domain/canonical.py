"""Canonicalizacion y hashing. Unico lugar donde se calcula un hash de datos estructurados."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64
MAX_CHUNK_SIZE = 64 * 1024 * 1024


def _check_json_tree(data: Any, where: str = "$") -> None:
    """Solo se admite JSON puro: claves de texto y sin flotantes.

    Sin esto, {1: "a"} y {"1": "a"} producirian los mismos bytes.
    """
    if data is None or isinstance(data, (str, bool, int)):
        return
    if isinstance(data, float):
        raise TypeError(f"{where}: no se admiten flotantes en datos canonicos")
    if isinstance(data, (list, tuple)):
        for index, item in enumerate(data):
            _check_json_tree(item, f"{where}[{index}]")
        return
    if isinstance(data, dict):
        for key, value in data.items():
            if not isinstance(key, str):
                raise TypeError(f"{where}: la clave {key!r} no es texto")
            _check_json_tree(value, f"{where}.{key}")
        return
    raise TypeError(f"{where}: tipo no canonico {type(data).__name__}")


def canonical_json(data: Any) -> bytes:
    """JSON determinista: claves ordenadas, sin espacios, UTF-8."""
    _check_json_tree(data)
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_canonical(data: Any) -> str:
    return sha256_bytes(canonical_json(data))


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Hash de un archivo por bloques (sirve para imagenes de muchos GB)."""
    if not 0 < chunk_size <= MAX_CHUNK_SIZE:
        raise ValueError(f"chunk_size debe estar entre 1 y {MAX_CHUNK_SIZE}")
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_fd(fd: int, chunk_size: int = 1024 * 1024) -> tuple[str, int]:
    """Hash y tamano leyendo de un descriptor ya abierto (no vuelve a resolver la ruta)."""
    if not 0 < chunk_size <= MAX_CHUNK_SIZE:
        raise ValueError(f"chunk_size debe estar entre 1 y {MAX_CHUNK_SIZE}")
    digest = hashlib.sha256()
    size = 0
    while chunk := os.read(fd, chunk_size):
        digest.update(chunk)
        size += len(chunk)
    return digest.hexdigest(), size
