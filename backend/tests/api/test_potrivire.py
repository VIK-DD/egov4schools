"""Matching at extraction: every row leaves with a proposal, and only a sure one is decided."""
from sqlalchemy import select

from app.models import Alias, DecizieRand, RandImport
from app.pipeline.match import Decizie as Propunere
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import incarca
from tests.db.fabrici import adauga, institutie

ALFA = dict(id="lt-chisinau-alfa", cheie="ALFA", denumire='Liceul Teoretic "Alfa"', localitate_cheie="CHISINAU")


def randuri(client, sesiune, *denumiri: str) -> list[RandImport]:
    incarca(client, pdf_cu_tabel([rand_raport(i, d) for i, d in enumerate(denumiri, start=1)]))
    return list(sesiune.scalars(select(RandImport).order_by(RandImport.pozitie)))


def test_an_exact_match_in_the_same_locality_is_decided_by_the_machine(operator_autentificat, sesiune):
    adauga(sesiune, institutie(**ALFA))

    [rand] = randuri(operator_autentificat, sesiune, 'Liceul Teoretic "Alfa"')

    assert (rand.propunere, rand.scor) == (Propunere.AUTO, 1.0)
    assert (rand.decizie, rand.institutie_id) == (DecizieRand.EXISTENTA, "lt-chisinau-alfa")
    assert rand.decis_la is not None and rand.decis_de is None
    assert rand.sugestii == [{"institutie_id": "lt-chisinau-alfa", "scor": 1.0, "motiv": "identic"}]


def test_a_close_name_waits_for_a_human_with_suggestions(operator_autentificat, sesiune):
    adauga(sesiune, institutie(**ALFA | dict(cheie="ALFAOMEGA")))

    [rand] = randuri(operator_autentificat, sesiune, 'Liceul Teoretic "Alfa Omegaa"')

    assert rand.propunere is Propunere.REVIZUIRE
    assert rand.decizie is None and rand.institutie_id is None
    assert [s["institutie_id"] for s in rand.sugestii] == ["lt-chisinau-alfa"]
    assert 0.80 <= rand.scor < 0.95 and rand.motiv_potrivire


def test_an_unknown_institution_is_proposed_as_new(operator_autentificat, sesiune):
    [rand] = randuri(operator_autentificat, sesiune, 'Liceul Teoretic "Alfa"')

    assert (rand.propunere, rand.decizie, rand.sugestii, rand.scor) == (Propunere.NOUA, None, [], None)


def test_an_institution_from_another_locality_is_never_proposed(operator_autentificat, sesiune):
    adauga(sesiune, institutie(**ALFA | dict(id="lt-balti-alfa", localitate="Bălți", localitate_cheie="BALTI")))

    [rand] = randuri(operator_autentificat, sesiune, 'Liceul Teoretic "Alfa"')

    assert rand.propunere is Propunere.NOUA


def test_a_confirmed_alias_in_the_same_locality_is_a_sure_match(operator_autentificat, sesiune):
    inst = adauga(sesiune, institutie(**ALFA | dict(cheie="BETA")))
    adauga(sesiune, Alias(institutie_id=inst.id, text_brut="LT ALFA nr. 2"))

    [rand] = randuri(operator_autentificat, sesiune, "LT ALFA nr. 2")

    assert (rand.propunere, rand.institutie_id, rand.decizie) == (Propunere.AUTO, inst.id, DecizieRand.EXISTENTA)
    assert rand.motiv_potrivire == "alias confirmat"


def test_an_alias_from_another_locality_does_not_match(operator_autentificat, sesiune):
    inst = adauga(sesiune, institutie(**ALFA | dict(id="lt-balti-alfa", localitate="Bălți", localitate_cheie="BALTI")))
    adauga(sesiune, Alias(institutie_id=inst.id, text_brut="LT ALFA nr. 2"))

    [rand] = randuri(operator_autentificat, sesiune, "LT ALFA nr. 2")

    assert rand.decizie is None


def test_a_normalisation_warning_keeps_even_an_exact_key_for_a_human(operator_autentificat, sesiune):
    adauga(sesiune, institutie(**ALFA))

    # No quotes: the proper name is guessed from the whole string.
    [rand] = randuri(operator_autentificat, sesiune, "Liceul Teoretic Alfa")

    assert rand.propunere is Propunere.REVIZUIRE and rand.decizie is None
    assert "fără ghilimele" in rand.motiv_potrivire
