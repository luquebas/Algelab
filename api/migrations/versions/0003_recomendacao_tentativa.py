"""Liga cada recomendação à tentativa que a gerou e guarda a dificuldade sugerida.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("recommendations", sa.Column("attempt_id", sa.BigInteger(), nullable=True))
    op.add_column("recommendations", sa.Column("dificuldade", sa.SmallInteger(), nullable=True))
    op.create_foreign_key(
        "fk_recommendations_attempt_id_attempts",
        "recommendations",
        "attempts",
        ["attempt_id"],
        ["id"],
    )
    op.create_check_constraint(
        "ck_recommendations_dificuldade_range",
        "recommendations",
        "dificuldade BETWEEN 1 AND 3",
    )
    op.drop_index("ix_recommendations_user_id", table_name="recommendations")
    op.create_index("ix_recommendations_user_created", "recommendations", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_recommendations_user_created", table_name="recommendations")
    op.create_index("ix_recommendations_user_id", "recommendations", ["user_id"])
    op.drop_constraint("ck_recommendations_dificuldade_range", "recommendations", type_="check")
    op.drop_constraint(
        "fk_recommendations_attempt_id_attempts", "recommendations", type_="foreignkey"
    )
    op.drop_column("recommendations", "dificuldade")
    op.drop_column("recommendations", "attempt_id")
