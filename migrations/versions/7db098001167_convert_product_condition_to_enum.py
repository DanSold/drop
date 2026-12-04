"""convert product condition to enum

Revision ID: 7db098001167
Revises: 5a706f19dcd7
Create Date: 2026-12-03 19:35:14.610615

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7db098001167'
down_revision: Union[str, Sequence[str], None] = '5a706f19dcd7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
