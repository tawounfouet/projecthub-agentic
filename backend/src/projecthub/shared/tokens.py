"""Jetons secrets à usage unique (liens par e-mail, invitations) : seule leur empreinte est
stockée, jamais le jeton en clair."""

import hashlib
import secrets
from dataclasses import dataclass

TOKEN_BYTES = 32


@dataclass(frozen=True, slots=True)
class IssuedToken:
    """Jeton qui vient d'être émis : `plain` part chez l'utilisateur, `hash` va en base."""

    plain: str
    hash: str


def hash_token(plain: str) -> str:
    """SHA-256 suffit : les jetons ont 256 bits d'entropie, ils ne se devinent pas."""
    return hashlib.sha256(plain.encode()).hexdigest()


def issue_token() -> IssuedToken:
    plain = secrets.token_urlsafe(TOKEN_BYTES)
    return IssuedToken(plain=plain, hash=hash_token(plain))
