"""add triage review

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("triaged_messages", sa.Column("reviewed_intent", sa.String(length=32), nullable=True))
    op.add_column("triaged_messages", sa.Column("reviewed_is_heat_case", sa.Boolean(), nullable=True))
    op.add_column("triaged_messages", sa.Column("sent_reply", sa.Text(), nullable=True))
    op.add_column("triaged_messages", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_triaged_messages_reviewed_at", "triaged_messages", ["reviewed_at"])


def downgrade() -> None:
    op.drop_index("ix_triaged_messages_reviewed_at", table_name="triaged_messages")
    op.drop_column("triaged_messages", "reviewed_at")
    op.drop_column("triaged_messages", "sent_reply")
    op.drop_column("triaged_messages", "reviewed_is_heat_case")
    op.drop_column("triaged_messages", "reviewed_intent")
