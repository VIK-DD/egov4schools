"""The registry over HTTP: finding institutions, their aliases, and what an operator may edit."""
import pytest
from sqlalchemy import select

from app.models import Alias, InregistrareAudit
from tests.api.test_extragere import PROBLEMA
from tests.db.fabrici import adauga, institutie

ALFA = dict(id="lt-chisinau-alfa", cheie="ALFA", denumire="Liceul Teoretic „Alfa”", localitate_cheie="CHISINAU")


@pytest.fixture
def registru(sesiune):
    alfa = adauga(sesiune, institutie(**ALFA))
    adauga(sesiune, institutie(id="lt-chisinau-spiru-haret"))
    adauga(sesiune, institutie(**ALFA | dict(id="lt-balti-alfa", localitate="Bălți", localitate_cheie="BALTI")))
    adauga(sesiune, Alias(institutie_id=alfa.id, text_brut='LT "ALFA"'))
    return alfa


def ids(raspuns) -> list[str]:
    assert raspuns.status_code == 200, raspuns.text
    return [i["id"] for i in raspuns.json()]


def test_institutions_are_listed_by_locality_whatever_its_spelling(operator_autentificat, registru):
    assert ids(operator_autentificat.get("/api/institutii", params={"localitate": "CHIŞINĂU"})) == [
        "lt-chisinau-alfa", "lt-chisinau-spiru-haret"
    ]


@pytest.mark.parametrize("cautare", ["alfa", "Alfa", "„Alfa”"])
def test_institutions_are_found_by_name(operator_autentificat, registru, cautare):
    assert ids(operator_autentificat.get("/api/institutii", params={"cautare": cautare})) == [
        "lt-balti-alfa", "lt-chisinau-alfa"
    ]


def test_blank_search_fields_do_not_filter(operator_autentificat, registru):
    toate = ids(operator_autentificat.get("/api/institutii"))

    assert ids(operator_autentificat.get("/api/institutii", params={"localitate": "  ", "cautare": " "})) == toate


def test_a_search_for_a_wildcard_is_taken_literally(operator_autentificat, registru):
    assert ids(operator_autentificat.get("/api/institutii", params={"cautare": "%"})) == []


def test_an_institution_comes_with_its_aliases(operator_autentificat, registru):
    raspuns = operator_autentificat.get("/api/institutii/lt-chisinau-alfa")

    assert raspuns.status_code == 200
    assert [a["text_brut"] for a in raspuns.json()["aliasuri"]] == ['LT "ALFA"']
    assert operator_autentificat.get("/api/institutii/nimic").status_code == 404


def test_an_operator_completes_what_the_reports_do_not_say(operator_autentificat, registru, sesiune):
    raspuns = operator_autentificat.patch(
        "/api/institutii/lt-chisinau-alfa", json={"profiluri": ["real", "umanist"], "limbi": ["romana"]}
    )

    assert raspuns.status_code == 200, raspuns.text
    assert (raspuns.json()["profiluri"], raspuns.json()["limbi"]) == (["real", "umanist"], ["romana"])
    intrare = sesiune.scalar(select(InregistrareAudit).where(InregistrareAudit.actiune == "institutie_editata"))
    assert intrare.detalii == {"profiluri": [[], ["real", "umanist"]], "limbi": [[], ["romana"]]}


@pytest.mark.parametrize(
    "corp",
    [{"profiluri": ["tehnic"]}, {"limbi": ["engleza"]}, {"denumire": "  "}, {"cheie": "ALTA"},
     {"denumire": "L" * 201}, {"raion": "R" * 201},
     {"tip": "scoala_primara"}],
)
def test_what_cannot_be_edited_is_refused(operator_autentificat, registru, corp):
    raspuns = operator_autentificat.patch("/api/institutii/lt-chisinau-alfa", json=corp)

    assert (raspuns.status_code, raspuns.headers["content-type"]) == (422, PROBLEMA)


@pytest.mark.parametrize(("tip", "salvat"), [("liceu_teoretic", "liceu_teoretic"), ("  ", None), (None, None)])
def test_the_type_is_one_the_matcher_knows_and_a_blank_one_clears_it(operator_autentificat, registru, tip, salvat):
    raspuns = operator_autentificat.patch("/api/institutii/lt-chisinau-alfa", json={"tip": tip})

    assert raspuns.status_code == 200, raspuns.text
    assert raspuns.json()["tip"] == salvat


def test_the_registry_needs_a_signed_in_operator(client, registru):
    assert client.get("/api/institutii").status_code == 401
