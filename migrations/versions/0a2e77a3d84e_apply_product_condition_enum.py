"""apply product condition enum

Revision ID: 0a2e77a3d84e
Revises: 7db098001167
Create Date: 2026-12-04 11:02:14.930171
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0a2e77a3d84e"
down_revision: Union[str, Sequence[str], None] = "7db098001167"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


condition_enum = postgresql.ENUM(
    "Slecht",
    "Goed",
    "Uitstekend",
    "Als-Nieuw",
    name="product_condition",
    schema="public",
)


def _require_empty_products() -> None:
    has_products = op.get_bind().execute(
        sa.text("SELECT EXISTS (SELECT 1 FROM public.products)")
    ).scalar_one()

    if has_products:
        raise RuntimeError(
            "products is not empty; an explicit condition mapping is required"
        )


def upgrade() -> None:
    _require_empty_products()
    condition_enum.create(op.get_bind())

    op.drop_constraint(
        "ck_products_condition_1_5",
        "products",
        type_="check",
        schema="public",
    )
    op.alter_column(
        "products",
        "condition",
        schema="public",
        existing_type=sa.SmallInteger(),
        type_=condition_enum,
        existing_nullable=False,
        postgresql_using="NULL::public.product_condition",
    )


def downgrade() -> None:
    _require_empty_products()

    op.alter_column(
        "products",
        "condition",
        schema="public",
        existing_type=condition_enum,
        type_=sa.SmallInteger(),
        existing_nullable=False,
        postgresql_using="NULL::smallint",
    )
    op.create_check_constraint(
        "ck_products_condition_1_5",
        "products",
        "condition BETWEEN 1 AND 5",
        schema="public",
    )
    condition_enum.drop(op.get_bind())