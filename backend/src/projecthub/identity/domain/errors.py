"""Erreurs du domaine identity."""

from projecthub.shared.errors import ProjectHubError, ValidationFailedError


class InvalidEmailError(ValidationFailedError):
    title = "Adresse e-mail invalide"


class InvalidDisplayNameError(ValidationFailedError):
    title = "Nom invalide"


class WeakPasswordError(ValidationFailedError):
    title = "Mot de passe trop faible"


class InvalidTokenError(ProjectHubError):
    """Jeton inconnu, expiré ou déjà utilisé.

    Un seul code pour les trois cas : la réponse ne doit pas aider à deviner des jetons.
    """

    code = "invalid_token"
    status = 400
    title = "Lien invalide ou expiré"
