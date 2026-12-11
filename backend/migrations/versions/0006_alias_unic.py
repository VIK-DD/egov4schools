"""un singur alias pe institutie si text brut

Revision ID: 0006
Revises: 0005
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_unique_constraint(
        op.f("uq_aliasuri_institutie_id_text_brut"), "aliasuri", ["institutie_id", "text_brut"]
    )


def downgrade() -> None:
    op.drop_constraint(op.f("uq_aliasuri_institutie_id_text_brut"), "aliasuri", type_="unique")
