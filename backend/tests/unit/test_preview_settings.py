"""Réglages propres aux aperçus Vercel (fonctions éphémères, réservées à l'équipe)."""

import pytest

from projecthub.settings import Settings
from projecthub.shared.email import (
    EmailMessage,
    InMemoryEmailSender,
    RedirectingEmailSender,
    build_email_sender,
)


def test_preview_links_point_to_the_vercel_deployment(monkeypatch):
    monkeypatch.setenv("VERCEL_BRANCH_URL", "projecthub-git-feat-x.vercel.app")
    assert Settings(environment="preview", _env_file=None).app_base_url == (
        "https://projecthub-git-feat-x.vercel.app"
    )
    explicit = Settings(environment="preview", app_base_url="https://a.test", _env_file=None)
    assert explicit.app_base_url == "https://a.test"
    assert Settings(environment="dev", _env_file=None).app_base_url == "http://localhost:5173"


@pytest.mark.parametrize("backend", ["memory", "console"])
def test_previews_redirect_every_email_to_the_test_inbox(backend):
    settings = Settings(
        environment="preview",
        email_backend=backend,
        email_redirect_to="equipe@exemple.fr",
        _env_file=None,
    )
    assert isinstance(build_email_sender(settings), RedirectingEmailSender)


async def test_a_redirected_email_names_its_intended_recipient():
    inbox = InMemoryEmailSender()
    sender = RedirectingEmailSender(inbox, "equipe@exemple.fr")
    await sender.send(EmailMessage(to="grace@exemple.fr", subject="Invitation", text="..."))
    [sent] = inbox.outbox
    assert sent.to == "equipe@exemple.fr"
    assert sent.subject == "[pour grace@exemple.fr] Invitation"


async def test_emails_go_before_the_response_only_when_inline():
    from types import SimpleNamespace

    from fastapi import BackgroundTasks

    from projecthub.shared.http.emails import send_after_commit

    message = EmailMessage(to="a@exemple.fr", subject="Lien", text="...")
    for inline, sent_now in ((True, 1), (False, 0)):
        inbox = InMemoryEmailSender()
        state = SimpleNamespace(email_sender=inbox, settings=SimpleNamespace(email_inline=inline))
        request = SimpleNamespace(app=SimpleNamespace(state=state))
        background = BackgroundTasks()
        await send_after_commit(request, background, message)  # type: ignore[arg-type]
        assert len(inbox.outbox) == sent_now
        assert len(background.tasks) == 1 - sent_now
