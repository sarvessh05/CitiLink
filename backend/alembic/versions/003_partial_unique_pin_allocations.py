"""Update pin_allocations to use partial unique index for active corridor PINs

Revision ID: 003_partial_unique_pin_allocations
Revises: 002_add_user_password_hash
Create Date: 2026-10-31 11:55:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "003_partial_unique_pin_allocations"
down_revision: Union[str, None] = "002_add_user_password_hash"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop previous composite unique constraint if present
    try:
        op.drop_constraint("uq_active_route_pin", "pin_allocations", type_="unique")
    except Exception:
        pass

    # Create partial unique index so only active unboarded PINs must be unique per corridor
    op.create_index(
        "uq_active_route_pin",
        "pin_allocations",
        ["route_id", "pin"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
        sqlite_where=sa.text("is_active = 1"),
    )


def downgrade() -> None:
    op.drop_index("uq_active_route_pin", table_name="pin_allocations")
    op.create_unique_constraint(
        "uq_active_route_pin",
        "pin_allocations",
        ["route_id", "pin", "status"],
    )

