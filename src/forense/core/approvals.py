"""Puertas de aprobacion A1-A5. Ver docs/07-flujo-caso-puertas.md."""

from __future__ import annotations

from forense.domain.errors import ApprovalRequiredError, NotAuthorizedError
from forense.domain.models import ActorType, CustodyAction, CustodyEvent, CustodyEventDraft, Gate

from .identity import DEV_AUTH_METHOD, ApprovalContext, IdentityVerifier
from .ledger import Ledger


class GateKeeper:
    """Una aprobacion ata: caso + puerta + objeto exacto revisado (digest) + identidad verificada.

    Si el plan, el hallazgo o el dictamen cambian, su digest cambia y la aprobacion
    anterior deja de valer.
    """

    def __init__(self, ledger: Ledger, verifier: IdentityVerifier) -> None:
        self._ledger = ledger
        self._verifier = verifier

    def approve(
        self,
        case_id: str,
        gate: Gate,
        credential: object,
        subject_digest: str,
        subject_id: str | None = None,
        reason: str | None = None,
    ) -> CustodyEvent:
        return self._decide(
            CustodyAction.APROBACION, case_id, gate, credential, subject_digest, subject_id, reason
        )

    def reject(
        self,
        case_id: str,
        gate: Gate,
        credential: object,
        subject_digest: str,
        subject_id: str | None = None,
        reason: str | None = None,
    ) -> CustodyEvent:
        return self._decide(
            CustodyAction.RECHAZO, case_id, gate, credential, subject_digest, subject_id, reason
        )

    def _decide(
        self,
        action: CustodyAction,
        case_id: str,
        gate: Gate,
        credential: object,
        subject_digest: str,
        subject_id: str | None,
        reason: str | None,
    ) -> CustodyEvent:
        context = ApprovalContext(case_id, gate.value, subject_id, subject_digest)
        principal = self._verifier.verify(credential, context)
        if principal.actor_type is not ActorType.PERITO:
            raise NotAuthorizedError("solo el perito puede decidir una puerta")
        return self._ledger.append(
            CustodyEventDraft(
                case_id=case_id,
                action=action,
                actor_type=principal.actor_type,
                actor_id=principal.actor_id,
                approved_by=principal.actor_id,
                gate=gate,
                subject_id=subject_id,
                subject_digest=subject_digest,
                auth_method=principal.auth_method,
                auth_assertion_sha256=principal.assertion_sha256,
                reason=reason,
            )
        )

    def is_approved(
        self, case_id: str, gate: Gate, subject_digest: str, subject_id: str | None = None
    ) -> bool:
        """Verifica la cadena completa antes de confiar. La ultima decision es la que vale."""
        if gate is Gate.A4_HALLAZGO and not subject_id:
            raise ValueError("A4 exige subject_id: se consulta hallazgo por hallazgo")
        decision: CustodyAction | None = None
        for event in self._ledger.verified_events(case_id):
            if (
                event.action in (CustodyAction.APROBACION, CustodyAction.RECHAZO)
                and event.actor_type is ActorType.PERITO
                and event.approved_by == event.actor_id
                and event.gate is gate
                and event.subject_id == subject_id
                and event.subject_digest == subject_digest
            ):
                decision = event.action
        return decision is CustodyAction.APROBACION

    def dev_approvals(self, case_id: str) -> list[CustodyEvent]:
        """Decisiones registradas sin autenticacion real."""
        return [
            event for event in self._ledger.verified_events(case_id)
            if event.auth_method == DEV_AUTH_METHOD
        ]

    def assert_no_dev_approvals(self, case_id: str) -> None:
        """Debe llamarse antes de cerrar o firmar un caso real."""
        count = len(self.dev_approvals(case_id))
        if count:
            raise NotAuthorizedError(
                f"el caso tiene {count} decisiones sin autenticacion real: no puede cerrarse como caso real"
            )

    def require(
        self, case_id: str, gate: Gate, subject_digest: str, subject_id: str | None = None
    ) -> None:
        if not self.is_approved(case_id, gate, subject_digest, subject_id):
            target = f" para {subject_id}" if subject_id else ""
            raise ApprovalRequiredError(
                f"falta la aprobacion {gate.value}{target} del perito sobre esta version exacta"
            )
