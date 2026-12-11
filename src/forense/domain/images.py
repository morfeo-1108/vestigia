"""Referencias de imagen de contenedor. Unico validador, usado por modelo, ejecutor y catalogo."""

from __future__ import annotations

import re

from .errors import UnpinnedImageError

_IMAGE_REF = re.compile(
    r"^(?P<name>[a-z0-9]+(?:[._/-][a-z0-9]+)*(?::[0-9]+(?:/[a-z0-9]+(?:[._/-][a-z0-9]+)*)+)?)"
    r"@sha256:(?P<digest>[0-9a-f]{64})$"
)


def parse_image_ref(image_ref: str) -> tuple[str, str]:
    """Devuelve (nombre, digest). Exige nombre@sha256:<64 hex> exacto, sin tag ni sufijos."""
    match = _IMAGE_REF.fullmatch(image_ref) if isinstance(image_ref, str) else None
    if match is None:
        raise UnpinnedImageError(
            f"referencia de imagen invalida: {image_ref!r} (se exige nombre@sha256:<64 hex>)"
        )
    return match["name"], match["digest"]
