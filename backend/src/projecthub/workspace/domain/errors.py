"""Erreurs du domaine workspace."""

from projecthub.shared.errors import ConflictError, ValidationFailedError


class InvalidWorkspaceNameError(ValidationFailedError):
    title = "Nom d'espace invalide"
    field = "name"


class InvalidSlugError(ValidationFailedError):
    title = "Identifiant d'espace invalide"
    field = "slug"


class InvalidInvitationError(ValidationFailedError):
    title = "Invitation invalide"


class LastOwnerError(ConflictError):
    code = "last_owner"
    title = "Un espace doit garder au moins un propriétaire"


class InvitationUnavailableError(ConflictError):
    """Invitation expirée, révoquée ou déjà acceptée."""

    code = "invitation_unavailable"
    title = "Cette invitation n'est plus valable"


class SlugAlreadyUsedError(ConflictError):
    code = "slug_already_used"
    title = "Cet identifiant d'espace est déjà pris"


class AlreadyMemberError(ConflictError):
    code = "already_member"
    title = "Cette personne est déjà membre de l'espace"


class InvitationPendingError(ConflictError):
    code = "invitation_pending"
    title = "Une invitation est déjà en attente pour cette adresse"
