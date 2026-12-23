"""Idempotence des POST : en-tête `Idempotency-Key`, réponse conservée 24 heures.

Même clé et même contenu : la réponse enregistrée est rejouée, sans nouvel effet. Même clé et
contenu différent : `409 idempotency_conflict`. La portée (`scope`) isole les clés par auteur,
par exemple `user:<id>` ou `agent:<id>`, pour que deux clients ne se gênent pas.

Usage dans une route (à partir de #4) :

    stored = await store.get(scope, key, fingerprint)
    if stored: return JSONResponse(stored.body, status_code=stored.status_code)
    ... exécuter la commande ...
    await store.save(scope, key, fingerprint, status_code, body)   # même transaction
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from projecthub.shared.clock import Clock
from projecthub.shared.db import Base
from projecthub.shared.errors import IdempotencyConflictError
from projecthub.shared.ids import new_id

HEADER = "Idempotency-Key"
DEFAULT_TTL = timedelta(hours=24)
MAX_KEY_LENGTH = 255


class IdempotencyKeyRow(Base):
    __tablename__ = "idempotency_key"
    __table_args__ = (
        UniqueConstraint("scope", "key"),
        {"schema": "shared"},
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    scope: Mapped[str] = mapped_column(String(128))
    key: Mapped[str] = mapped_column(String(MAX_KEY_LENGTH))
    request_hash: Mapped[str] = mapped_column(String(64))
    status_code: Mapped[int] = mapped_column(Integer)
    response_body: Mapped[Any] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


@dataclass(frozen=True, slots=True)
class StoredResponse:
    status_code: int
    body: Any


def request_fingerprint(method: str, path: str, body: bytes) -> str:
    digest = hashlib.sha256()
    for part in (method.upper().encode(), path.encode(), body):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()


class IdempotencyStore:
    def __init__(self, session: AsyncSession, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    async def get(self, scope: str, key: str, fingerprint: str) -> StoredResponse | None:
        row = await self._session.scalar(
            select(IdempotencyKeyRow).where(
                IdempotencyKeyRow.scope == scope,
                IdempotencyKeyRow.key == key,
                IdempotencyKeyRow.expires_at > self._clock.now(),
            )
        )
        if row is None:
            return None
        if row.request_hash != fingerprint:
            raise IdempotencyConflictError(
                "Cette clé d'idempotence a déjà servi pour une autre requête."
            )
        return StoredResponse(status_code=row.status_code, body=row.response_body)

    async def save(
        self,
        scope: str,
        key: str,
        fingerprint: str,
        status_code: int,
        body: Any,
        ttl: timedelta = DEFAULT_TTL,
    ) -> None:
        """À appeler dans la même transaction que la commande. Une clé expirée est remplacée.

        Deux requêtes simultanées avec la même clé : la seconde échoue sur la contrainte
        d'unicité au commit, et sa transaction (commande comprise) est annulée.
        """
        now = self._clock.now()
        existing = await self._session.scalar(
            select(IdempotencyKeyRow).where(
                IdempotencyKeyRow.scope == scope, IdempotencyKeyRow.key == key
            )
        )
        if existing is not None and existing.expires_at <= now:
            await self._session.delete(existing)
            await self._session.flush()
        self._session.add(
            IdempotencyKeyRow(
                id=new_id(),
                scope=scope,
                key=key,
                request_hash=fingerprint,
                status_code=status_code,
                response_body=body,
                created_at=now,
                expires_at=now + ttl,
            )
        )
        await self._session.flush()
