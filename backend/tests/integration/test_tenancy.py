"""Isolation par espace de travail (ADR-002), avec une table de test propre à ce fichier."""

from uuid import UUID

import pytest
from sqlalchemy import String, delete, select, text, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from projecthub.shared.ids import new_id
from projecthub.shared.tenancy import (
    SKIP_OPTION,
    WorkspaceMismatchError,
    WorkspaceScoped,
    bind_workspace,
)

WS_A = UUID("0193f6c0-0000-7000-8000-00000000000a")
WS_B = UUID("0193f6c0-0000-7000-8000-00000000000b")


class _TestBase(DeclarativeBase):
    pass


class Note(WorkspaceScoped, _TestBase):
    __tablename__ = "tenancy_probe"
    __table_args__ = ({"schema": "shared"},)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50))


@pytest.fixture
async def notes(db_session):
    """Deux notes dans l'espace A, une dans l'espace B, écrites sans filtre."""
    await db_session.execute(
        text(
            "CREATE TABLE shared.tenancy_probe "
            "(id uuid PRIMARY KEY, workspace_id uuid NOT NULL, title varchar(50) NOT NULL)"
        )
    )
    ids = {"a1": new_id(), "a2": new_id(), "b1": new_id()}
    for name, workspace in (("a1", WS_A), ("a2", WS_A), ("b1", WS_B)):
        await db_session.execute(
            text("INSERT INTO shared.tenancy_probe VALUES (:id, :ws, :title)"),
            {"id": ids[name], "ws": workspace, "title": name},
        )
    return ids


async def titles(db_session) -> set[str]:
    return set(await db_session.scalars(select(Note.title)))


async def test_a_session_only_sees_its_workspace(db_session, notes):
    bind_workspace(db_session, WS_A)
    assert await titles(db_session) == {"a1", "a2"}


async def test_get_by_id_does_not_cross_workspaces(db_session, notes):
    bind_workspace(db_session, WS_A)
    assert await db_session.get(Note, notes["b1"]) is None
    assert (await db_session.get(Note, notes["a1"])).title == "a1"


async def test_a_session_without_workspace_sees_nothing(db_session, notes):
    """Invariant : sans espace dans le contexte, aucune donnée d'un espace n'est lisible."""
    bind_workspace(db_session, None)
    assert await titles(db_session) == set()


async def test_explicit_cross_workspace_queries_must_opt_out(db_session, notes):
    bind_workspace(db_session, WS_A)
    rows = await db_session.scalars(select(Note.title).execution_options(**{SKIP_OPTION: True}))
    assert set(rows) == {"a1", "a2", "b1"}


async def test_bulk_update_and_delete_stay_in_the_workspace(db_session, notes):
    bind_workspace(db_session, WS_A)
    await db_session.execute(update(Note).values(title="changed"))
    await db_session.execute(delete(Note).where(Note.title == "changed"))

    remaining = await db_session.scalars(
        text("SELECT title FROM shared.tenancy_probe ORDER BY title")
    )
    assert list(remaining) == ["b1"]


async def test_insert_takes_the_session_workspace(db_session, notes):
    bind_workspace(db_session, WS_B)
    note = Note(id=new_id(), title="b2")
    db_session.add(note)
    await db_session.flush()
    assert note.workspace_id == WS_B


async def test_insert_into_another_workspace_is_refused(db_session, notes):
    bind_workspace(db_session, WS_A)
    db_session.add(Note(id=new_id(), title="x", workspace_id=WS_B))
    with pytest.raises(WorkspaceMismatchError):
        await db_session.flush()


async def test_insert_without_any_workspace_is_refused(db_session, notes):
    bind_workspace(db_session, None)
    db_session.add(Note(id=new_id(), title="x"))
    with pytest.raises(WorkspaceMismatchError):
        await db_session.flush()
