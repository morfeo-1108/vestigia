import pytest

from conftest import D1, D2
from forense.core.approvals import GateKeeper
from forense.core.ledger import InMemoryLedgerRepository, Ledger
from forense.domain.errors import (
    ApprovalRequiredError, AuthenticationError, ChainBrokenError, NotAuthorizedError,
)
from forense.domain.models import ActorType, CustodyAction, CustodyEventDraft, Gate


@pytest.fixture
def setup(verifier):
    repo = InMemoryLedgerRepository()
    ledger = Ledger(repo)
    return GateKeeper(ledger, verifier), ledger, repo


def test_sin_aprobacion_no_se_avanza(setup):
    keeper, _, _ = setup
    with pytest.raises(ApprovalRequiredError):
        keeper.require("CASO-1", Gate.A2_PLAN, D1)


# H-03: la identidad no se declara, se verifica
def test_identidad_inventada_se_rechaza(setup):
    keeper, ledger, _ = setup
    with pytest.raises(AuthenticationError):
        keeper.approve("CASO-1", Gate.A2_PLAN, "token-inventado", D1)
    assert ledger.verify_chain("CASO-1") == 0


def test_approve_no_acepta_identidad_como_parametro(setup):
    keeper, _, _ = setup
    with pytest.raises(TypeError):
        keeper.approve("CASO-1", Gate.A2_PLAN, "token-agente", D1, actor_type=ActorType.PERITO)


def test_un_agente_autenticado_tampoco_puede_aprobar(setup):
    keeper, _, _ = setup
    with pytest.raises(NotAuthorizedError):
        keeper.approve("CASO-1", Gate.A2_PLAN, "token-agente", D1)


def test_el_perito_aprueba_y_queda_en_la_bitacora(setup):
    keeper, _, _ = setup
    event = keeper.approve("CASO-1", Gate.A2_PLAN, "token-perito", D1)
    assert (event.seq, event.actor_id, event.auth_method) == (1, "perito-1", "prueba")
    assert event.auth_assertion_sha256 and event.subject_digest == D1
    keeper.require("CASO-1", Gate.A2_PLAN, D1)


# M-04: la aprobacion vale solo para la version exacta revisada
def test_si_el_objeto_cambia_la_aprobacion_deja_de_valer(setup):
    keeper, _, _ = setup
    keeper.approve("CASO-1", Gate.A2_PLAN, "token-perito", D1)
    with pytest.raises(ApprovalRequiredError):
        keeper.require("CASO-1", Gate.A2_PLAN, D2)


def test_a4_exige_hallazgo_y_se_aprueba_uno_por_uno(setup):
    keeper, _, _ = setup
    with pytest.raises(ValueError):
        keeper.approve("CASO-1", Gate.A4_HALLAZGO, "token-perito", D1)
    with pytest.raises(ValueError):
        keeper.is_approved("CASO-1", Gate.A4_HALLAZGO, D1)
    keeper.approve("CASO-1", Gate.A4_HALLAZGO, "token-perito", D1, subject_id="H-1")
    keeper.require("CASO-1", Gate.A4_HALLAZGO, D1, subject_id="H-1")
    with pytest.raises(ApprovalRequiredError):
        keeper.require("CASO-1", Gate.A4_HALLAZGO, D1, subject_id="H-2")


def test_un_rechazo_posterior_anula_la_aprobacion(setup):
    keeper, _, _ = setup
    keeper.approve("CASO-1", Gate.A2_PLAN, "token-perito", D1)
    keeper.reject("CASO-1", Gate.A2_PLAN, "token-perito", D1, reason="plan incompleto")
    with pytest.raises(ApprovalRequiredError):
        keeper.require("CASO-1", Gate.A2_PLAN, D1)


def test_la_aprobacion_de_un_caso_no_vale_para_otro(setup):
    keeper, _, _ = setup
    keeper.approve("CASO-1", Gate.A1_ALCANCE, "token-perito", D1)
    with pytest.raises(ApprovalRequiredError):
        keeper.require("CASO-2", Gate.A1_ALCANCE, D1)


# M-03: no se puede colar una aprobacion escribiendo directo en la bitacora
def test_un_borrador_directo_de_aprobacion_incoherente_no_se_puede_crear(setup):
    _, ledger, _ = setup
    with pytest.raises(ValueError):
        ledger.append(
            CustodyEventDraft(
                case_id="CASO-1", action=CustodyAction.APROBACION,
                actor_type=ActorType.AGENTE, actor_id="orquestador", gate=Gate.A2_PLAN,
            )
        )


# M-06: la decision verifica la cadena antes de confiar
@pytest.mark.parametrize("field,value", [("notes", "x"), ("subject_digest", D2), ("seq", 7)])
def test_cadena_corrupta_bloquea_la_decision(setup, field, value):
    keeper, ledger, repo = setup
    keeper.approve("CASO-1", Gate.A2_PLAN, "token-perito", D1)
    events = repo._events["CASO-1"]
    events[0] = events[0].model_copy(update={field: value})
    with pytest.raises(ChainBrokenError):
        keeper.is_approved("CASO-1", Gate.A2_PLAN, D1)
    with pytest.raises(ChainBrokenError):
        keeper.require("CASO-1", Gate.A2_PLAN, D1)


def test_aprobacion_falsificada_inyectada_en_el_repositorio_no_vale(setup):
    keeper, ledger, repo = setup
    real = keeper.approve("CASO-1", Gate.A1_ALCANCE, "token-perito", D1)
    forged = real.model_copy(update={"gate": Gate.A5_DICTAMEN, "seq": 2, "prev_hash": real.event_hash})
    repo._events["CASO-1"].append(forged)
    with pytest.raises(ChainBrokenError):
        keeper.require("CASO-1", Gate.A5_DICTAMEN, D1)


# Verificador de desarrollo: permite probar el ecosistema sin WebAuthn
def dev_keeper(environ):
    from forense.core.identity import DevIdentityVerifier

    ledger = Ledger(InMemoryLedgerRepository())
    return GateKeeper(ledger, DevIdentityVerifier("perito-dev", environ))


@pytest.mark.parametrize("environ", [{}, {"FORENSE_MODO": "produccion"}, {"FORENSE_MODO": ""}])
def test_el_verificador_de_desarrollo_no_arranca_fuera_del_modo_desarrollo(environ):
    with pytest.raises(AuthenticationError):
        dev_keeper(environ)


def test_en_desarrollo_se_puede_recorrer_el_flujo_completo():
    keeper = dev_keeper({"FORENSE_MODO": "desarrollo"})
    for gate in (Gate.A1_ALCANCE, Gate.A2_PLAN, Gate.A3_ADQUISICION, Gate.A5_DICTAMEN):
        keeper.approve("CASO-DEV", gate, None, D1)
        keeper.require("CASO-DEV", gate, D1)
    keeper.approve("CASO-DEV", Gate.A4_HALLAZGO, None, D1, subject_id="H-1")
    keeper.require("CASO-DEV", Gate.A4_HALLAZGO, D1, subject_id="H-1")


def test_las_aprobaciones_de_desarrollo_quedan_marcadas_y_bloquean_el_cierre_real():
    keeper = dev_keeper({"FORENSE_MODO": "desarrollo"})
    event = keeper.approve("CASO-DEV", Gate.A1_ALCANCE, None, D1)
    assert event.auth_method == "desarrollo-sin-verificar"
    assert len(keeper.dev_approvals("CASO-DEV")) == 1
    with pytest.raises(NotAuthorizedError):
        keeper.assert_no_dev_approvals("CASO-DEV")


def test_un_caso_con_identidad_verificada_si_puede_cerrarse(setup):
    keeper, _, _ = setup
    keeper.approve("CASO-1", Gate.A1_ALCANCE, "token-perito", D1)
    keeper.assert_no_dev_approvals("CASO-1")
