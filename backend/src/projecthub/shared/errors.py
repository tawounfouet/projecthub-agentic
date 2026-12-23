"""Erreurs métier de ProjectHub.

Chaque erreur porte un `code` stable, un statut HTTP et un titre en français. La couche HTTP les
traduit en `application/problem+json` (RFC 9457). Catalogue complet :
docs/conception/ProjectHub-interfaces.md, section 8.
"""

from typing import Any, ClassVar


class ProjectHubError(Exception):
    code: ClassVar[str] = "internal_error"
    status: ClassVar[int] = 500
    title: ClassVar[str] = "Erreur interne"

    def __init__(self, detail: str | None = None, **extra: Any) -> None:
        super().__init__(detail or self.title)
        self.detail = detail
        self.extra = extra


class ValidationFailedError(ProjectHubError):
    """Donnée refusée. `field` nomme le champ du corps de la requête concerné : l'interface
    affiche alors le message à côté de ce champ (`errors: [{field, message}]`)."""

    code = "validation_failed"
    status = 422
    title = "Données invalides"
    field: ClassVar[str | None] = None

    def __init__(
        self, detail: str | None = None, *, field: str | None = None, **extra: Any
    ) -> None:
        super().__init__(detail, **extra)
        self.field_name = field or self.field


class UnauthenticatedError(ProjectHubError):
    code = "unauthenticated"
    status = 401
    title = "Authentification requise"


class ForbiddenError(ProjectHubError):
    code = "forbidden"
    status = 403
    title = "Action non autorisée"


class NotFoundError(ProjectHubError):
    code = "not_found"
    status = 404
    title = "Ressource introuvable"


class VersionRequiredError(ProjectHubError):
    code = "version_required"
    status = 428
    title = "En-tête If-Match requis"


class VersionConflictError(ProjectHubError):
    code = "version_conflict"
    status = 412
    title = "La ressource a été modifiée entre-temps"


class ConflictError(ProjectHubError):
    """Base des conflits métier (409). Chaque sous-classe définit son propre `code`."""

    code = "conflict"
    status = 409
    title = "Conflit"


class IdempotencyConflictError(ConflictError):
    code = "idempotency_conflict"
    title = "Clé d'idempotence déjà utilisée avec un autre contenu"


class RateLimitedError(ProjectHubError):
    code = "rate_limited"
    status = 429
    title = "Trop de requêtes"


class DatabaseUnavailableError(ProjectHubError):
    code = "database_unavailable"
    status = 503
    title = "Base de données indisponible"


class CaptchaUnavailableError(ProjectHubError):
    """Le service anti-robot ne répond pas : la demande est refusée (pas d'ouverture par défaut)."""

    code = "captcha_unavailable"
    status = 503
    title = "Contrôle anti-robot indisponible"
