import pytest

from app.pipeline.match import (
    MAX_SUGESTII,
    PRAG_AUTO,
    Decizie,
    InstitutieRegistru,
    Registru,
    clasifica,
    potriveste,
    scor,
)

SPIRU_HARET = InstitutieRegistru("lt-chisinau-spiru-haret", "SPIRUHARET", "Chișinău")
EMINESCU = InstitutieRegistru("lt-balti-mihai-eminescu", "MIHAIEMINESCU", "Bălți")


@pytest.fixture
def registru() -> Registru:
    return Registru([SPIRU_HARET, EMINESCU])


def test_identical_keys_score_one():
    assert scor("SPIRUHARET", "SPIRUHARET") == (1.0, "identic")


def test_expanded_initial_scores_below_auto():
    assert scor("MEMINESCU", "MIHAIEMINESCU") == (0.90, "inițială expandată")


def test_an_expansion_with_different_numbers_is_reported_as_different_numbers():
    valoare, motiv = scor("S12", "S112")

    assert valoare < PRAG_AUTO
    assert motiv.startswith("numere diferite")


def test_different_numbers_never_reach_auto():
    valoare, motiv = scor("ALEXANDRUIOANCUZANUMARUL1", "ALEXANDRUIOANCUZANUMARUL2")
    assert valoare < PRAG_AUTO
    assert motiv.startswith("numere diferite")


def test_candidates_come_only_from_the_same_locality(registru):
    assert potriveste("SPIRUHARET", "Bălți", registru) == []


@pytest.mark.parametrize("localitate", ["CHIŞINĂU", "CHIȘINĂU", "chisinau"])
def test_locality_spelling_does_not_hide_candidates(registru, localitate):
    [candidat] = potriveste("SPIRUHARET", localitate, registru)
    assert candidat.id == SPIRU_HARET.id


def test_exact_match_is_automatic(registru):
    p = clasifica('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "SPIRU HARET"', "CHIŞINĂU", registru)
    assert p.decizie is Decizie.AUTO
    assert p.institutie_id == SPIRU_HARET.id


def test_abbreviated_name_goes_to_review_with_suggestion(registru):
    p = clasifica('LICEUL TEORETIC "M.EMINESCU"', "BĂLŢI", registru)
    assert p.decizie is Decizie.REVIZUIRE
    assert p.institutie_id is None
    assert p.candidati[0].id == EMINESCU.id


def test_normalisation_warning_blocks_automatic_match(registru):
    p = clasifica('CHIŞINĂULICEUL TEORETIC "SPIRU HARET"', "CHIŞINĂU", registru)
    assert p.candidati[0].scor == 1.0
    assert p.decizie is Decizie.REVIZUIRE


def test_unknown_institution_is_proposed_as_new(registru):
    p = clasifica("Liceul Teoretic „Ion Creangă”", "Chișinău", registru)
    assert (p.decizie, p.candidati) == (Decizie.NOUA, ())


def test_two_exact_candidates_are_ambiguous():
    dublura = InstitutieRegistru("lt-chisinau-spiru-haret-2", "SPIRUHARET", "Chișinău")
    p = clasifica("Liceul Teoretic „Spiru Haret”", "Chișinău", Registru([SPIRU_HARET, dublura]))
    assert p.decizie is Decizie.REVIZUIRE


def test_nameless_row_never_matches_a_nameless_entry():
    fara_nume = InstitutieRegistru("x", "", "Cricova")
    p = clasifica("Instituția Publică Liceul Teoretic", "Cricova", Registru([fara_nume]))
    assert (p.decizie, p.candidati) == (Decizie.NOUA, ())


def test_suggestions_are_capped_and_best_first():
    similare = [InstitutieRegistru(f"id-{i}", "SPIRUHARET" + "X" * i, "Chișinău") for i in range(1, 6)]
    p = clasifica("Liceul Teoretic „Spiru Haret”", "Chișinău", Registru(similare))
    assert len(p.candidati) == MAX_SUGESTII
    assert [c.id for c in p.candidati] == ["id-1", "id-2", "id-3"]
