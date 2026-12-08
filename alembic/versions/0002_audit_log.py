"""Add the product audit log.

Revision ID: 0002_audit_log
Revises: bf151248b666
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_audit_log"
down_revision = "bf151248b666"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing installations may already have created this table by hand.
    op.create_table(
        "audit_log",
        sa.Column("log_id", sa.Integer(), primary_key=True),
        sa.Column("user_login", sa.String()),
        sa.Column("action", sa.String()),
        sa.Column("details", sa.Text()),
        sa.Column("event_time", sa.DateTime(), server_default=sa.func.now()),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table("audit_log")
