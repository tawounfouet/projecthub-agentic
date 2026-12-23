"""Envoi d'e-mails : un port et ses adaptateurs.

- `ResendEmailSender` : envoi réel par l'API de Resend (recette, production).
- `ConsoleEmailSender` : écrit l'e-mail dans les journaux (dev, sans clé Resend).
- `InMemoryEmailSender` : garde les e-mails en mémoire (tests).

Les e-mails partent **après** le commit de la commande qui les produit : un e-mail ne doit
jamais annoncer quelque chose qui a été annulé.
"""

import logging
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from projecthub.settings import Settings

logger = logging.getLogger("projecthub.email")

RESEND_URL = "https://api.resend.com/emails"


@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str


class EmailSender(Protocol):
    async def send(self, message: EmailMessage) -> None: ...


@dataclass
class InMemoryEmailSender:
    outbox: list[EmailMessage] = field(default_factory=list)

    async def send(self, message: EmailMessage) -> None:
        self.outbox.append(message)


class ConsoleEmailSender:
    async def send(self, message: EmailMessage) -> None:
        logger.warning(
            "E-mail (non envoyé, mode console) à %s : %s\n%s",
            message.to,
            message.subject,
            message.text,
        )


class ResendEmailSender:
    def __init__(self, api_key: str, sender: str, client: httpx.AsyncClient | None = None) -> None:
        self._api_key = api_key
        self._sender = sender
        self._client = client or httpx.AsyncClient(timeout=10)

    async def send(self, message: EmailMessage) -> None:
        response = await self._client.post(
            RESEND_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "from": self._sender,
                "to": [message.to],
                "subject": message.subject,
                "text": message.text,
            },
        )
        response.raise_for_status()


class RedirectingEmailSender:
    """Aperçus : chaque e-mail part vers la boîte de test, le destinataire prévu dans l'objet."""

    def __init__(self, inner: EmailSender, redirect_to: str) -> None:
        self._inner = inner
        self._redirect_to = redirect_to

    async def send(self, message: EmailMessage) -> None:
        await self._inner.send(
            EmailMessage(
                to=self._redirect_to,
                subject=f"[pour {message.to}] {message.subject}",
                text=message.text,
            )
        )


async def deliver(sender: EmailSender, message: EmailMessage) -> None:
    """Envoi qui n'interrompt pas la requête : un échec est journalisé, pas propagé."""
    try:
        await sender.send(message)
    except Exception:
        logger.exception("Échec de l'envoi d'un e-mail")


def build_email_sender(settings: Settings) -> EmailSender:
    backend = settings.effective_email_backend
    sender: EmailSender
    if backend == "resend":
        if settings.resend_api_key is None:
            raise ValueError("PROJECTHUB_RESEND_API_KEY est requis avec le mode resend.")
        sender = ResendEmailSender(settings.resend_api_key.get_secret_value(), settings.email_from)
    elif backend == "memory":
        sender = InMemoryEmailSender()
    else:
        sender = ConsoleEmailSender()
    if settings.email_redirect_to:
        return RedirectingEmailSender(sender, settings.email_redirect_to)
    return sender
