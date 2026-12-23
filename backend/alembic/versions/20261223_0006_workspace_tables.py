"""workspace : tables workspace, membership, invitation et règle « au moins un propriétaire ».

La règle est garantie par un trigger de contrôle différé (modélisation, section 11.1) : il
s'exécute au commit, après avoir verrouillé la ligne de l'espace, pour que deux transactions
simultanées ne retirent pas chacune un propriétaire différent.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

OWNER_CHECK = """
CREATE FUNCTION workspace.check_has_owner() RETURNS trigger AS $$
DECLARE
    ws uuid;
BEGIN
    IF TG_TABLE_NAME = 'workspace' THEN
        ws := NEW.id;
    ELSIF TG_OP = 'DELETE' THEN
        ws := OLD.workspace_id;
    ELSE
        ws := NEW.workspace_id;
    END IF;
    -- Verrou sur l'espace : les contrôles concurrents sur un même espace passent l'un après
    -- l'autre, et le second voit ce que le premier a validé.
    PERFORM 1 FROM workspace.workspace WHERE id = ws FOR UPDATE;
    IF FOUND AND NOT EXISTS (
        SELECT 1 FROM workspace.membership m WHERE m.workspace_id = ws AND m.role = 'owner'
    ) THEN
        RAISE EXCEPTION 'workspace % must keep at least one owner', ws
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_workspace_has_owner';
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER membership_keeps_owner
    AFTER UPDATE OR DELETE ON workspace.membership
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION workspace.check_has_owner();

CREATE CONSTRAINT TRIGGER workspace_starts_with_owner
    AFTER INSERT ON workspace.workspace
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION workspace.check_has_owner();
"""

DROP_OWNER_CHECK = """
DROP TRIGGER IF EXISTS workspace_starts_with_owner ON workspace.workspace;
DROP TRIGGER IF EXISTS membership_keeps_owner ON workspace.membership;
DROP FUNCTION IF EXISTS workspace.check_has_owner();
"""

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workspace",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("slug", sa.String(length=48), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by"], ["identity.user.id"], name=op.f("fk_workspace_created_by_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspace")),
        sa.UniqueConstraint("slug", name=op.f("uq_workspace_slug")),
        schema="workspace",
    )
    op.create_table(
        "invitation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('admin', 'member', 'guest')", name=op.f("ck_invitation_role")),
        sa.ForeignKeyConstraint(
            ["invited_by"], ["identity.user.id"], name=op.f("fk_invitation_invited_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspace.workspace.id"],
            name=op.f("fk_invitation_workspace_id_workspace"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitation")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_invitation_token_hash")),
        schema="workspace",
    )
    op.create_index(
        op.f("ix_invitation_workspace_id"),
        "invitation",
        ["workspace_id"],
        unique=False,
        schema="workspace",
    )
    op.create_index(
        "uq_invitation_pending_email",
        "invitation",
        ["workspace_id", "email"],
        unique=True,
        schema="workspace",
        postgresql_where=sa.text("accepted_at IS NULL AND revoked_at IS NULL"),
    )
    op.create_table(
        "membership",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'member', 'guest')", name=op.f("ck_membership_role")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["identity.user.id"],
            name=op.f("fk_membership_user_id_user"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspace.workspace.id"],
            name=op.f("fk_membership_workspace_id_workspace"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_membership")),
        sa.UniqueConstraint(
            "workspace_id", "user_id", name=op.f("uq_membership_workspace_id_user_id")
        ),
        schema="workspace",
    )
    op.create_index(
        "ix_membership_user_id", "membership", ["user_id"], unique=False, schema="workspace"
    )
    op.create_index(
        op.f("ix_membership_workspace_id"),
        "membership",
        ["workspace_id"],
        unique=False,
        schema="workspace",
    )
    op.execute(OWNER_CHECK)


def downgrade() -> None:
    op.execute(DROP_OWNER_CHECK)
    op.drop_index(op.f("ix_membership_workspace_id"), table_name="membership", schema="workspace")
    op.drop_index("ix_membership_user_id", table_name="membership", schema="workspace")
    op.drop_table("membership", schema="workspace")
    op.drop_index(
        "uq_invitation_pending_email",
        table_name="invitation",
        schema="workspace",
        postgresql_where=sa.text("accepted_at IS NULL AND revoked_at IS NULL"),
    )
    op.drop_index(op.f("ix_invitation_workspace_id"), table_name="invitation", schema="workspace")
    op.drop_table("invitation", schema="workspace")
    op.drop_table("workspace", schema="workspace")
