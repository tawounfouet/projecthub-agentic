"""Version des espaces et des appartenances (concurrence optimiste).

L'API exige `If-Match` sur tout `PATCH` (interfaces, section 2) : l'espace (nom) et
l'appartenance (rôle) portent donc une version, renvoyée en `ETag`.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table in ("workspace", "membership"):
        op.add_column(
            table,
            sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
            schema="workspace",
        )


def downgrade() -> None:
    for table in ("membership", "workspace"):
        op.drop_column(table, "version", schema="workspace")
