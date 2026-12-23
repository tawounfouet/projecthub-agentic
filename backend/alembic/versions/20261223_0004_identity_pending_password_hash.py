"""identity : mot de passe en attente porté par le lien de vérification.

Le mot de passe choisi à l'inscription n'est appliqué au compte qu'à la vérification de
l'e-mail (protection contre le pré-détournement de compte).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "one_time_token",
        sa.Column("pending_password_hash", sa.Text(), nullable=True),
        schema="identity",
    )


def downgrade() -> None:
    op.drop_column("one_time_token", "pending_password_hash", schema="identity")
