"""Import rows, human decisions, corrections and publications."""
from decimal import Decimal

import pytest

from app.models import Corectie, DecizieRand, Publicare
from tests.db.fabrici import ACUM, adauga, incalca, rand


def test_row_position_is_unique_within_an_import(sesiune, imp, rand_salvat):
    with incalca(sesiune, "uq_randuri_import_import_id_pozitie"):
        adauga(sesiune, rand(imp, pozitie=rand_salvat.pozitie))


def test_matched_row_names_its_institution(sesiune, imp):
    with incalca(sesiune, "ck_randuri_import_decizie_cu_institutie"):
        adauga(sesiune, rand(imp, decizie=DecizieRand.EXISTENTA, decis_la=ACUM))


def test_excluded_row_gives_a_reason(sesiune, imp):
    with incalca(sesiune, "ck_randuri_import_excludere_motivata"):
        adauga(sesiune, rand(imp, decizie=DecizieRand.EXCLUS, decis_la=ACUM))


def test_decision_is_dated(sesiune, imp):
    with incalca(sesiune, "ck_randuri_import_decizie_datata"):
        adauga(sesiune, rand(imp, decizie=DecizieRand.EXCLUS, motiv_decizie="rând de total"))


@pytest.mark.parametrize(
    ("campuri", "constrangere"),
    [
        ({"motiv": "   "}, "ck_corectii_motiv_nevid"),
        ({"camp": "denumire_bruta"}, "ck_corectii_camp_numeric"),
    ],
)
def test_corrections_are_explained_and_numeric(sesiune, operator, rand_salvat, campuri, constrangere):
    implicit = dict(
        rand_id=rand_salvat.id,
        camp="candidati",
        valoare_noua=Decimal("62"),
        motiv="virgulă citită greșit",
        autor=operator.id,
    )
    with incalca(sesiune, constrangere):
        adauga(sesiune, Corectie(**(implicit | campuri)))


def test_publication_hash_is_sha256(sesiune, operator, imp):
    with incalca(sesiune, "ck_publicari_sha256_lungime"):
        adauga(sesiune, Publicare(import_id=imp.id, creat_de=operator.id, sha256_snapshot=b"x"))
