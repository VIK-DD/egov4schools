"""invarianti pe randuri, corectii si publicari

Revision ID: 0005
Revises: 0004
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VERIFICARI_RANDURI = [
    ("ck_randuri_import_decizie_cu_institutie", "decizie IS NULL OR decizie = 'exclus' OR institutie_id IS NOT NULL"),
    ("ck_randuri_import_excludere_motivata", "decizie IS DISTINCT FROM 'exclus' OR motiv_decizie IS NOT NULL"),
    ("ck_randuri_import_decizie_datata", "(decizie IS NULL) = (decis_la IS NULL)"),
]
VERIFICARI_CORECTII = [
    (
        "ck_corectii_camp_numeric",
        "camp IN ('candidati', 'promovati', 'respinsi', 'rata_promovare', "
        "'media_examen', 'media_liceu', 'diferenta')",
    ),
    ("ck_corectii_motiv_nevid", "btrim(motiv) <> ''"),
]


def upgrade() -> None:
    op.create_unique_constraint(
        op.f("uq_randuri_import_import_id_pozitie"), "randuri_import", ["import_id", "pozitie"]
    )
    for nume, conditie in VERIFICARI_RANDURI:
        op.create_check_constraint(op.f(nume), "randuri_import", conditie)
    for nume, conditie in VERIFICARI_CORECTII:
        op.create_check_constraint(op.f(nume), "corectii", conditie)
    op.create_check_constraint(op.f("ck_publicari_sha256_lungime"), "publicari", "length(sha256_snapshot) = 32")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_publicari_sha256_lungime"), "publicari", type_="check")
    for nume, _ in reversed(VERIFICARI_CORECTII):
        op.drop_constraint(op.f(nume), "corectii", type_="check")
    for nume, _ in reversed(VERIFICARI_RANDURI):
        op.drop_constraint(op.f(nume), "randuri_import", type_="check")
    op.drop_constraint(op.f("uq_randuri_import_import_id_pozitie"), "randuri_import", type_="unique")
