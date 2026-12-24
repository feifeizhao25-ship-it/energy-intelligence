"""Add tech direction to policy alert subscriptions.

Revision ID: 0012_policy_alert_tech
Revises: 0011_signup_source_events
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0012_policy_alert_tech"
down_revision: Union[str, None] = "0011_signup_source_events"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "policy_alert_subscriptions",
        sa.Column("tech", sa.String(length=32), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_column("policy_alert_subscriptions", "tech")
