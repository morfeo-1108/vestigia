"""Triage por streaming y en paralelo. Ver docs/13-triage.md.

Dos usos:
- scan_stream: durante la adquisicion, en la misma pasada que calcula el hash, para
  saber que priorizar sin esperar a que termine la imagen.
- scan_file_parallel: sobre una imagen ya adquirida, repartida entre procesos.

Lo que produce son PISTAS para priorizar el trabajo, no hallazgos. Una pista solo llega
al dictamen si despues una herramienta validada la confirma y el perito la aprueba en A4.
"""

from __future__ import annotations

import hashlib
import os
import re
from collections import Counter
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

DEFAULT_CHUNK = 4 * 1024 * 1024
DEFAULT_OVERLAP = 4096
EXCERPT = 96


@dataclass(frozen=True)
class TriageRule:
    name: str
    pattern: bytes
    category: str
    weight: int = 1

    def compiled(self) -> re.Pattern[bytes]:
        return re.compile(self.pattern)


@dataclass(frozen=True, order=True)
class TriageHit:
    offset: int
    rule: str
    category: str
    length: int
    excerpt: bytes


@dataclass(frozen=True)
class StreamResult:
    sha256: str
    size_bytes: int
    hits: tuple[TriageHit, ...]


DEFAULT_RULES: tuple[TriageRule, ...] = (
    TriageRule("correo", rb"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,255}\.[A-Za-z]{2,24}", "identidad"),
    TriageRule("url", rb"https?://[\x21-\x7e]{4,200}", "red"),
    TriageRule("onion", rb"[a-z2-7]{56}\.onion", "red", 5),
    TriageRule("direccion_eth", rb"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])", "cripto", 3),
    TriageRule("direccion_btc_bech32", rb"bc1[ac-hj-np-z02-9]{11,71}", "cripto", 3),
    TriageRule("clave_privada", rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "credenciales", 5),
    TriageRule("frase_rescate", rb"(?i)your files (?:have been|are) encrypted", "ransomware", 8),
    TriageRule("mimikatz", rb"(?i)mimikatz|sekurlsa::", "herramienta_ataque", 8),
    TriageRule("powershell_codificado", rb"(?i)powershell(?:\.exe)?[^\r\n]{0,80}-e(?:nc|ncodedcommand)?\s+[A-Za-z0-9+/=]{40,}", "ejecucion", 6),
    TriageRule("webshell_php", rb"(?i)eval\s*\(\s*base64_decode\s*\(", "webshell", 7),
    TriageRule("borrado_seguro", rb"(?i)sdelete|bleachbit|ccleaner|shred -", "antiforense", 4),
    TriageRule("tor_browser", rb"(?i)tor browser|torbrowser", "red", 3),
)


def _validate(chunk_size: int, overlap: int) -> None:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("se exige chunk_size > 0 y 0 <= overlap < chunk_size")


Compiled = list[tuple[TriageRule, re.Pattern[bytes]]]


def _hit(rule: TriageRule, base: int, match: re.Match[bytes]) -> TriageHit:
    return TriageHit(
        base + match.start(), rule.name, rule.category,
        match.end() - match.start(), match.group()[:EXCERPT],
    )


def _drop_nested(hits: Iterable[TriageHit]) -> tuple[TriageHit, ...]:
    """Descarta coincidencias que empiezan dentro de otra anterior de la misma regla.

    Aparecen cuando una ventana empieza en mitad de una coincidencia real.
    """
    covered: dict[str, int] = {}
    kept: list[TriageHit] = []
    for hit in sorted(set(hits)):
        if hit.offset < covered.get(hit.rule, 0):
            continue
        covered[hit.rule] = hit.offset + hit.length
        kept.append(hit)
    return tuple(kept)


def scan_stream(
    reader: BinaryIO,
    rules: Iterable[TriageRule] = DEFAULT_RULES,
    chunk_size: int = DEFAULT_CHUNK,
    overlap: int = DEFAULT_OVERLAP,
    writer: BinaryIO | None = None,
) -> StreamResult:
    """Lee una sola vez: calcula SHA-256, copia a `writer` si se indica y busca pistas.

    Limite conocido: una coincidencia mas larga que `overlap` que cruce el limite de un
    bloque queda truncada. El triage prioriza; nunca sustituye al analisis completo.
    """
    _validate(chunk_size, overlap)
    compiled: Compiled = [(rule, rule.compiled()) for rule in rules]
    digest = hashlib.sha256()
    hits: list[TriageHit] = []
    covered: dict[str, int] = {}
    tail = b""
    position = 0
    chunk = reader.read(chunk_size)
    while chunk:
        following = reader.read(chunk_size)
        digest.update(chunk)
        if writer is not None:
            writer.write(chunk)
        window = tail + chunk
        base = position - len(tail)
        window_end = base + len(window)
        for rule, pattern in compiled:
            for match in pattern.finditer(window):
                hit = _hit(rule, base, match)
                if hit.offset < covered.get(rule.name, 0):
                    continue  # ya vista, o empieza dentro de una coincidencia anterior
                touches_end = hit.offset + hit.length == window_end
                if following and touches_end and hit.offset >= window_end - overlap:
                    continue  # puede estar cortada: se resolvera completa en la ventana siguiente
                covered[rule.name] = hit.offset + hit.length
                hits.append(hit)
        position += len(chunk)
        tail = window[-overlap:] if overlap else b""
        chunk = following
    return StreamResult(digest.hexdigest(), position, tuple(sorted(hits)))


def _scan_segment(args: tuple[str, int, int, int, tuple[TriageRule, ...]]) -> list[TriageHit]:
    path, start, end, overlap, rules = args
    with open(path, "rb") as handle:
        handle.seek(start)
        window = handle.read(end - start + overlap)
    return [
        hit
        for rule in rules
        for match in rule.compiled().finditer(window)
        if (hit := _hit(rule, start, match)).offset < end
    ]


def scan_file_parallel(
    path: Path,
    rules: Iterable[TriageRule] = DEFAULT_RULES,
    workers: int | None = None,
    segment_size: int = 64 * 1024 * 1024,
    overlap: int = DEFAULT_OVERLAP,
) -> tuple[TriageHit, ...]:
    """Reparte el archivo en segmentos y los analiza en procesos separados."""
    _validate(segment_size, overlap)
    rules = tuple(rules)
    size = os.path.getsize(path)
    jobs = [
        (str(path), start, min(start + segment_size, size), overlap, rules)
        for start in range(0, size, segment_size)
    ]
    if not jobs:
        return ()
    if workers == 1 or len(jobs) == 1:
        results = [_scan_segment(job) for job in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_scan_segment, jobs))
    return _drop_nested(hit for batch in results for hit in batch)


def prioritize(
    hits: Iterable[TriageHit], rules: Iterable[TriageRule] = DEFAULT_RULES,
    region_size: int = 1024 * 1024 * 1024,
) -> list[tuple[int, int, dict[str, int]]]:
    """Ordena regiones de la imagen por peso de sus pistas: (inicio_region, puntaje, conteo)."""
    weights = {rule.name: rule.weight for rule in rules}
    score: Counter[int] = Counter()
    detail: dict[int, Counter[str]] = {}
    for hit in hits:
        region = hit.offset // region_size * region_size
        score[region] += weights.get(hit.rule, 1)
        detail.setdefault(region, Counter())[hit.category] += 1
    return [(region, points, dict(detail[region])) for region, points in score.most_common()]
