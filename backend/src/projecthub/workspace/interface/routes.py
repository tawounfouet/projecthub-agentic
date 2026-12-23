"""Routes HTTP des espaces, de leurs membres et des invitations (interfaces, section 3.2)."""

import json
import logging
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Path, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from projecthub.identity.api import find_user_id_by_email, get_user_summaries
from projecthub.shared.email import EmailMessage
from projecthub.shared.errors import NotFoundError, ValidationFailedError
from projecthub.shared.http.idempotent import idempotent_request
from projecthub.shared.http.pagination import Page, PageRequest, encode_cursor, page_request
from projecthub.shared.http.versioning import parse_if_match, set_etag
from projecthub.shared.idempotency import IdempotencyStore
from projecthub.shared.tenancy import bind_workspace
from projecthub.shared.uow import UnitOfWork
from projecthub.workspace.application.invitations import (
    Acceptance,
    accept_invitation,
    accept_invitation_by_id,
    invitation_email,
    invite,
    revoke_invitation,
)
from projecthub.workspace.application.workspaces import (
    change_member_role,
    create_workspace,
    remove_member,
    rename_workspace,
    require_role,
)
from projecthub.workspace.domain.errors import LastOwnerError
from projecthub.workspace.domain.invitation import Invitation
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import Membership, Workspace
from projecthub.workspace.infrastructure.repositories import (
    Position,
    SqlInvitationRepository,
    SqlMembershipRepository,
    SqlWorkspaceRepository,
    is_owner_rule_violation,
)
from projecthub.workspace.interface.dependencies import CurrentUser, CurrentWorkspace, Uow

logger = logging.getLogger("projecthub.workspace")

router = APIRouter(prefix="/v1/workspaces", tags=["espaces"])
invitations_router = APIRouter(prefix="/v1/invitations", tags=["espaces"])
# Invitations reçues par l'utilisateur connecté (écran E02), tous espaces confondus.
my_invitations_router = APIRouter(prefix="/v1/me/invitations", tags=["espaces"])

Pagination = Annotated[PageRequest, Depends(page_request)]
IfMatch = Annotated[str | None, Header(alias="If-Match")]


class WorkspaceOut(BaseModel):
    id: UUID
    name: str
    slug: str
    role: Role = Field(description="Rôle de l'utilisateur courant dans l'espace")
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, workspace: Workspace, role: Role) -> "WorkspaceOut":
        return cls(
            id=workspace.id,
            name=workspace.name,
            slug=workspace.slug,
            role=role,
            version=workspace.version,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
        )


class MemberOut(BaseModel):
    user_id: UUID
    display_name: str
    email: str
    role: Role
    version: int
    joined_at: datetime


class CreateWorkspaceBody(BaseModel):
    name: str = Field(max_length=200, examples=["WebTech Solutions"])
    slug: str | None = Field(
        default=None,
        max_length=48,
        description="Facultatif : dérivé du nom s'il est absent",
        examples=["webtech-solutions"],
    )


class RenameWorkspaceBody(BaseModel):
    name: str = Field(max_length=200)


class ChangeRoleBody(BaseModel):
    role: Role


def _position(cursor: dict | None) -> Position | None:
    if cursor is None:
        return None
    try:
        return datetime.fromisoformat(cursor["joined_at"]), UUID(cursor["id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationFailedError("Curseur de pagination invalide.") from exc


def _next_cursor(last: Membership | None, count: int, limit: int) -> str | None:
    if last is None or count < limit:
        return None
    return encode_cursor({"joined_at": last.joined_at.isoformat(), "id": str(last.id)})


async def _commit(uow: UnitOfWork) -> None:
    """Le trigger « au moins un propriétaire » s'exécute au commit : il rattrape les cas que la
    règle du domaine n'a pas vus (deux requêtes simultanées), avec la même erreur."""
    try:
        await uow.commit()
    except IntegrityError as exc:
        if is_owner_rule_violation(exc):
            raise LastOwnerError("Promouvez d'abord un autre membre propriétaire.") from exc
        raise


async def _workspace(scope_uow: UnitOfWork, workspace_id: UUID) -> Workspace:
    workspace = await SqlWorkspaceRepository(scope_uow.session).get(workspace_id)
    if workspace is None:  # supprimé entre-temps
        raise NotFoundError("Espace introuvable.")
    return workspace


@router.get("", response_model=Page[WorkspaceOut])
async def list_workspaces(user: CurrentUser, uow: Uow, page: Pagination) -> Page[WorkspaceOut]:
    """Espaces dont l'utilisateur est membre, dans l'ordre où il les a rejoints."""
    rows = await SqlWorkspaceRepository(uow.session).list_for_user(
        user.id, limit=page.limit, after=_position(page.cursor)
    )
    last = rows[-1][1] if rows else None
    return Page(
        data=[WorkspaceOut.of(w, m.role) for w, m in rows],
        next_cursor=_next_cursor(last, len(rows), page.limit),
    )


@router.post("", status_code=201, response_model=WorkspaceOut)
async def post_workspace(
    body: CreateWorkspaceBody, request: Request, user: CurrentUser, uow: Uow
) -> Response:
    """Crée un espace ; le créateur en devient propriétaire. Accepte `Idempotency-Key`."""
    store = IdempotencyStore(uow.session, request.app.state.clock)
    idem = await idempotent_request(request, store, scope=f"user:{user.id}")
    if idem is not None and (replay := await idem.replay()) is not None:
        replay.headers["Location"] = f"/v1/workspaces/{json.loads(replay.body)['slug']}"
        return replay

    workspace, owner = await create_workspace(
        name=body.name,
        slug=body.slug,
        owner_id=user.id,
        workspaces=SqlWorkspaceRepository(uow.session),
        memberships=SqlMembershipRepository(uow.session),
        clock=request.app.state.clock,
    )
    payload = WorkspaceOut.of(workspace, owner.role).model_dump(mode="json")
    if idem is not None:
        await idem.remember(201, payload)
    await _commit(uow)

    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = f"/v1/workspaces/{workspace.slug}"
    set_etag(response, workspace.version)
    return response


@router.get("/{ws}", response_model=WorkspaceOut)
async def get_workspace(scope: CurrentWorkspace, response: Response) -> WorkspaceOut:
    require_role(scope.role, Role.GUEST)
    workspace = await _workspace(scope.uow, scope.workspace_id)
    set_etag(response, workspace.version)
    return WorkspaceOut.of(workspace, scope.role)


@router.patch("/{ws}", response_model=WorkspaceOut)
async def patch_workspace(
    body: RenameWorkspaceBody,
    scope: CurrentWorkspace,
    request: Request,
    response: Response,
    if_match: IfMatch = None,
) -> WorkspaceOut:
    require_role(scope.role, Role.ADMIN)
    expected = parse_if_match(if_match)
    workspace = await rename_workspace(
        await _workspace(scope.uow, scope.workspace_id),
        scope.role,
        body.name,
        expected_version=expected,
        workspaces=SqlWorkspaceRepository(scope.uow.session),
        clock=request.app.state.clock,
    )
    await _commit(scope.uow)
    set_etag(response, workspace.version)
    return WorkspaceOut.of(workspace, scope.role)


@router.get("/{ws}/members", response_model=Page[MemberOut])
async def list_members(scope: CurrentWorkspace, page: Pagination) -> Page[MemberOut]:
    require_role(scope.role, Role.MEMBER)
    members = await SqlMembershipRepository(scope.uow.session).page_for_workspace(
        limit=page.limit, after=_position(page.cursor)
    )
    users = await get_user_summaries(scope.uow.session, (m.user_id for m in members))
    data = [
        MemberOut(
            user_id=m.user_id,
            display_name=users[m.user_id].display_name,
            email=users[m.user_id].email,
            role=m.role,
            version=m.version,
            joined_at=m.joined_at,
        )
        for m in members
        if m.user_id in users
    ]
    last = members[-1] if members else None
    return Page(data=data, next_cursor=_next_cursor(last, len(members), page.limit))


async def _member_out(scope_uow: UnitOfWork, member: Membership) -> MemberOut:
    user = (await get_user_summaries(scope_uow.session, [member.user_id]))[member.user_id]
    return MemberOut(
        user_id=member.user_id,
        display_name=user.display_name,
        email=user.email,
        role=member.role,
        version=member.version,
        joined_at=member.joined_at,
    )


@router.patch("/{ws}/members/{user_id}", response_model=MemberOut)
async def patch_member(
    user_id: UUID,
    body: ChangeRoleBody,
    scope: CurrentWorkspace,
    response: Response,
    if_match: IfMatch = None,
) -> MemberOut:
    """Change le rôle d'un membre : `admin` au moins, `owner` pour toucher un propriétaire."""
    require_role(scope.role, Role.ADMIN)
    expected = parse_if_match(if_match)
    member = await change_member_role(
        scope.workspace_id,
        scope.role,
        user_id,
        body.role,
        expected_version=expected,
        memberships=SqlMembershipRepository(scope.uow.session),
    )
    out = await _member_out(scope.uow, member)
    await _commit(scope.uow)
    set_etag(response, member.version)
    return out


@router.delete("/{ws}/members/{user_id}", status_code=204)
async def delete_member(user_id: UUID, scope: CurrentWorkspace) -> Response:
    """Retire un membre (`admin`), ou quitte l'espace quand `user_id` est le sien (tout rôle).
    Refusé pour le dernier propriétaire."""
    await remove_member(
        scope.workspace_id,
        scope.user.id,
        scope.role,
        user_id,
        memberships=SqlMembershipRepository(scope.uow.session),
    )
    await _commit(scope.uow)
    return Response(status_code=204)


# Invitations


class InvitationOut(BaseModel):
    id: UUID
    email: str
    role: Role
    invited_by: UUID
    created_at: datetime
    expires_at: datetime

    @classmethod
    def of(cls, invitation: Invitation) -> "InvitationOut":
        return cls(
            id=invitation.id,
            email=invitation.email,
            role=invitation.role,
            invited_by=invitation.invited_by,
            created_at=invitation.created_at,
            expires_at=invitation.expires_at,
        )


class InviteBody(BaseModel):
    email: str = Field(max_length=320, examples=["grace@exemple.fr"])
    role: Role = Field(default=Role.MEMBER, description="admin, member ou guest")


class _WorkspaceMembers:
    """« Cette adresse est-elle déjà celle d'un membre ? », pour l'espace de la requête."""

    def __init__(self, uow: UnitOfWork, workspace_id: UUID) -> None:
        self._uow = uow
        self._workspace_id = workspace_id

    async def is_member(self, email: str) -> bool:
        user_id = await find_user_id_by_email(self._uow.session, email)
        if user_id is None:
            return False
        memberships = SqlMembershipRepository(self._uow.session)
        return await memberships.get(self._workspace_id, user_id) is not None


async def _send_later(request: Request, message: EmailMessage) -> None:
    try:
        await request.app.state.email_sender.send(message)
    except Exception:
        logger.exception("Échec de l'envoi d'une invitation")


def _invitation_position(cursor: dict | None) -> Position | None:
    if cursor is None:
        return None
    try:
        return datetime.fromisoformat(cursor["created_at"]), UUID(cursor["id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationFailedError("Curseur de pagination invalide.") from exc


@router.get("/{ws}/invitations", response_model=Page[InvitationOut])
async def list_invitations(
    scope: CurrentWorkspace, request: Request, page: Pagination
) -> Page[InvitationOut]:
    """Invitations en attente (ni acceptées, ni révoquées, ni expirées)."""
    require_role(scope.role, Role.ADMIN)
    items = await SqlInvitationRepository(scope.uow.session).page_pending(
        now=request.app.state.clock.now(),
        limit=page.limit,
        after=_invitation_position(page.cursor),
    )
    next_cursor = None
    if items and len(items) == page.limit:
        last = items[-1]
        next_cursor = encode_cursor({"created_at": last.created_at.isoformat(), "id": str(last.id)})
    return Page(data=[InvitationOut.of(i) for i in items], next_cursor=next_cursor)


@router.post("/{ws}/invitations", status_code=201, response_model=InvitationOut)
async def post_invitation(
    body: InviteBody, scope: CurrentWorkspace, request: Request, background: BackgroundTasks
) -> Response:
    """Invite par e-mail. L'e-mail part après le commit. Accepte `Idempotency-Key` : une
    requête rejouée ne renvoie pas d'e-mail."""
    require_role(scope.role, Role.ADMIN)
    state = request.app.state
    store = IdempotencyStore(scope.uow.session, state.clock)
    idem = await idempotent_request(request, store, scope=f"user:{scope.user.id}")
    if idem is not None and (replay := await idem.replay()) is not None:
        return replay

    limiter_key = f"invitations|{scope.workspace_id}"
    state.invitation_limiter.check(limiter_key)
    sent = await invite(
        workspace_id=scope.workspace_id,
        actor_id=scope.user.id,
        actor_role=scope.role,
        email=body.email,
        role=body.role,
        invitations=SqlInvitationRepository(scope.uow.session),
        members=_WorkspaceMembers(scope.uow, scope.workspace_id),
        clock=state.clock,
    )
    workspace = await _workspace(scope.uow, scope.workspace_id)
    payload = InvitationOut.of(sent.invitation).model_dump(mode="json")
    if idem is not None:
        await idem.remember(201, payload)
    await scope.uow.commit()
    state.invitation_limiter.record_failure(limiter_key)

    background.add_task(
        _send_later,
        request,
        invitation_email(
            sent.invitation,
            token=sent.token,
            workspace_name=workspace.name,
            inviter_name=scope.user.display_name,
            app_base_url=state.settings.app_base_url,
        ),
    )
    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = f"/v1/workspaces/{scope.slug}/invitations/{sent.invitation.id}"
    return response


@router.delete("/{ws}/invitations/{invitation_id}", status_code=204)
async def delete_invitation(
    invitation_id: UUID, scope: CurrentWorkspace, request: Request
) -> Response:
    """Révoque une invitation ; le lien envoyé ne fonctionne plus."""
    await revoke_invitation(
        invitation_id,
        scope.role,
        invitations=SqlInvitationRepository(scope.uow.session),
        clock=request.app.state.clock,
    )
    await scope.uow.commit()
    return Response(status_code=204)


@invitations_router.post("/{token}/accept", response_model=WorkspaceOut)
async def post_accept_invitation(
    token: Annotated[str, Path(max_length=256)],
    request: Request,
    user: CurrentUser,
    uow: Uow,
    response: Response,
) -> WorkspaceOut:
    """Accepte une invitation : l'utilisateur connecté doit être celui de l'adresse invitée.
    Déjà membre, il garde son rôle ; l'invitation est simplement consommée."""
    acceptance = await accept_invitation(
        token,
        user_id=user.id,
        user_email=user.email,
        invitations=SqlInvitationRepository(uow.session),
        memberships=SqlMembershipRepository(uow.session),
        enter_workspace=lambda workspace_id: bind_workspace(uow.session, workspace_id),
        clock=request.app.state.clock,
    )
    return await _accepted(uow, acceptance, response)


async def _accepted(uow: UnitOfWork, acceptance: Acceptance, response: Response) -> WorkspaceOut:
    workspace = await _workspace(uow, acceptance.invitation.workspace_id)
    await uow.commit()
    set_etag(response, workspace.version)
    return WorkspaceOut.of(workspace, acceptance.membership.role)


class ReceivedInvitationOut(BaseModel):
    """Invitation reçue : l'espace, le rôle proposé et qui invite."""

    id: UUID
    workspace_name: str
    workspace_slug: str
    role: Role
    invited_by_name: str
    created_at: datetime
    expires_at: datetime


@my_invitations_router.get("", response_model=list[ReceivedInvitationOut])
async def list_my_invitations(
    user: CurrentUser, uow: Uow, request: Request
) -> list[ReceivedInvitationOut]:
    """Invitations en attente adressées à l'adresse de l'utilisateur connecté (au plus 50)."""
    rows = await SqlInvitationRepository(uow.session).pending_for_email(
        user.email, now=request.app.state.clock.now()
    )
    inviters = await get_user_summaries(uow.session, (i.invited_by for i, _ in rows))
    return [
        ReceivedInvitationOut(
            id=invitation.id,
            workspace_name=workspace.name,
            workspace_slug=workspace.slug,
            role=invitation.role,
            invited_by_name=(
                inviters[invitation.invited_by].display_name
                if invitation.invited_by in inviters
                else "Un administrateur"
            ),
            created_at=invitation.created_at,
            expires_at=invitation.expires_at,
        )
        for invitation, workspace in rows
    ]


@my_invitations_router.post("/{invitation_id}/accept", response_model=WorkspaceOut)
async def post_accept_my_invitation(
    invitation_id: UUID, request: Request, user: CurrentUser, uow: Uow, response: Response
) -> WorkspaceOut:
    """Accepte une invitation reçue, sans le lien de l'e-mail : le compte connecté a une adresse
    confirmée. Une invitation adressée à quelqu'un d'autre est introuvable (404)."""
    acceptance = await accept_invitation_by_id(
        invitation_id,
        user_id=user.id,
        user_email=user.email,
        invitations=SqlInvitationRepository(uow.session),
        memberships=SqlMembershipRepository(uow.session),
        enter_workspace=lambda workspace_id: bind_workspace(uow.session, workspace_id),
        clock=request.app.state.clock,
    )
    return await _accepted(uow, acceptance, response)
