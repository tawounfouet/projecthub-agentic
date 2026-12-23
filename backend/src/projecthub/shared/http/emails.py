"""Envoi d'un e-mail produit par une commande, une fois celle-ci validée."""

from fastapi import BackgroundTasks, Request

from projecthub.shared.email import EmailMessage, deliver


async def send_after_commit(
    request: Request, background: BackgroundTasks, message: EmailMessage
) -> None:
    """Par défaut, après la réponse : le temps de réponse ne dit pas si un compte existe. Avec
    PROJECTHUB_EMAIL_INLINE (aperçus), avant la réponse."""
    sender = request.app.state.email_sender
    if request.app.state.settings.email_inline:
        await deliver(sender, message)
    else:
        background.add_task(deliver, sender, message)
