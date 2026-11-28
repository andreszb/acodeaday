"""drop is_mastered and show_again from user_progress

Problems no longer leave rotation. "Mastered" is derived from interval_days.

Revision ID: c3e1a9f04d27
Revises: 6a770aa2ed1b
Create Date: 2026-11-28 12:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c3e1a9f04d27'
down_revision: str | Sequence[str] | None = '6a770aa2ed1b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('user_progress', 'show_again')
    op.drop_column('user_progress', 'is_mastered')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        'user_progress',
        sa.Column('is_mastered', sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        'user_progress',
        sa.Column('show_again', sa.Boolean(), server_default=sa.false(), nullable=False),
    )
