"""Utilidades de prueba. FakeVerifier es SOLO para pruebas: no autentica a nadie."""

from __future__ import annotations

import hashlib

import pytest

from forense.core.identity import ApprovalContext, Principal
from forense.domain.errors import AuthenticationError
from forense.domain.models import ActorType

DIGEST = "sha256:" + "a" * 64
IMAGE = f"sleuthkit@{DIGEST}"
D1 = "1" * 64
D2 = "2" * 64


class FakeVerifier:
    """Acepta credenciales de un registro fijo. Sustituto de WebAuthn en pruebas."""

    def __init__(self) -> None:
        self.known = {
            "token-perito": ("perito-1", ActorType.PERITO),
            "token-agente": ("orquestador", ActorType.AGENTE),
        }

    def verify(self, credential: object, context: ApprovalContext) -> Principal:
        if credential not in self.known:
            raise AuthenticationError("credencial no reconocida")
        actor_id, actor_type = self.known[credential]
        assertion = hashlib.sha256(f"{credential}|{context}".encode()).hexdigest()
        return Principal(actor_id, actor_type, "prueba", assertion)


@pytest.fixture
def verifier() -> FakeVerifier:
    return FakeVerifier()
