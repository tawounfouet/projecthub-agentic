"""Cas d'usage : inviter par e-mail, révoquer, accepter (interfaces, section 3.2).

- Inviter et révoquer : `admin` au moins. On n'invite pas directement un propriétaire.
- Une seule invitation ouverte par adresse et par espace ; une invitation expirée est close
  automatiquement quand on invite à nouveau la même adresse.
- Accepter : l'utilisateur connecté dont l'adresse est celle de l'invitation. Le lien seul ne
  suffit pas : transféré à quelqu'un d'autre, il ne le fait pas entrer.
- Invariant de N0 : une invitation expirée, révoquée ou déjà acceptée est refusée.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
from uuid import UUID

from projecthub.shared.clock import Clock
from projecthub.shared.email import EmailMessage
from projecthub.shared.errors import ForbiddenError, NotFoundError
from projecthub.shared.tokens import hash_token, issue_token
from projecthub.workspace.application.ports import InvitationRepository, MembershipRepository
from projecthub.workspace.application.workspaces import require_role
from projecthub.workspace.domain.errors import AlreadyMemberError, InvitationPendingError
from projecthub.workspace.domain.invitation import DEFAULT_TTL, Invitation
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import Membership

ROLE_LABELS = {
    Role.ADMIN: "administrateur",
    Role.MEMBER: "membre",
    Role.GUEST: "invité",
}


class MemberLookup(Protocol):
    async def is_member(self, email: str) -> bool:
        """L'adresse appartient-elle déjà à un membre de l'espace courant ?"""
        ...


@dataclass(frozen=True, slots=True)
class SentInvitation:
    invitation: Invitation
    token: str  # en clair, uniquement pour l'e-mail ; seule son empreinte est en base


@dataclass(frozen=True, slots=True)
class Acceptance:
    invitation: Invitation
    membership: Membership
    joined: bool  # False si l'utilisateur était déjà membre : son rôle ne change pas


async def invite(
    *,
    workspace_id: UUID,
    actor_id: UUID,
    actor_role: Role,
    email: str,
    role: Role,
    invitations: InvitationRepository,
    members: MemberLookup,
    clock: Clock,
    ttl: timedelta = DEFAULT_TTL,
) -> SentInvitation:
    require_role(actor_role, Role.ADMIN)
    issued = issue_token()
    invitation = Invitation.create(
        workspace_id=workspace_id,
        email=email,
        role=role,
        invited_by=actor_id,
        token_hash=issued.hash,
        clock=clock,
        ttl=ttl,
    )
    if await members.is_member(invitation.email):
        raise AlreadyMemberError(email=invitation.email)
    existing = await invitations.open_for_email(invitation.email)
    if existing is not None:
        if not existing.close_if_expired(clock):
            raise InvitationPendingError(
                "Révoquez-la d'abord pour en envoyer une nouvelle.", email=invitation.email
            )
        await invitations.save(existing)
    await invitations.add(invitation)
    return SentInvitation(invitation=invitation, token=issued.plain)


async def revoke_invitation(
    invitation_id: UUID,
    actor_role: Role,
    *,
    invitations: InvitationRepository,
    clock: Clock,
) -> None:
    """Révoquer deux fois ne change rien ; révoquer une invitation acceptée est refusé."""
    require_role(actor_role, Role.ADMIN)
    invitation = await invitations.get(invitation_id)
    if invitation is None:
        raise NotFoundError("Invitation introuvable.")
    invitation.revoke(clock)
    await invitations.save(invitation)


async def accept_invitation(
    token: str,
    *,
    user_id: UUID,
    user_email: str,
    invitations: InvitationRepository,
    memberships: MembershipRepository,
    enter_workspace: Callable[[UUID], None],
    clock: Clock,
) -> Acceptance:
    """Acceptation par le lien reçu par e-mail. `enter_workspace` lie la transaction à l'espace
    de l'invitation, qui n'est connu qu'une fois le jeton résolu."""
    invitation = await invitations.get_by_token_hash(hash_token(token), lock=True)
    if invitation is None:
        raise NotFoundError("Invitation introuvable.")
    if not invitation.addressed_to(user_email):
        raise ForbiddenError(
            "Cette invitation est adressée à une autre adresse e-mail : connectez-vous avec "
            "le compte de l'adresse invitée."
        )
    return await _accept(
        invitation,
        user_id=user_id,
        invitations=invitations,
        memberships=memberships,
        enter_workspace=enter_workspace,
        clock=clock,
    )


async def accept_invitation_by_id(
    invitation_id: UUID,
    *,
    user_id: UUID,
    user_email: str,
    invitations: InvitationRepository,
    memberships: MembershipRepository,
    enter_workspace: Callable[[UUID], None],
    clock: Clock,
) -> Acceptance:
    """Acceptation depuis la liste des invitations reçues (E02), sans le lien : le compte connecté
    a une adresse confirmée, c'est la même preuve que le lien. Une invitation adressée à
    quelqu'un d'autre est introuvable, sans dire qu'elle existe."""
    invitation = await invitations.get_any(invitation_id, lock=True)
    if invitation is None or not invitation.addressed_to(user_email):
        raise NotFoundError("Invitation introuvable.")
    return await _accept(
        invitation,
        user_id=user_id,
        invitations=invitations,
        memberships=memberships,
        enter_workspace=enter_workspace,
        clock=clock,
    )


async def _accept(
    invitation: Invitation,
    *,
    user_id: UUID,
    invitations: InvitationRepository,
    memberships: MembershipRepository,
    enter_workspace: Callable[[UUID], None],
    clock: Clock,
) -> Acceptance:
    invitation.accept(clock)
    enter_workspace(invitation.workspace_id)

    existing = await memberships.get(invitation.workspace_id, user_id)
    if existing is None:
        membership = Membership.join(
            workspace_id=invitation.workspace_id,
            user_id=user_id,
            role=invitation.role,
            clock=clock,
        )
        await memberships.add(membership)
    else:
        membership = existing
    await invitations.save(invitation)
    return Acceptance(invitation=invitation, membership=membership, joined=existing is None)


def invitation_email(
    invitation: Invitation,
    *,
    token: str,
    workspace_name: str,
    inviter_name: str,
    app_base_url: str,
) -> EmailMessage:
    days = max(1, round((invitation.expires_at - invitation.created_at) / timedelta(days=1)))
    return EmailMessage(
        to=invitation.email,
        subject=f"{inviter_name} vous invite dans « {workspace_name} » - ProjectHub",
        text=(
            "Bonjour,\n\n"
            f"{inviter_name} vous invite à rejoindre l'espace « {workspace_name} » sur "
            f"ProjectHub, en tant que {ROLE_LABELS[invitation.role]}.\n\n"
            f"Pour accepter (lien valable {days} jours) :\n"
            f"{app_base_url}/invitations/accept?token={token}\n\n"
            f"Connectez-vous, ou créez votre compte, avec cette adresse : {invitation.email}.\n"
            "Si vous ne connaissez pas cette personne, ignorez ce message.\n"
        ),
    )
