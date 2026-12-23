"""Idempotence des POST côté HTTP : lit l'en-tête `Idempotency-Key` et rejoue la réponse.

    idem = await idempotent_request(request, IdempotencyStore(uow.session, clock), scope)
    if idem and (replay := await idem.replay()):
        return replay
    ... exécuter la commande ...
    if idem:
        await idem.remember(201, body)      # même transaction que la commande
    await uow.commit()

Sans en-tête, la requête s'exécute normalement (l'en-tête est facultatif).
"""

from dataclasses import dataclass
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse

from projecthub.shared.errors import ValidationFailedError
from projecthub.shared.idempotency import (
    HEADER,
    MAX_KEY_LENGTH,
    IdempotencyStore,
    request_fingerprint,
)


@dataclass(frozen=True, slots=True)
class IdempotentRequest:
    store: IdempotencyStore
    scope: str
    key: str
    fingerprint: str

    async def replay(self) -> JSONResponse | None:
        """Réponse déjà enregistrée pour cette clé, ou `None`. Même clé et autre contenu :
        `409 idempotency_conflict`."""
        stored = await self.store.get(self.scope, self.key, self.fingerprint)
        if stored is None:
            return None
        response = JSONResponse(stored.body, status_code=stored.status_code)
        response.headers["Idempotent-Replayed"] = "true"
        return response

    async def remember(self, status_code: int, body: Any) -> None:
        await self.store.save(self.scope, self.key, self.fingerprint, status_code, body)


async def idempotent_request(
    request: Request, store: IdempotencyStore, scope: str
) -> IdempotentRequest | None:
    key = request.headers.get(HEADER)
    if key is None:
        return None
    key = key.strip()
    if not key or len(key) > MAX_KEY_LENGTH:
        raise ValidationFailedError(f"En-tête {HEADER} invalide : 1 à {MAX_KEY_LENGTH} caractères.")
    fingerprint = request_fingerprint(request.method, request.url.path, await request.body())
    return IdempotentRequest(store=store, scope=scope, key=key, fingerprint=fingerprint)
