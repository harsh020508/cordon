"""Add gamification, JWT revocation, password reset, deepfake and ML metadata tables.

Revision ID: 0002_upgrade_schema
Revises: 0001_initial
Create Date: 2026-12-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.database import Base
import app.models  # noqa: F401

revision = "0002_upgrade_schema"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _has_column(inspector, table: str, column: str) -> bool:
    return any(col["name"] == column for col in inspector.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    # Create any brand new tables defined in metadata.
    Base.metadata.create_all(bind=bind)

    if "users" in tables:
        if not _has_column(inspector, "users", "avatar_key"):
            op.add_column("users", sa.Column("avatar_key", sa.String(32), nullable=False, server_default="grid"))
        if not _has_column(inspector, "users", "xp"):
            op.add_column("users", sa.Column("xp", sa.Integer(), nullable=False, server_default="0"))
        if not _has_column(inspector, "users", "level"):
            op.add_column("users", sa.Column("level", sa.Integer(), nullable=False, server_default="1"))
        if not _has_column(inspector, "users", "streak_days"):
            op.add_column("users", sa.Column("streak_days", sa.Integer(), nullable=False, server_default="0"))
        if not _has_column(inspector, "users", "best_streak"):
            op.add_column("users", sa.Column("best_streak", sa.Integer(), nullable=False, server_default="0"))
        if not _has_column(inspector, "users", "last_active_date"):
            op.add_column("users", sa.Column("last_active_date", sa.String(10), nullable=True))

    if "scenario_attempts" in tables:
        if not _has_column(inspector, "scenario_attempts", "xp_earned"):
            op.add_column("scenario_attempts", sa.Column("xp_earned", sa.Integer(), nullable=False, server_default="0"))

    if "analysis_history" in tables:
        if not _has_column(inspector, "analysis_history", "model_name"):
            op.add_column(
                "analysis_history",
                sa.Column("model_name", sa.String(40), nullable=False, server_default="logistic_regression"),
            )
        if not _has_column(inspector, "analysis_history", "risk_score"):
            op.add_column("analysis_history", sa.Column("risk_score", sa.Integer(), nullable=False, server_default="0"))
        if not _has_column(inspector, "analysis_history", "risk_level"):
            op.add_column(
                "analysis_history",
                sa.Column("risk_level", sa.String(16), nullable=False, server_default="low"),
            )
        if not _has_column(inspector, "analysis_history", "consented_message"):
            op.add_column("analysis_history", sa.Column("consented_message", sa.Text(), nullable=True))


def downgrade() -> None:
    for table in (
        "recommendations",
        "deepfake_attempts",
        "deepfake_cases",
        "user_achievements",
        "achievements",
        "password_reset_tokens",
        "revoked_tokens",
    ):
        op.drop_table(table)
