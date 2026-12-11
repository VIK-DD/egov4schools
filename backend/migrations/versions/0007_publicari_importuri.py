"""publicarea stie ce import a publicat si pe care l-a inlocuit

Revision ID: 0007
Revises: 0006
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("publicari", sa.Column("import_id", sa.Uuid(), nullable=False))
    op.add_column("publicari", sa.Column("import_inlocuit_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_publicari_import_id_importuri"), "publicari", "importuri", ["import_id"], ["id"]
    )
    op.create_foreign_key(
        op.f("fk_publicari_import_inlocuit_id_importuri"), "publicari", "importuri", ["import_inlocuit_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_publicari_import_inlocuit_id_importuri"), "publicari", type_="foreignkey")
    op.drop_constraint(op.f("fk_publicari_import_id_importuri"), "publicari", type_="foreignkey")
    op.drop_column("publicari", "import_inlocuit_id")
    op.drop_column("publicari", "import_id")
