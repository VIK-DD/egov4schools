"""Accounts, login sessions and enumerated columns."""
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.models import SesiuneAutentificare
from tests.db.fabrici import ACUM, adauga, incalca, institutie, utilizator


def test_email_must_be_lowercase(sesiune):
    with incalca(sesiune, "ck_utilizatori_email_valid"):
        adauga(sesiune, utilizator("Operator@Example.md"))


def test_email_is_unique(sesiune, operator):
    with incalca(sesiune, "uq_utilizatori_email"):
        adauga(sesiune, utilizator(operator.email))


def test_login_session_stores_only_a_sha256_hash(sesiune, operator):
    with incalca(sesiune, "ck_sesiuni_autentificare_token_sha256"):
        adauga(
            sesiune,
            SesiuneAutentificare(token_hash=b"token-in-clar", utilizator_id=operator.id,
                                 expira_la=ACUM + timedelta(hours=8)),
        )


def test_login_session_expires_after_creation(sesiune, operator):
    with incalca(sesiune, "ck_sesiuni_autentificare_expira_dupa_creare"):
        adauga(
            sesiune,
            SesiuneAutentificare(token_hash=bytes(32), utilizator_id=operator.id,
                                 expira_la=ACUM - timedelta(days=1)),
        )


@pytest.mark.parametrize(
    ("tabel", "coloana", "constrangere"),
    [
        ("utilizatori", "rol", "ck_utilizatori_rol"),
        ("importuri", "stare", "ck_importuri_stare_import"),
        ("randuri_import", "propunere", "ck_randuri_import_propunere"),
        ("randuri_import", "decizie", "ck_randuri_import_decizie_rand"),
    ],
)
def test_enumerated_columns_reject_unknown_values(sesiune, rand_salvat, tabel, coloana, constrangere):
    if tabel == "randuri_import" and coloana == "decizie":
        # A matched, dated decision needs institutie_id and decis_la set; give it both
        # so only the enum check is probed.
        inst = adauga(sesiune, institutie())
        sesiune.execute(
            text("UPDATE randuri_import SET institutie_id = :id, decizie = 'existenta', decis_la = :acum"),
            {"id": inst.id, "acum": ACUM},
        )
    with incalca(sesiune, constrangere):
        sesiune.execute(text(f"UPDATE {tabel} SET {coloana} = 'necunoscut'"))
