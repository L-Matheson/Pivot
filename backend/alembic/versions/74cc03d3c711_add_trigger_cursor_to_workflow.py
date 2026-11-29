"""add_trigger_cursor_to_workflow

Revision ID: 74cc03d3c711
Revises: b2c3d4e5f6a7
Create Date: 2026-11-29 01:24:27.300473

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '74cc03d3c711'
down_revision: str | Sequence[str] | None = 'b2c3d4e5f6a7'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'workflow',
        sa.Column(
            'trigger_cursor',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default='{}',
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('workflow', 'trigger_cursor')
