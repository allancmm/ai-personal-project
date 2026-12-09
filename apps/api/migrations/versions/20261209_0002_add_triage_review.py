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
    op.create_check_constraint(
        "ck_triaged_messages_review_complete",
        "triaged_messages",
        "(reviewed_at IS NULL AND reviewed_intent IS NULL AND reviewed_is_heat_case IS NULL AND sent_reply IS NULL)"
        " OR (reviewed_at IS NOT NULL AND reviewed_intent IS NOT NULL AND reviewed_is_heat_case IS NOT NULL"
        " AND sent_reply IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_triaged_messages_review_complete", "triaged_messages", type_="check")
    op.drop_column("triaged_messages", "reviewed_at")
    op.drop_column("triaged_messages", "sent_reply")
    op.drop_column("triaged_messages", "reviewed_is_heat_case")
    op.drop_column("triaged_messages", "reviewed_intent")
