from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from conftest import D1, DIGEST, IMAGE
from forense.domain.errors import UnpinnedImageError
from forense.domain.images import parse_image_ref
from forense.domain.models import (
    ActorType, CustodyAction, CustodyEventDraft, Evidence, FileHash, Gate, ToolRun,
)

NOW = datetime.now(timezone.utc)


def tool(**overrides):
    data = dict(
        tool_name="mmls", tool_version="4.12", image_ref=IMAGE,
        argv=("mmls", "/evidence/0"), exit_code=0, started_at=NOW, finished_at=NOW,
    )
    data.update(overrides)
    return ToolRun(**data)


# M-01
@pytest.mark.parametrize(
    "ref",
    [
        "sleuthkit", "sleuthkit:latest", "sleuthkit:4.12", "imagen@sha256:basura",
        "imagen@sha256:", "imagen@sha256:" + "a" * 63, "imagen@sha256:" + "a" * 65,
        "imagen@sha256:" + "A" * 64, "imagen@sha256:" + "a" * 64 + ":latest",
        "imagen:4.12@sha256:" + "a" * 64, "@sha256:" + "a" * 64, " " + IMAGE, IMAGE + "\n",
    ],
)
def test_referencias_de_imagen_invalidas(ref):
    with pytest.raises(UnpinnedImageError):
        parse_image_ref(ref)
    with pytest.raises(ValidationError):
        tool(image_ref=ref)


@pytest.mark.parametrize(
    "ref", [IMAGE, f"localhost:5000/forense/tsk@{DIGEST}", f"ghcr.io/org/vol3@{DIGEST}"]
)
def test_referencias_de_imagen_validas(ref):
    assert parse_image_ref(ref)[1] == "a" * 64


# L-03
def test_toolrun_exige_zona_horaria_y_orden():
    with pytest.raises(ValidationError):
        tool(started_at=datetime(2026, 1, 1), finished_at=datetime(2026, 1, 2))
    with pytest.raises(ValidationError):
        tool(started_at=NOW, finished_at=NOW - timedelta(seconds=1))


def test_toolrun_rechaza_evidencia_distinta_antes_y_despues():
    before = (FileHash(path="/e", sha256=D1, size_bytes=1),)
    after = (FileHash(path="/e", sha256="3" * 64, size_bytes=1),)
    with pytest.raises(ValidationError):
        tool(inputs=before, inputs_after=after)


# L-01
def test_modo_estricto_no_coacciona_tipos():
    with pytest.raises(ValidationError):
        Evidence(case_id="C", evidence_id="E", description="d", acquisition_sha256=D1, size_bytes="10")
    with pytest.raises(ValidationError):
        tool(exit_code="0")
    with pytest.raises(ValidationError):
        CustodyEventDraft(case_id="C", action="APROBACION", actor_type="PERITO", actor_id="p")


# M-03
def decision(**overrides):
    data = dict(
        case_id="C", action=CustodyAction.APROBACION, actor_type=ActorType.PERITO,
        actor_id="perito-1", approved_by="perito-1", gate=Gate.A2_PLAN,
        subject_digest=D1, auth_method="prueba", auth_assertion_sha256=D1,
    )
    data.update(overrides)
    return CustodyEventDraft(**data)


def test_decision_coherente_es_valida():
    assert decision().gate is Gate.A2_PLAN


@pytest.mark.parametrize(
    "overrides",
    [
        {"actor_type": ActorType.AGENTE},
        {"actor_type": ActorType.SISTEMA},
        {"approved_by": "otro-perito"},
        {"approved_by": None},
        {"gate": None},
        {"subject_digest": None},
        {"auth_method": None},
        {"auth_assertion_sha256": None},
        {"gate": Gate.A4_HALLAZGO},                      # A4 sin subject_id (M-04)
        {"gate": Gate.A4_HALLAZGO, "subject_id": ""},
        {"action": CustodyAction.RECHAZO, "actor_type": ActorType.AGENTE},
    ],
)
def test_decisiones_incoherentes_se_rechazan(overrides):
    with pytest.raises(ValidationError):
        decision(**overrides)


@pytest.mark.parametrize(
    "extra", [{"gate": Gate.A1_ALCANCE}, {"approved_by": "perito-1"}, {"subject_digest": D1}]
)
def test_campos_de_decision_fuera_de_una_decision_se_rechazan(extra):
    with pytest.raises(ValidationError):
        CustodyEventDraft(
            case_id="C", action=CustodyAction.VERIFICACION_HASH,
            actor_type=ActorType.SISTEMA, actor_id="s", **extra,
        )


def test_ejecucion_de_herramienta_exige_su_registro():
    with pytest.raises(ValidationError):
        CustodyEventDraft(
            case_id="C", action=CustodyAction.EJECUCION_HERRAMIENTA,
            actor_type=ActorType.AGENTE, actor_id="windows",
        )
