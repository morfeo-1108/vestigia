"""Bitacora inmutable: cadena de eventos por caso. Ver docs/02-evento-custodia.md."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Protocol

from forense.domain.canonical import GENESIS_HASH
from forense.domain.errors import ChainBrokenError
from forense.domain.models import CustodyEvent, CustodyEventDraft

Sealer = Callable[[CustodyEvent | None], CustodyEvent]


class LedgerRepository(Protocol):
    """Almacenamiento solo-anadir.

    append_atomic debe leer la cabeza y escribir el nuevo evento como una sola operacion
    indivisible para el caso, sin importar cuantas instancias de Ledger compartan el
    repositorio. En PostgreSQL: una transaccion con bloqueo por caso (por construir).
    """

    def append_atomic(self, case_id: str, seal: Sealer) -> CustodyEvent: ...
    def all(self, case_id: str) -> list[CustodyEvent]: ...


class InMemoryLedgerRepository:
    """Solo para pruebas y desarrollo. No persiste nada: no sirve para casos."""

    def __init__(self) -> None:
        self._events: dict[str, list[CustodyEvent]] = {}
        self._lock = threading.Lock()

    def append_atomic(self, case_id: str, seal: Sealer) -> CustodyEvent:
        with self._lock:
            events = self._events.setdefault(case_id, [])
            event = seal(events[-1] if events else None)
            if event.case_id != case_id:
                raise ChainBrokenError("el evento sellado pertenece a otro caso")
            events.append(event)
            return event

    def all(self, case_id: str) -> list[CustodyEvent]:
        with self._lock:
            return list(self._events.get(case_id, []))


class Ledger:
    def __init__(self, repository: LedgerRepository) -> None:
        self._repo = repository

    def append(self, draft: CustodyEventDraft) -> CustodyEvent:
        """Sella y anade un evento. seq y prev_hash los fija el repositorio de forma atomica."""

        def seal(last: CustodyEvent | None) -> CustodyEvent:
            return CustodyEvent.seal(
                draft,
                seq=last.seq + 1 if last else 1,
                prev_hash=last.event_hash if last else GENESIS_HASH,
            )

        return self._repo.append_atomic(draft.case_id, seal)

    def verified_events(self, case_id: str) -> list[CustodyEvent]:
        """Eventos del caso tras verificar toda la cadena. Falla cerrado si esta rota.

        Toda decision (aprobaciones, dictamen) debe leer por aqui, nunca del repositorio.
        """
        events = self._repo.all(case_id)
        verify_events(events, case_id)
        return events

    def head_hash(self, case_id: str) -> str:
        events = self.verified_events(case_id)
        return events[-1].event_hash if events else GENESIS_HASH

    def verify_chain(self, case_id: str) -> int:
        """Devuelve el numero de eventos o lanza ChainBrokenError."""
        return len(self.verified_events(case_id))


def verify_events(events: list[CustodyEvent], case_id: str | None = None) -> int:
    expected_prev = GENESIS_HASH
    for position, event in enumerate(events, start=1):
        if case_id is not None and event.case_id != case_id:
            raise ChainBrokenError(f"evento {position}: pertenece a otro caso")
        if event.seq != position:
            raise ChainBrokenError(f"secuencia rota: se esperaba {position}, hay {event.seq}")
        if event.prev_hash != expected_prev:
            raise ChainBrokenError(f"evento {event.seq}: prev_hash no enlaza con el anterior")
        if event.compute_hash() != event.event_hash:
            raise ChainBrokenError(f"evento {event.seq}: el contenido no coincide con su hash")
        expected_prev = event.event_hash
    return len(events)
