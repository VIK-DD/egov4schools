"""registrul de institutii

Revision ID: 0003
Revises: 0002
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VERIFICARI = [
    ("ck_institutii_id_slug", "id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'"),
    ("ck_institutii_cheie_nevida", "cheie <> ''"),
    ("ck_institutii_profiluri_cunoscute", "profiluri <@ ARRAY['real', 'umanist', 'arte', 'sport']::text[]"),
    ("ck_institutii_limbi_cunoscute", "limbi <@ ARRAY['romana', 'rusa']::text[]"),
]


def upgrade() -> None:
    op.create_unique_constraint(
        op.f("uq_institutii_localitate_cheie_cheie"), "institutii", ["localitate_cheie", "cheie"]
    )
    for nume, conditie in VERIFICARI:
        op.create_check_constraint(op.f(nume), "institutii", conditie)


def downgrade() -> None:
    for nume, _ in reversed(VERIFICARI):
        op.drop_constraint(op.f(nume), "institutii", type_="check")
    op.drop_constraint(op.f("uq_institutii_localitate_cheie_cheie"), "institutii", type_="unique")
