"""Schémas des modules de N0 et extension citext.

Un schéma PostgreSQL par module (ADR-001). citext sert aux e-mails insensibles à la casse
(modélisation, section 1.4).

Revision ID: 0001
Revises:
Create Date: 2026-12-23
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMAS = ("identity", "workspace")


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    for schema in SCHEMAS:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")


def downgrade() -> None:
    # RESTRICT : échoue si un schéma contient encore des objets, plutôt que de les détruire.
    for schema in reversed(SCHEMAS):
        op.execute(f"DROP SCHEMA IF EXISTS {schema} RESTRICT")
    op.execute("DROP EXTENSION IF EXISTS citext")
