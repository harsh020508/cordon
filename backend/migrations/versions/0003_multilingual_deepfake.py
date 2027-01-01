"""Add multilingual media and investigation columns to deepfake tables.

Revision ID: 0003_multilingual_deepfake
Revises: 0002_upgrade_schema
Create Date: 2026-12-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_multilingual_deepfake"
down_revision = "0002_upgrade_schema"
branch_labels = None
depends_on = None


def _has_column(inspector, table: str, column: str) -> bool:
    return any(col["name"] == column for col in inspector.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "deepfake_cases" in tables:
        additions = [
            ("speaker_name", sa.Column("speaker_name", sa.String(120), nullable=False, server_default="")),
            ("speaker_role", sa.Column("speaker_role", sa.String(120), nullable=False, server_default="")),
            ("organization", sa.Column("organization", sa.String(120), nullable=False, server_default="")),
            ("theme_color", sa.Column("theme_color", sa.String(16), nullable=False, server_default="#c6ff00")),
            ("is_synthetic", sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.true())),
            ("correct_trust", sa.Column("correct_trust", sa.String(12), nullable=False, server_default="no")),
            ("duration_seconds", sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default="0")),
            ("available_languages_json", sa.Column("available_languages_json", sa.Text(), nullable=False, server_default='["en"]')),
            ("translations_json", sa.Column("translations_json", sa.Text(), nullable=False, server_default="{}")),
            ("media_manifest_json", sa.Column("media_manifest_json", sa.Text(), nullable=False, server_default="{}")),
        ]
        for col_name, col_def in additions:
            if not _has_column(inspector, "deepfake_cases", col_name):
                op.add_column("deepfake_cases", col_def)

    if "deepfake_attempts" in tables:
        additions = [
            ("language_code", sa.Column("language_code", sa.String(10), nullable=False, server_default="en")),
            ("score", sa.Column("score", sa.Integer(), nullable=False, server_default="0")),
            ("answers_json", sa.Column("answers_json", sa.Text(), nullable=False, server_default="{}")),
        ]
        for col_name, col_def in additions:
            if not _has_column(inspector, "deepfake_attempts", col_name):
                op.add_column("deepfake_attempts", col_def)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "deepfake_attempts" in tables:
        for col in ("answers_json", "score", "language_code"):
            if _has_column(inspector, "deepfake_attempts", col):
                op.drop_column("deepfake_attempts", col)

    if "deepfake_cases" in tables:
        for col in (
            "media_manifest_json",
            "translations_json",
            "available_languages_json",
            "duration_seconds",
            "correct_trust",
            "is_synthetic",
            "theme_color",
            "organization",
            "speaker_role",
            "speaker_name",
        ):
            if _has_column(inspector, "deepfake_cases", col):
                op.drop_column("deepfake_cases", col)
