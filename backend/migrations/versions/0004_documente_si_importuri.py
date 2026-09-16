"""documente si importuri

Revision ID: 0004
Revises: 0003
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VERIFICARI = [
    ("ck_documente_sha256_lungime", "documente", "length(sha256) = 32"),
    ("ck_documente_dimensiune_pozitiva", "documente", "dimensiune > 0"),
    ("ck_documente_url_http", "documente", "url_sursa ~ '^https?://'"),
    ("ck_importuri_sesiune_an_plauzibil", "importuri", "sesiune_an BETWEEN 2000 AND 2100"),
    ("ck_importuri_eroare_cu_mesaj", "importuri", "stare <> 'eroare' OR mesaj_eroare IS NOT NULL"),
]


def upgrade() -> None:
    op.create_unique_constraint(op.f("uq_documente_sha256"), "documente", ["sha256"])
    for nume, tabel, conditie in VERIFICARI:
        op.create_check_constraint(op.f(nume), tabel, conditie)
    op.create_index(
        "ux_importuri_publicat_pe_sesiune",
        "importuri",
        ["sesiune_an"],
        unique=True,
        postgresql_where=sa.text("stare = 'publicat'"),
    )


def downgrade() -> None:
    op.drop_index("ux_importuri_publicat_pe_sesiune", table_name="importuri")
    for nume, tabel, _ in reversed(VERIFICARI):
        op.drop_constraint(op.f(nume), tabel, type_="check")
    op.drop_constraint(op.f("uq_documente_sha256"), "documente", type_="unique")
