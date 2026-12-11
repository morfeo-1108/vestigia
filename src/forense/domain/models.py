"""Modelos de dominio. Inmutables y estrictos. Ver docs/02-evento-custodia.md."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from .canonical import canonical_json, sha256_canonical
from .errors import UnpinnedImageError
from .images import parse_image_ref

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
NonEmpty = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


def _to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("la fecha y hora deben llevar zona horaria")
    return value.astimezone(timezone.utc)


class ActorType(StrEnum):
    PERITO = "PERITO"
    AGENTE = "AGENTE"
    SISTEMA = "SISTEMA"


class CustodyAction(StrEnum):
    APERTURA_CASO = "APERTURA_CASO"
    ADQUISICION = "ADQUISICION"
    ADQUISICION_REMOTA = "ADQUISICION_REMOTA"
    INGRESO_BOVEDA = "INGRESO_BOVEDA"
    VERIFICACION_HASH = "VERIFICACION_HASH"
    MONTAJE_RO = "MONTAJE_RO"
    EJECUCION_HERRAMIENTA = "EJECUCION_HERRAMIENTA"
    HALLAZGO_REGISTRADO = "HALLAZGO_REGISTRADO"
    APROBACION = "APROBACION"
    RECHAZO = "RECHAZO"
    TRASLADO = "TRASLADO"
    SELLO_TIEMPO = "SELLO_TIEMPO"
    CIERRE_CASO = "CIERRE_CASO"


DECISION_ACTIONS = frozenset({CustodyAction.APROBACION, CustodyAction.RECHAZO})


class ValidationStatus(StrEnum):
    VALIDADA = "validada"
    SIN_VALIDAR = "herramienta-sin-validar"


class Gate(StrEnum):
    A1_ALCANCE = "A1"
    A2_PLAN = "A2"
    A3_ADQUISICION = "A3"
    A4_HALLAZGO = "A4"
    A5_DICTAMEN = "A5"


class Evidence(_Frozen):
    case_id: NonEmpty
    evidence_id: NonEmpty
    description: NonEmpty
    acquisition_sha256: Sha256
    size_bytes: int = Field(ge=0)
    source_device: str | None = None
    serial_number: str | None = None


class FileHash(_Frozen):
    path: NonEmpty
    sha256: Sha256
    size_bytes: int = Field(ge=0)


class ToolRun(_Frozen):
    """Registro reproducible de una ejecucion de herramienta.

    inputs e inputs_after son los hashes de la evidencia antes y despues de ejecutar;
    el ejecutor falla si difieren, y ambos quedan registrados.
    """

    tool_name: NonEmpty
    tool_version: NonEmpty
    image_ref: str  # sin recorte: la referencia debe ser exacta
    # Por defecto se asume lo peor: solo el catalogo puede declarar una herramienta validada.
    validation_status: ValidationStatus = ValidationStatus.SIN_VALIDAR
    argv: tuple[str, ...]
    inputs: tuple[FileHash, ...] = ()
    inputs_after: tuple[FileHash, ...] = ()
    outputs: tuple[FileHash, ...] = ()
    logs: tuple[FileHash, ...] = ()
    exit_code: int
    started_at: datetime
    finished_at: datetime

    @field_validator("image_ref")
    @classmethod
    def _pinned(cls, value: str) -> str:
        try:
            parse_image_ref(value)
        except UnpinnedImageError as error:
            raise ValueError(str(error)) from error
        return value

    @field_validator("started_at", "finished_at")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        return _to_utc(value)

    @model_validator(mode="after")
    def _coherent(self) -> Self:
        if self.finished_at < self.started_at:
            raise ValueError("finished_at no puede ser anterior a started_at")
        if self.inputs_after and self.inputs_after != self.inputs:
            raise ValueError("los hashes de la evidencia antes y despues no coinciden")
        return self


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CustodyEventDraft(_Frozen):
    """Lo que aporta el llamador. La bitacora asigna seq, prev_hash y event_hash."""

    case_id: NonEmpty
    action: CustodyAction
    actor_type: ActorType
    actor_id: NonEmpty
    timestamp: datetime = Field(default_factory=_utc_now)
    time_source: str = "reloj-del-sistema"
    evidence_id: str | None = None
    # Decisiones del perito (APROBACION / RECHAZO)
    approved_by: str | None = None
    gate: Gate | None = None
    subject_id: str | None = None
    subject_digest: Sha256 | None = None
    auth_method: str | None = None
    auth_assertion_sha256: Sha256 | None = None
    # Ejecucion de herramienta
    tool: ToolRun | None = None
    location: str | None = None
    reason: str | None = None
    notes: str | None = None

    @field_validator("timestamp")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        return _to_utc(value)

    @model_validator(mode="after")
    def _coherent(self) -> Self:
        decision_fields = (
            self.approved_by, self.gate, self.subject_digest,
            self.auth_method, self.auth_assertion_sha256,
        )
        if self.action in DECISION_ACTIONS:
            if self.actor_type is not ActorType.PERITO:
                raise ValueError("solo un PERITO puede registrar una decision")
            if self.approved_by != self.actor_id:
                raise ValueError("approved_by debe ser el mismo actor que decide")
            if any(value is None for value in decision_fields):
                raise ValueError(
                    "una decision exige gate, subject_digest, auth_method y auth_assertion_sha256"
                )
            if self.gate is Gate.A4_HALLAZGO and not self.subject_id:
                raise ValueError("A4 exige subject_id: se decide hallazgo por hallazgo")
        elif any(value is not None for value in decision_fields):
            raise ValueError("los campos de decision solo se admiten en APROBACION o RECHAZO")
        if self.action is CustodyAction.EJECUCION_HERRAMIENTA and self.tool is None:
            raise ValueError("EJECUCION_HERRAMIENTA exige el registro de la herramienta")
        return self


class CustodyEvent(CustodyEventDraft):
    seq: int = Field(ge=1)
    prev_hash: Sha256
    event_hash: Sha256

    def hashable_payload(self) -> dict:
        """Todo el evento salvo su propio hash, en forma serializable."""
        return self.model_dump(mode="json", exclude={"event_hash"})

    def compute_hash(self) -> str:
        return sha256_canonical(self.hashable_payload())

    @classmethod
    def seal(cls, draft: CustodyEventDraft, seq: int, prev_hash: str) -> "CustodyEvent":
        """Unico camino para crear un evento valido: calcula el hash sobre todo el contenido."""
        payload = {**draft.model_dump(mode="json"), "seq": seq, "prev_hash": prev_hash}
        sealed = {**payload, "event_hash": sha256_canonical(payload)}
        return cls.model_validate_json(canonical_json(sealed))
