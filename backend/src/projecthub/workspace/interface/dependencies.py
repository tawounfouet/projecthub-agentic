"""Résolution de l'espace d'une requête : `/v1/workspaces/{ws}/...`.

Une seule transaction par requête : l'unité de travail de la requête (partagée avec
l'authentification) lit l'espace et l'appartenance de l'utilisateur, puis est liée à l'espace.
À partir de là, toutes les tables `WorkspaceScoped` sont filtrées sur cet espace (ADR-002).

Un espace inconnu et un espace dont l'utilisateur n'est pas membre donnent exactement la même
réponse, `404 not_found` : l'API ne révèle pas quels espaces existent.
"""

from dataclasses import dataclass, replace
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path, Request

from projecthub.identity.api import AuthenticatedUser, require_user
from projecthub.shared.errors import NotFoundError
from projecthub.shared.http.dependencies import get_request_context, get_uow
from projecthub.shared.tenancy import bind_workspace
from projecthub.shared.uow import UnitOfWork
from projecthub.workspace.domain.role import Role
from projecthub.workspace.infrastructure.repositories import (
    SqlMembershipRepository,
    SqlWorkspaceRepository,
)

Uow = Annotated[UnitOfWork, Depends(get_uow)]
CurrentUser = Annotated[AuthenticatedUser, Depends(require_user)]


@dataclass(frozen=True, slots=True)
class WorkspaceScope:
    """L'espace de la requête, l'utilisateur et son rôle, et l'unité de travail liée à l'espace.

    Objet de transfert : les autres modules le reçoivent par `workspace.api.CurrentWorkspace`.
    `role` est une `StrEnum` (`"owner"`, `"admin"`, `"member"`, `"guest"`).
    """

    workspace_id: UUID
    slug: str
    user: AuthenticatedUser
    role: Role
    uow: UnitOfWork


async def workspace_scope(
    ws: Annotated[str, Path(max_length=48, description="Slug de l'espace")],
    request: Request,
    user: CurrentUser,
    uow: Uow,
) -> WorkspaceScope:
    workspace = await SqlWorkspaceRepository(uow.session).get_by_slug(ws)
    membership = (
        await SqlMembershipRepository(uow.session).get(workspace.id, user.id)
        if workspace is not None
        else None
    )
    if workspace is None or membership is None:
        raise NotFoundError("Espace introuvable.")
    bind_workspace(uow.session, workspace.id)
    request.state.context = replace(
        get_request_context(request), workspace_id=workspace.id, role=membership.role.value
    )
    return WorkspaceScope(
        workspace_id=workspace.id, slug=workspace.slug, user=user, role=membership.role, uow=uow
    )


CurrentWorkspace = Annotated[WorkspaceScope, Depends(workspace_scope)]
