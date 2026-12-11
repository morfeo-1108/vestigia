"""Identidad de quien aprueba.

El actor de una aprobacion nunca llega como parametro: se deriva de una credencial que
un IdentityVerifier comprueba.

Durante la construccion se usa DevIdentityVerifier (abajo), que no autentica y marca cada
aprobacion como tal. El verificador real es LO ULTIMO en implementarse, por decision del
perito: WebAuthnVerifier (challenge de un solo uso, origen/RP ID, vinculo de la credencial
con un perito autorizado, proteccion contra repeticion). Es requisito antes de usar
evidencia real, no antes de probar el ecosistema.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Protocol

from forense.domain.canonical import sha256_canonical
from forense.domain.errors import AuthenticationError
from forense.domain.models import ActorType


@dataclass(frozen=True)
class ApprovalContext:
    """Lo que el perito esta aprobando. El verificador debe atar la credencial a esto."""

    case_id: str
    gate: str
    subject_id: str | None
    subject_digest: str


@dataclass(frozen=True)
class Principal:
    """Identidad ya verificada. Solo un IdentityVerifier debe construirla."""

    actor_id: str
    actor_type: ActorType
    auth_method: str
    assertion_sha256: str


class IdentityVerifier(Protocol):
    def verify(self, credential: object, context: ApprovalContext) -> Principal:
        """Devuelve la identidad verificada o lanza AuthenticationError."""
        ...


DEV_AUTH_METHOD = "desarrollo-sin-verificar"
DEV_MODE_VARIABLE = "FORENSE_MODO"


class DevIdentityVerifier:
    """Verificador de DESARROLLO: no autentica a nadie.

    Permite probar el ecosistema completo mientras WebAuthn no existe. Solo se puede
    crear con FORENSE_MODO=desarrollo, y toda aprobacion queda marcada en la bitacora
    con auth_method = "desarrollo-sin-verificar", de modo que nunca pueda confundirse
    con una aprobacion real. Un caso con estas aprobaciones no puede cerrarse como real
    (core/closing.py: assert_closable_as_real).
    """

    def __init__(self, perito_id: str, environ: Mapping[str, str] | None = None) -> None:
        environ = os.environ if environ is None else environ
        if environ.get(DEV_MODE_VARIABLE) != "desarrollo":
            raise AuthenticationError(
                f"DevIdentityVerifier exige {DEV_MODE_VARIABLE}=desarrollo; no usar con evidencia real"
            )
        if not perito_id.strip():
            raise AuthenticationError("falta el identificador del perito")
        self._perito_id = perito_id

    def verify(self, credential: object, context: ApprovalContext) -> Principal:
        assertion = sha256_canonical(
            {"modo": DEV_AUTH_METHOD, "perito": self._perito_id, "contexto": asdict(context)}
        )
        return Principal(self._perito_id, ActorType.PERITO, DEV_AUTH_METHOD, assertion)
