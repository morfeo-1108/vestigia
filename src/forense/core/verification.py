"""Verificacion determinista de hallazgos y dictamen. Ver docs/12-verificacion-determinista.md.

Antes de la puerta A4 (y de nuevo sobre el dictamen antes de A5) se comprueba por
programa, sin IA, que cada dato verificable citado en un texto exista literalmente en la
salida cruda de una herramienta. Lo que no aparece se marca como NO RESPALDADO.

Esto no demuestra que la interpretacion sea correcta: solo que los datos citados no
fueron inventados ni alterados al redactar.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

CHUNK = 1024 * 1024

# Orden: los patrones mas especificos primero; un tramo ya reconocido no se reutiliza.
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("url", re.compile(r"\b(?:https?|ftp)://[^\s<>\"'`\)\]]+", re.I)),
    ("correo", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("sha256", re.compile(r"\b[0-9a-fA-F]{64}\b")),
    ("sha1", re.compile(r"\b[0-9a-fA-F]{40}\b")),
    ("md5", re.compile(r"\b[0-9a-fA-F]{32}\b")),
    ("direccion_eth", re.compile(r"\b0x[0-9a-fA-F]{40}\b")),
    ("direccion_btc", re.compile(r"\b(?:bc1[ac-hj-np-z02-9]{11,71}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})\b")),
    ("onion", re.compile(r"\b[a-z2-7]{56}\.onion\b")),
    ("fecha_hora", re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?")),
    ("ipv4", re.compile(r"(?<!\d)(?<!\d\.)(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?!\d)(?!\.\d)")),
    ("mac", re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")),
    ("ruta_windows", re.compile(r"\b[A-Za-z]:\\(?:[^\\/:*?\"<>|\r\n\s]+\\)*[^\\/:*?\"<>|\r\n\s]+")),
    ("clave_registro", re.compile(r"\bHK(?:LM|CU|CR|U|CC|EY_[A-Z_]+)\\[^\s\"']+")),
    ("ruta_unix", re.compile(r"(?<![\w.:/])/(?:[\w.@+-]+/)+[\w.@+-]+")),
)
_CASE_INSENSITIVE = {"sha256", "sha1", "md5", "direccion_eth", "mac"}
_TRAILING = ".,;:!?)]}'\""


@dataclass(frozen=True)
class Indicator:
    kind: str
    value: str


@dataclass(frozen=True)
class Location:
    source: str
    offset: int
    encoding: str


@dataclass(frozen=True)
class IndicatorResult:
    indicator: Indicator
    locations: tuple[Location, ...]

    @property
    def supported(self) -> bool:
        return bool(self.locations)


@dataclass(frozen=True)
class VerificationReport:
    results: tuple[IndicatorResult, ...]
    sources: tuple[str, ...] = field(default=())

    @property
    def supported(self) -> tuple[Indicator, ...]:
        return tuple(r.indicator for r in self.results if r.supported)

    @property
    def unsupported(self) -> tuple[Indicator, ...]:
        return tuple(r.indicator for r in self.results if not r.supported)

    @property
    def fully_supported(self) -> bool:
        """Falso si no hay nada verificable: un texto sin datos concretos no se da por bueno."""
        return bool(self.results) and not self.unsupported


def extract_indicators(text: str) -> tuple[Indicator, ...]:
    """Extrae los datos verificables de un texto, sin duplicados y en orden de aparicion."""
    taken: list[tuple[int, int]] = []
    found: list[tuple[int, Indicator]] = []
    for kind, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            value = match.group().rstrip(_TRAILING)
            start, end = match.start(), match.start() + len(value)
            if not value or any(start < e and s < end for s, e in taken):
                continue
            taken.append((start, end))
            found.append((start, Indicator(kind, value)))
    seen: set[Indicator] = set()
    ordered: list[Indicator] = []
    for _, indicator in sorted(found, key=lambda item: item[0]):
        if indicator not in seen:
            seen.add(indicator)
            ordered.append(indicator)
    return tuple(ordered)


def _needles(indicator: Indicator) -> list[tuple[bytes, str]]:
    """Formas en bytes a buscar: UTF-8 y UTF-16LE (salida habitual de herramientas Windows)."""
    variants = {indicator.value}
    if indicator.kind in _CASE_INSENSITIVE:
        variants |= {indicator.value.lower(), indicator.value.upper()}
    if indicator.kind == "fecha_hora":
        variants |= {indicator.value.replace("T", " "), indicator.value.replace(" ", "T")}
    needles = []
    for variant in sorted(variants):
        needles.append((variant.encode("utf-8"), "utf-8"))
        needles.append((variant.encode("utf-16-le"), "utf-16-le"))
    return needles


def _search_file(path: Path, needles: list[tuple[bytes, str]]) -> dict[int, int]:
    """Una pasada por el archivo. Devuelve {indice de aguja: primer offset}."""
    overlap = max(len(needle) for needle, _ in needles) - 1
    hits: dict[int, int] = {}
    tail = b""
    position = 0
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            window = tail + chunk
            base = position - len(tail)
            for index, (needle, _) in enumerate(needles):
                if index not in hits:
                    at = window.find(needle)
                    if at != -1:
                        hits[index] = base + at
            if len(hits) == len(needles):
                break
            position += len(chunk)
            tail = window[-overlap:] if overlap else b""
    return hits


def verify_text(text: str, sources: Mapping[str, Path]) -> VerificationReport:
    """Comprueba que cada dato verificable de `text` exista literalmente en alguna fuente.

    `sources` son las salidas crudas de herramientas (etiqueta -> archivo) ya registradas
    en la bitacora. La busqueda es literal, por bytes; no interviene ningun modelo.
    """
    indicators = extract_indicators(text)
    per_indicator = [(_needles(i)) for i in indicators]
    flat = [needle for needles in per_indicator for needle in needles]
    locations: list[list[Location]] = [[] for _ in indicators]
    if flat:
        for label, path in sources.items():
            hits = _search_file(Path(path), flat)
            cursor = 0
            for position, needles in enumerate(per_indicator):
                for offset_index in range(cursor, cursor + len(needles)):
                    if offset_index in hits:
                        locations[position].append(
                            Location(label, hits[offset_index], flat[offset_index][1])
                        )
                        break
                cursor += len(needles)
    return VerificationReport(
        results=tuple(
            IndicatorResult(indicator, tuple(found))
            for indicator, found in zip(indicators, locations)
        ),
        sources=tuple(sources),
    )
