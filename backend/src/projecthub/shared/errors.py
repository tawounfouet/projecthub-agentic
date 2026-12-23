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
    code = "validation_failed"
    status = 422
    title = "Données invalides"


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
