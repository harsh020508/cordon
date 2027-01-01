"""Add measured time-spent columns to scenario and assessment attempts.

Revision ID: 0006_advanced_learning
Revises: 0005_platform_upgrade
Create Date: 2026-12-30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_advanced_learning"
down_revision = "0005_platform_upgrade"
branch_labels = None
depends_on = None

TABLES = ("scenario_attempts", "assessment_attempts")


def _columns(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(table):
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade() -> None:
    # Older migrations use Base.metadata.create_all, so a fresh database may
    # already contain these columns. Add each column only when it is missing.
    for table in TABLES:
        if "duration_seconds" not in _columns(table):
            op.add_column(table, sa.Column("duration_seconds", sa.Integer(), nullable=True))


def downgrade() -> None:
    for table in TABLES:
        if "duration_seconds" in _columns(table):
            with op.batch_alter_table(table) as batch:
                batch.drop_column("duration_seconds")
