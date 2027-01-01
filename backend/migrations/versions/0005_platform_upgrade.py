"""Add dataset management, ML model registry, threat detections and assessments.

Revision ID: 0005_platform_upgrade
Revises: 0004_audio_only_deepfake
Create Date: 2026-12-30
"""

from __future__ import annotations

from alembic import op

from app.database import Base
import app.models  # noqa: F401

revision = "0005_platform_upgrade"
down_revision = "0004_audio_only_deepfake"
branch_labels = None
depends_on = None

NEW_TABLES = (
    "assessment_attempts",
    "assessment_questions",
    "assessments",
    "threat_detections",
    "ml_model_versions",
    "model_training_runs",
    "datasets",
)


def upgrade() -> None:
    # create_all only creates missing tables, so existing tables and rows stay untouched.
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    bind = op.get_bind()
    for table in NEW_TABLES:
        bind.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
