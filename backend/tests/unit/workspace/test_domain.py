from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from projecthub.shared.clock import FixedClock
from projecthub.workspace.domain.errors import (
    InvalidInvitationError,
    InvalidSlugError,
    InvalidWorkspaceNameError,
    InvitationUnavailableError,
    LastOwnerError,
)
from projecthub.workspace.domain.invitation import Invitation
from projecthub.workspace.domain.role import Role
from projecthub.workspace.domain.workspace import (
    Membership,
    Workspace,
    check_owner_remains,
    slugify,
)

NOW = datetime(2027, 1, 12, 9, 0, tzinfo=UTC)
WS = UUID("0193f6c0-0000-7000-8000-00000000000a")
ALICE = UUID("0193f6b1-0000-7000-8000-000000000001")
BOB = UUID("0193f6b1-0000-7000-8000-000000000002")


@pytest.fixture
def clock():
    return FixedClock(NOW)


# Espace


def test_slug_is_derived_from_the_name(clock):
    workspace = Workspace.create(name="  WebTech   Solutions ", created_by=ALICE, clock=clock)
    assert workspace.name == "WebTech Solutions"
    assert workspace.slug == "webtech-solutions"


def test_slugify_removes_accents_and_symbols():
    assert slugify("École R&D -- Projets été") == "ecole-r-d-projets-ete"


@pytest.mark.parametrize("slug", ["ab", "-abc", "abc-", "ABC", "a b c", "x" * 49])
def test_invalid_slugs_are_refused(clock, slug):
    with pytest.raises(InvalidSlugError):
        Workspace.create(name="Espace", created_by=ALICE, clock=clock, slug=slug)


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
def test_name_must_be_between_1_and_80_characters(clock, name):
    with pytest.raises(InvalidWorkspaceNameError):
        Workspace.create(name=name, created_by=ALICE, clock=clock, slug="espace")


# Rôles


def test_roles_are_ordered():
    assert Role.OWNER.at_least(Role.ADMIN)
    assert Role.ADMIN.at_least(Role.ADMIN)
    assert not Role.MEMBER.at_least(Role.ADMIN)
    assert Role.GUEST.at_least(Role.GUEST)


# Au moins un propriétaire


def member(user, role, clock):
    return Membership.join(workspace_id=WS, user_id=user, role=role, clock=clock)


def test_the_last_owner_can_neither_leave_nor_be_demoted(clock):
    alice = member(ALICE, Role.OWNER, clock)
    bob = member(BOB, Role.MEMBER, clock)
    with pytest.raises(LastOwnerError):
        check_owner_remains([alice, bob], alice, None)
    with pytest.raises(LastOwnerError):
        check_owner_remains([alice, bob], alice, Role.ADMIN)


def test_an_owner_can_leave_when_another_owner_remains(clock):
    alice = member(ALICE, Role.OWNER, clock)
    bob = member(BOB, Role.OWNER, clock)
    check_owner_remains([alice, bob], alice, None)
    check_owner_remains([alice, bob], alice, Role.MEMBER)


def test_other_members_are_not_concerned(clock):
    alice = member(ALICE, Role.OWNER, clock)
    bob = member(BOB, Role.ADMIN, clock)
    check_owner_remains([alice, bob], bob, None)
    check_owner_remains([alice], alice, Role.OWNER)


# Invitations


def invitation(clock, role=Role.MEMBER, email="invite@exemple.fr"):
    return Invitation.create(
        workspace_id=WS, email=email, role=role, invited_by=ALICE, token_hash="h", clock=clock
    )


def test_invitation_can_be_accepted_once(clock):
    inv = invitation(clock)
    inv.accept(clock)
    assert inv.accepted_at == NOW
    with pytest.raises(InvitationUnavailableError):
        inv.accept(clock)


def test_expired_or_revoked_invitations_are_refused(clock):
    expired = invitation(clock)
    clock.advance(timedelta(days=7))
    with pytest.raises(InvitationUnavailableError):
        expired.accept(clock)

    revoked = invitation(clock)
    revoked.revoke(clock)
    with pytest.raises(InvitationUnavailableError):
        revoked.accept(clock)


def test_an_accepted_invitation_cannot_be_revoked(clock):
    inv = invitation(clock)
    inv.accept(clock)
    with pytest.raises(InvitationUnavailableError):
        inv.revoke(clock)


def test_owners_are_not_invited_directly(clock):
    with pytest.raises(InvalidInvitationError):
        invitation(clock, role=Role.OWNER)


def test_invitation_needs_an_email(clock):
    with pytest.raises(InvalidInvitationError):
        invitation(clock, email="pas-une-adresse")


# Versions (concurrence optimiste, If-Match)


def test_renaming_bumps_the_version_only_when_the_name_changes(clock):
    workspace = Workspace.create(name="WebTech Solutions", created_by=ALICE, clock=clock)
    assert workspace.version == 1
    workspace.rename("  WebTech   Solutions ", clock)
    assert workspace.version == 1
    workspace.rename("WebTech Forge", clock)
    assert (workspace.name, workspace.version) == ("WebTech Forge", 2)


def test_changing_a_role_bumps_the_membership_version(clock):
    membership = member(ALICE, Role.MEMBER, clock)
    membership.change_role(Role.MEMBER)
    assert membership.version == 1
    membership.change_role(Role.ADMIN)
    assert (membership.role, membership.version) == (Role.ADMIN, 2)


# Invitations : adresse et expiration


def test_an_invitation_is_only_for_its_address(clock):
    inv = invitation(clock, email="Grace@Exemple.fr")
    assert inv.addressed_to("grace@exemple.fr ")
    assert not inv.addressed_to("autre@exemple.fr")


def test_an_expired_invitation_is_closed_when_reinviting(clock):
    inv = invitation(clock)
    assert not inv.close_if_expired(clock)
    later = FixedClock(NOW + timedelta(days=8))
    assert inv.close_if_expired(later)
    assert inv.revoked_at is not None
    assert not inv.close_if_expired(later)
