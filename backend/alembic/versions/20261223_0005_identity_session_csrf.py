"""identity : empreinte du jeton CSRF de chaque session.

Les sessions ouvertes avant cette migration reçoivent une empreinte vide : aucun jeton ne
correspond, elles ne peuvent plus rien modifier et doivent se reconnecter.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "session",
        sa.Column("csrf_token_hash", sa.String(length=64), nullable=False, server_default=""),
        schema="identity",
    )
    op.alter_column("session", "csrf_token_hash", server_default=None, schema="identity")


def downgrade() -> None:
    op.drop_column("session", "csrf_token_hash", schema="identity")
