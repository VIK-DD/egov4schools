"""The institution registry: stable ids and one key per locality."""
import pytest

from tests.db.fabrici import adauga, incalca, institutie


def test_institution_id_is_a_slug(sesiune):
    with incalca(sesiune, "ck_institutii_id_slug"):
        adauga(sesiune, institutie(id="LT Chișinău"))


def test_institution_key_is_not_empty(sesiune):
    with incalca(sesiune, "ck_institutii_cheie_nevida"):
        adauga(sesiune, institutie(cheie=""))


def test_one_key_per_locality(sesiune):
    adauga(sesiune, institutie())
    with incalca(sesiune, "uq_institutii_localitate_cheie_cheie"):
        adauga(sesiune, institutie(id="lt-chisinau-spiru-haret-2"))


def test_same_key_is_allowed_in_another_locality(sesiune):
    adauga(sesiune, institutie())
    adauga(sesiune, institutie(id="lt-balti-spiru-haret", localitate="Bălți", localitate_cheie="BALTI"))


@pytest.mark.parametrize(
    ("camp", "valoare", "constrangere"),
    [
        ("profiluri", ["real", "tehnic"], "ck_institutii_profiluri_cunoscute"),
        ("limbi", ["engleza"], "ck_institutii_limbi_cunoscute"),
    ],
)
def test_profiles_and_languages_come_from_a_known_list(sesiune, camp, valoare, constrangere):
    with incalca(sesiune, constrangere):
        adauga(sesiune, institutie(**{camp: valoare}))


def test_one_alias_per_institution_and_raw_text(sesiune):
    from app.models import Alias

    inst = adauga(sesiune, institutie())
    adauga(sesiune, Alias(institutie_id=inst.id, text_brut='LICEUL TEORETIC "SPIRU HARET"'))
    with incalca(sesiune, "uq_aliasuri_institutie_id_text_brut"):
        adauga(sesiune, Alias(institutie_id=inst.id, text_brut='LICEUL TEORETIC "SPIRU HARET"'))
