from datetime import datetime, timezone

import pytest

from conftest import D1, IMAGE
from forense.core.approvals import GateKeeper
from forense.core.closing import assert_closable_as_real, development_marks
from forense.core.identity import DevIdentityVerifier
from forense.core.ledger import InMemoryLedgerRepository, Ledger
from forense.domain.errors import NotAuthorizedError
from forense.domain.models import (
    ActorType, CustodyAction, CustodyEventDraft, Gate, ToolRun, ValidationStatus,
)

NOW = datetime.now(timezone.utc)


def tool_event(ledger, status):
    run = ToolRun(
        tool_name="mmls", tool_version="4.12", image_ref=IMAGE, validation_status=status,
        argv=("mmls",), exit_code=0, started_at=NOW, finished_at=NOW,
    )
    ledger.append(CustodyEventDraft(
        case_id="C", action=CustodyAction.EJECUCION_HERRAMIENTA,
        actor_type=ActorType.AGENTE, actor_id="discos", tool=run,
    ))


def test_caso_con_herramientas_validadas_e_identidad_real_puede_cerrarse(verifier):
    ledger = Ledger(InMemoryLedgerRepository())
    GateKeeper(ledger, verifier).approve("C", Gate.A1_ALCANCE, "token-perito", D1)
    tool_event(ledger, ValidationStatus.VALIDADA)
    assert_closable_as_real(ledger, "C")


def test_herramienta_sin_validar_bloquea_el_cierre_real(verifier):
    ledger = Ledger(InMemoryLedgerRepository())
    tool_event(ledger, ValidationStatus.SIN_VALIDAR)
    assert len(development_marks(ledger, "C")["herramienta-sin-validar"]) == 1
    with pytest.raises(NotAuthorizedError, match="herramienta-sin-validar"):
        assert_closable_as_real(ledger, "C")


def test_por_defecto_una_ejecucion_se_considera_sin_validar():
    run = ToolRun(tool_name="t", tool_version="1", image_ref=IMAGE, argv=("t",),
                  exit_code=0, started_at=NOW, finished_at=NOW)
    assert run.validation_status is ValidationStatus.SIN_VALIDAR


def test_aprobacion_de_desarrollo_bloquea_el_cierre_real():
    ledger = Ledger(InMemoryLedgerRepository())
    keeper = GateKeeper(ledger, DevIdentityVerifier("perito-dev", {"FORENSE_MODO": "desarrollo"}))
    keeper.approve("C", Gate.A1_ALCANCE, None, D1)
    with pytest.raises(NotAuthorizedError, match="aprobacion-sin-autenticar"):
        assert_closable_as_real(ledger, "C")
