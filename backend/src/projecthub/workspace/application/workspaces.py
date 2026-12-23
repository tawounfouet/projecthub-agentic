"""Cas d'usage : créer et renommer un espace, gérer les rôles de ses membres.

Droits (interfaces, section 3.2) :
- créer un espace : tout utilisateur connecté, qui en devient propriétaire ;
- voir l'espace : `guest` ; voir les membres : `member` ;
- renommer l'espace, changer un rôle, retirer un membre : `admin` ;
- toucher à un propriétaire, ou nommer quelqu'un propriétaire : `owner` seulement ;
- quitter l'espace (se retirer soi-même) : tout membre, sauf le dernier propriétaire.

L'appartenance de l'utilisateur (`actor`) est résolue avant, par l'interface : un utilisateur
qui n'est pas membre n'arrive jamais jusqu'ici (il reçoit `404 not_found`).
"""

from uuid import UUID

from projecthub.shared.clock import Clock
from projecthub.shared.errors import ForbiddenError, NotFoundError, VersionConflictError
from projecthub.workspace.application.ports import MembershipRepository, WorkspaceRepository
from projecthub.workspace.domain.errors import SlugAlreadyUsedError
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import Membership, Workspace, check_owner_remains


def require_role(role: Role, minimum: Role) -> None:
    if not role.at_least(minimum):
        raise ForbiddenError(
            f"Action réservée au rôle « {minimum.value} » ou supérieur.",
            required_role=minimum.value,
        )


def _check_version(expected: int, current: int) -> None:
    if expected != current:
        raise VersionConflictError(
            "La ressource a été modifiée depuis votre lecture.", current_version=current
        )


async def create_workspace(
    *,
    name: str,
    slug: str | None,
    owner_id: UUID,
    workspaces: WorkspaceRepository,
    memberships: MembershipRepository,
    clock: Clock,
) -> tuple[Workspace, Membership]:
    """L'espace et son propriétaire dans la même transaction : le trigger de la migration 0006
    refuse au commit un espace sans propriétaire."""
    workspace = Workspace.create(name=name, slug=slug, created_by=owner_id, clock=clock)
    if await workspaces.get_by_slug(workspace.slug) is not None:
        raise SlugAlreadyUsedError(f"« {workspace.slug} » est déjà utilisé.", slug=workspace.slug)
    owner = Membership.join(
        workspace_id=workspace.id, user_id=owner_id, role=Role.OWNER, clock=clock
    )
    await workspaces.add(workspace)
    await memberships.add(owner)
    return workspace, owner


async def rename_workspace(
    workspace: Workspace,
    actor_role: Role,
    name: str,
    *,
    expected_version: int,
    workspaces: WorkspaceRepository,
    clock: Clock,
) -> Workspace:
    require_role(actor_role, Role.ADMIN)
    _check_version(expected_version, workspace.version)
    workspace.rename(name, clock)
    await workspaces.save(workspace)
    return workspace


async def _locked_target(
    workspace_id: UUID, user_id: UUID, memberships: MembershipRepository
) -> tuple[list[Membership], Membership]:
    """Verrouille les appartenances de l'espace avant de vérifier la règle du dernier
    propriétaire (modélisation, section 11.1)."""
    members = await memberships.list_for_workspace(workspace_id, lock=True)
    target = next((m for m in members if m.user_id == user_id), None)
    if target is None:
        raise NotFoundError("Ce membre n'appartient pas à l'espace.")
    return members, target


def _require_owner_power(actor_role: Role, target: Membership, new_role: Role | None) -> None:
    touches_owner = target.role is Role.OWNER or new_role is Role.OWNER
    if touches_owner and actor_role is not Role.OWNER:
        raise ForbiddenError(
            "Seul un propriétaire peut nommer, rétrograder ou retirer un propriétaire.",
            required_role=Role.OWNER.value,
        )


async def change_member_role(
    workspace_id: UUID,
    actor_role: Role,
    user_id: UUID,
    new_role: Role,
    *,
    expected_version: int,
    memberships: MembershipRepository,
) -> Membership:
    require_role(actor_role, Role.ADMIN)
    members, target = await _locked_target(workspace_id, user_id, memberships)
    _check_version(expected_version, target.version)
    _require_owner_power(actor_role, target, new_role)
    check_owner_remains(members, target, new_role)
    target.change_role(new_role)
    await memberships.save(target)
    return target


async def remove_member(
    workspace_id: UUID,
    actor_id: UUID,
    actor_role: Role,
    user_id: UUID,
    *,
    memberships: MembershipRepository,
) -> None:
    """Retire un membre (`admin`), ou retire l'utilisateur lui-même : chacun peut quitter un
    espace, quel que soit son rôle, tant qu'il n'en est pas le dernier propriétaire."""
    leaving = actor_id == user_id
    if not leaving:
        require_role(actor_role, Role.ADMIN)
    members, target = await _locked_target(workspace_id, user_id, memberships)
    if not leaving:
        _require_owner_power(actor_role, target, None)
    check_owner_remains(members, target, None)
    await memberships.remove(target)
