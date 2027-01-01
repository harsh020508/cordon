"""Remove legacy video deepfake cases so the lab contains audio-only scenarios.

Revision ID: 0004_audio_only_deepfake
Revises: 0003_multilingual_deepfake
Create Date: 2026-12-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_audio_only_deepfake"
down_revision = "0003_multilingual_deepfake"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    if "deepfake_cases" in tables:
        if "deepfake_attempts" in tables:
            bind.execute(
                sa.text(
                    "DELETE FROM deepfake_attempts "
                    "WHERE case_id IN (SELECT id FROM deepfake_cases WHERE media_type = 'video')"
                )
            )
        bind.execute(sa.text("DELETE FROM deepfake_cases WHERE media_type = 'video'"))


def downgrade() -> None:
    # Removed video scenarios are intentionally not restored on downgrade.
    pass
