"""Comprobaciones previas al cierre o la firma de un caso real."""

from __future__ import annotations

from forense.domain.errors import NotAuthorizedError
from forense.domain.models import CustodyEvent, ValidationStatus

from .identity import DEV_AUTH_METHOD
from .ledger import Ledger


def development_marks(ledger: Ledger, case_id: str) -> dict[str, list[CustodyEvent]]:
    """Eventos que impiden tratar el caso como real, por motivo."""
    marks: dict[str, list[CustodyEvent]] = {"aprobacion-sin-autenticar": [], "herramienta-sin-validar": []}
    for event in ledger.verified_events(case_id):
        if event.auth_method == DEV_AUTH_METHOD:
            marks["aprobacion-sin-autenticar"].append(event)
        if event.tool is not None and event.tool.validation_status is not ValidationStatus.VALIDADA:
            marks["herramienta-sin-validar"].append(event)
    return marks


def assert_closable_as_real(ledger: Ledger, case_id: str) -> None:
    """Debe llamarse antes de cerrar o firmar un caso real. Falla cerrado."""
    marks = development_marks(ledger, case_id)
    problems = [f"{len(events)} de tipo {reason}" for reason, events in marks.items() if events]
    if problems:
        raise NotAuthorizedError(
            "el caso tiene marcas de desarrollo (" + "; ".join(problems) + "): no puede cerrarse como caso real"
        )
