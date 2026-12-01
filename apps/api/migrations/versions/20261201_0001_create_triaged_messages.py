"""create triaged_messages

Revision ID: 0001
Revises:
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "triaged_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("customer_name", sa.String(length=200), nullable=True),
        sa.Column("intent", sa.String(length=32), nullable=False),
        sa.Column("is_heat_case", sa.Boolean(), nullable=False),
        sa.Column("suggested_reply", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_triaged_messages_created_at", "triaged_messages", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_triaged_messages_created_at", table_name="triaged_messages")
    op.drop_table("triaged_messages")
