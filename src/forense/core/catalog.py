"""Catalogo de herramientas. Resolucion cerrada: lo que no esta validado no se ejecuta."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from forense.domain.errors import ToolNotValidatedError, UnpinnedImageError
from forense.domain.images import parse_image_ref
from forense.domain.models import ValidationStatus

from .executor.analysis import ToolSpec

TOOL_KINDS = {"contenedor", "adquisicion", "sandbox", "remota", "servicio"}


class ToolEntry(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    nombre: str
    tipo: str
    version: str = ""
    imagen: str = ""
    validada: bool = False
    informe_validacion: str = ""


class ToolCatalog:
    def __init__(self, entries: list[ToolEntry]) -> None:
        names = [entry.nombre for entry in entries]
        if len(names) != len(set(names)):
            raise ValueError("el catalogo tiene herramientas repetidas")
        for entry in entries:
            if entry.tipo not in TOOL_KINDS:
                raise ValueError(f"{entry.nombre}: tipo desconocido {entry.tipo!r}")
        self._entries = {entry.nombre: entry for entry in entries}

    @classmethod
    def load(cls, path: Path) -> "ToolCatalog":
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls([ToolEntry(**item) for item in data["herramientas"]])

    def names(self) -> set[str]:
        return set(self._entries)

    def resolve(
        self, nombre: str, environ: Mapping[str, str] | None = None
    ) -> tuple[ToolEntry, ValidationStatus]:
        """Devuelve la herramienta y su estado si puede usarse en analisis. Falla cerrado.

        Version e imagen por digest son obligatorias SIEMPRE. Sin informe de validacion
        aprobado solo se permite con FORENSE_MODO=desarrollo, y la ejecucion queda marcada
        como "herramienta-sin-validar" en el ToolRun y en la bitacora.
        """
        environ = os.environ if environ is None else environ
        entry = self._entries.get(nombre)
        if entry is None:
            raise ToolNotValidatedError(f"{nombre}: no esta en el catalogo")
        if entry.tipo != "contenedor":
            raise ToolNotValidatedError(f"{nombre}: no es una herramienta de analisis")
        try:
            parse_image_ref(entry.imagen)
        except UnpinnedImageError as error:
            raise ToolNotValidatedError(f"{nombre}: sin digest valido") from error
        if not entry.version:
            raise ToolNotValidatedError(f"{nombre}: sin version")
        if entry.validada and entry.informe_validacion:
            return entry, ValidationStatus.VALIDADA
        if environ.get("FORENSE_MODO") == "desarrollo":
            return entry, ValidationStatus.SIN_VALIDAR
        raise ToolNotValidatedError(f"{nombre}: sin informe de validacion aprobado")

    def spec(
        self,
        nombre: str,
        argv: tuple[str, ...],
        evidence_paths: tuple[Path, ...] = (),
        environ: Mapping[str, str] | None = None,
        **limits,
    ) -> ToolSpec:
        """Unica via prevista para que el orquestador obtenga un ToolSpec."""
        entry, status = self.resolve(nombre, environ)
        return ToolSpec(
            tool_name=entry.nombre, tool_version=entry.version, image_ref=entry.imagen,
            validation_status=status, argv=argv, evidence_paths=evidence_paths, **limits,
        )
