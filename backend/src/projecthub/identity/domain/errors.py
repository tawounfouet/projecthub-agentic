"""Erreurs du domaine identity."""

from projecthub.shared.errors import (
    ForbiddenError,
    ProjectHubError,
    UnauthenticatedError,
    ValidationFailedError,
)


class InvalidEmailError(ValidationFailedError):
    title = "Adresse e-mail invalide"
    field = "email"


class InvalidDisplayNameError(ValidationFailedError):
    title = "Nom invalide"
    field = "display_name"


class WeakPasswordError(ValidationFailedError):
    title = "Mot de passe trop faible"
    field = "password"


class InvalidTokenError(ProjectHubError):
    """Jeton inconnu, expiré ou déjà utilisé.

    Un seul code pour les trois cas : la réponse ne doit pas aider à deviner des jetons.
    """

    code = "invalid_token"
    status = 400
    title = "Lien invalide ou expiré"


class InvalidCredentialsError(UnauthenticatedError):
    """Adresse inconnue, mot de passe faux, compte non vérifié ou désactivé : une seule
    réponse, pour ne rien révéler."""

    code = "invalid_credentials"
    title = "Adresse e-mail ou mot de passe incorrect"


class CsrfError(ForbiddenError):
    code = "csrf_failed"
    title = "Jeton CSRF absent ou invalide"
