"""Isolation par espace de travail, appliquée de façon centralisée (ADR-002).

Toute table qui appartient à un espace utilise le mixin `WorkspaceScoped`. Chaque session porte
l'espace courant (`bind_workspace`) ; un écouteur SQLAlchemy ajoute alors
`workspace_id = <espace courant>` à toutes les lectures, mises à jour et suppressions ORM qui
touchent ces tables, et vérifie les insertions. Le code des modules n'écrit jamais ce filtre.

Une session sans espace ne voit aucune ligne d'un espace. Les rares requêtes légitimement
transverses (lister les espaces d'un utilisateur, par exemple) le déclarent explicitement avec
`.execution_options(skip_workspace_filter=True)`.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import event
from sqlalchemy.orm import Mapped, ORMExecuteState, Session, mapped_column, with_loader_criteria

from projecthub.shared.errors import ProjectHubError

WORKSPACE_KEY = "workspace_id"
SKIP_OPTION = "skip_workspace_filter"


class WorkspaceScoped:
    """Mixin des modèles qui appartiennent à un espace de travail."""

    workspace_id: Mapped[UUID] = mapped_column(index=True)


class WorkspaceMismatchError(ProjectHubError):
    """Erreur de programmation : écriture d'une ligne dans un autre espace que celui de la
    session. Ne doit jamais arriver jusqu'à un utilisateur."""

    code = "workspace_mismatch"
    status = 500
    title = "Erreur interne"


def bind_workspace(session: Any, workspace_id: UUID | None) -> None:
    """Fixe l'espace courant d'une session (`Session` ou `AsyncSession`)."""
    session.info[WORKSPACE_KEY] = workspace_id


def current_workspace(session: Any) -> UUID | None:
    return session.info.get(WORKSPACE_KEY)


@event.listens_for(Session, "do_orm_execute")
def _filter_by_workspace(state: ORMExecuteState) -> None:
    if not (state.is_select or state.is_update or state.is_delete):
        return
    if state.is_column_load or state.is_relationship_load:
        return  # l'objet parent a déjà été filtré
    if state.execution_options.get(SKIP_OPTION, False):
        return
    workspace_id = state.session.info.get(WORKSPACE_KEY)
    # Sans espace courant, `workspace_id == None` devient `IS NULL` : aucune ligne (NOT NULL).
    state.statement = state.statement.options(
        with_loader_criteria(
            WorkspaceScoped,
            lambda cls: cls.workspace_id == workspace_id,
            include_aliases=True,
        )
    )


@event.listens_for(Session, "before_flush")
def _check_new_rows(session: Session, flush_context: Any, instances: Any) -> None:
    workspace_id = session.info.get(WORKSPACE_KEY)
    for obj in session.new:
        if not isinstance(obj, WorkspaceScoped):
            continue
        if obj.workspace_id is None:
            if workspace_id is None:
                raise WorkspaceMismatchError("Insertion sans espace de travail.")
            obj.workspace_id = workspace_id
        elif workspace_id is not None and obj.workspace_id != workspace_id:
            raise WorkspaceMismatchError("Insertion dans un autre espace que celui de la session.")
