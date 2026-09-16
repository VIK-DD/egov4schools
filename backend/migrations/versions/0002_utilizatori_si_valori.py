"""utilizatori, sesiuni si valori enumerate

Revision ID: 0002
Revises: 0001
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (name, table, condition). Enum values are frozen here on purpose: migrations are snapshots.
VERIFICARI = [
    ("ck_utilizatori_email_valid", "utilizatori", "email = lower(email) AND position('@' in email) > 1"),
    ("ck_utilizatori_rol", "utilizatori", "rol IN ('operator', 'administrator')"),
    ("ck_sesiuni_autentificare_token_sha256", "sesiuni_autentificare", "length(token_hash) = 32"),
    ("ck_sesiuni_autentificare_expira_dupa_creare", "sesiuni_autentificare", "expira_la > creat_la"),
    (
        "ck_importuri_stare_import",
        "importuri",
        "stare IN ('incarcat', 'extragere', 'eroare', 'revizuire', 'pregatit', "
        "'publicat', 'inlocuit', 'retras', 'anulat')",
    ),
    ("ck_randuri_import_propunere", "randuri_import", "propunere IN ('auto', 'revizuire', 'noua')"),
    ("ck_randuri_import_decizie_rand", "randuri_import", "decizie IN ('existenta', 'noua', 'exclus')"),
]


def upgrade() -> None:
    op.create_unique_constraint(op.f("uq_utilizatori_email"), "utilizatori", ["email"])
    for nume, tabel, conditie in VERIFICARI:
        op.create_check_constraint(op.f(nume), tabel, conditie)


def downgrade() -> None:
    for nume, tabel, _ in reversed(VERIFICARI):
        op.drop_constraint(op.f(nume), tabel, type_="check")
    op.drop_constraint(op.f("uq_utilizatori_email"), "utilizatori", type_="unique")
