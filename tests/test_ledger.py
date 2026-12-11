"""Cada prueba intenta violar una regla de integridad y verifica que se detecta."""

import threading
from datetime import datetime, timezone

import pytest

from conftest import IMAGE
from forense.core.ledger import InMemoryLedgerRepository, Ledger, verify_events
from forense.domain.canonical import GENESIS_HASH
from forense.domain.errors import ChainBrokenError
from forense.domain.models import ActorType, CustodyAction, CustodyEvent, CustodyEventDraft, ToolRun


def draft(case_id="CASO-1", **overrides):
    data = dict(
        case_id=case_id, action=CustodyAction.VERIFICACION_HASH,
        actor_type=ActorType.SISTEMA, actor_id="sistema",
    )
    data.update(overrides)
    return CustodyEventDraft(**data)


def ledger_with(n=3):
    ledger = Ledger(InMemoryLedgerRepository())
    for i in range(n):
        ledger.append(draft(notes=f"evento {i}"))
    return ledger


def tamper(event: CustodyEvent, **changes) -> CustodyEvent:
    return event.model_copy(update=changes)


def test_cadena_valida():
    ledger = ledger_with(3)
    events = ledger.verified_events("CASO-1")
    assert [e.seq for e in events] == [1, 2, 3]
    assert events[0].prev_hash == GENESIS_HASH
    assert events[1].prev_hash == events[0].event_hash
    assert ledger.verify_chain("CASO-1") == 3
    assert ledger.head_hash("CASO-1") == events[-1].event_hash


def test_el_hash_resiste_ida_y_vuelta_por_json():
    event = ledger_with(1).verified_events("CASO-1")[0]
    restored = CustodyEvent.model_validate_json(event.model_dump_json())
    assert restored.compute_hash() == event.event_hash


@pytest.mark.parametrize(
    "changes",
    [{"notes": "alterado"}, {"actor_id": "otro"}, {"reason": "anadido despues"},
     {"time_source": "otra-fuente"}, {"evidence_id": "EV-999"}],
)
def test_alterar_cualquier_campo_rompe_la_cadena(changes):
    events = ledger_with(3).verified_events("CASO-1")
    events[1] = tamper(events[1], **changes)
    with pytest.raises(ChainBrokenError):
        verify_events(events)


def test_alterar_el_comando_de_la_herramienta_rompe_la_cadena():
    now = datetime.now(timezone.utc)
    tool = ToolRun(
        tool_name="mmls", tool_version="4.12", image_ref=IMAGE,
        argv=("mmls", "/evidence/0"), exit_code=0, started_at=now, finished_at=now,
    )
    ledger = Ledger(InMemoryLedgerRepository())
    ledger.append(draft(action=CustodyAction.EJECUCION_HERRAMIENTA, tool=tool))
    events = ledger.verified_events("CASO-1")
    forged = tool.model_copy(update={"argv": ("mmls", "-o", "63", "/evidence/0")})
    events[0] = tamper(events[0], tool=forged)
    with pytest.raises(ChainBrokenError):
        verify_events(events)


def test_borrar_un_evento_rompe_la_cadena():
    events = ledger_with(3).verified_events("CASO-1")
    del events[1]
    with pytest.raises(ChainBrokenError):
        verify_events(events)


def test_reordenar_eventos_rompe_la_cadena():
    events = ledger_with(3).verified_events("CASO-1")
    events[1], events[2] = events[2], events[1]
    with pytest.raises(ChainBrokenError):
        verify_events(events)


def test_recalcular_el_hash_de_un_evento_alterado_rompe_el_enlace_siguiente():
    events = ledger_with(3).verified_events("CASO-1")
    forged = tamper(events[1], notes="alterado")
    events[1] = tamper(forged, event_hash=forged.compute_hash())
    with pytest.raises(ChainBrokenError):
        verify_events(events)


def test_un_evento_de_otro_caso_rompe_la_cadena():
    events = ledger_with(2).verified_events("CASO-1")
    with pytest.raises(ChainBrokenError):
        verify_events(events, "CASO-2")


def test_cadenas_separadas_por_caso():
    ledger = Ledger(InMemoryLedgerRepository())
    ledger.append(draft("CASO-A"))
    ledger.append(draft("CASO-B"))
    ledger.append(draft("CASO-A"))
    assert [e.seq for e in ledger.verified_events("CASO-A")] == [1, 2]
    assert [e.seq for e in ledger.verified_events("CASO-B")] == [1]


# M-05: varias instancias de Ledger sobre el mismo repositorio
def test_varias_instancias_concurrentes_sobre_un_repositorio():
    repo = InMemoryLedgerRepository()
    ledgers = [Ledger(repo) for _ in range(8)]
    threads = [
        threading.Thread(target=lambda l=l: [l.append(draft()) for _ in range(50)])
        for l in ledgers
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert Ledger(repo).verify_chain("CASO-1") == 400


def test_timestamp_sin_zona_horaria_se_rechaza():
    with pytest.raises(ValueError):
        draft(timestamp=datetime(2026, 1, 1))
