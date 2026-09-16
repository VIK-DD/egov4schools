import unicodedata

import pytest

from app.pipeline.normalize import (
    AVERT_FARA_GHILIMELE,
    AVERT_FARA_NUME,
    AVERT_INITIALA,
    AVERT_LOCALITATE_LIPITA,
    normalizeaza,
    normalizeaza_localitate,
)


def test_spiru_haret_spellings_share_one_key():
    variante = [
        ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "SPIRU HARET"', "CHIŞINĂU"),
        ('CHIŞINĂUInstituţia Publică Liceul Teoretic ""Spiru Haret""', "CHIŞINĂU"),
        ("Liceul Teoretic „Spiru Haret”", "Chișinău"),
    ]
    assert {normalizeaza(brut, loc).cheie for brut, loc in variante} == {"SPIRUHARET"}


def test_glued_locality_is_split_and_flagged():
    d = normalizeaza('CHIŞINĂUInstituţia Publică Liceul Teoretic ""Spiru Haret""', "CHIŞINĂU")
    assert d.tip == "liceu_teoretic"
    assert d.rest == ""
    assert d.avertismente == (AVERT_LOCALITATE_LIPITA,)


def test_glued_locality_in_decomposed_unicode_is_split_cleanly():
    brut = unicodedata.normalize("NFD", "CHIȘINĂULiceul Teoretic „Spiru Haret”")
    d = normalizeaza(brut, "Chișinău")
    assert (d.cheie, d.rest) == ("SPIRUHARET", "")


def test_republican_type_wins_over_plain_theoretical():
    d = normalizeaza('INSTITUŢIA PUBLICĂ LICEUL TEORETIC REPUBLICAN "ARISTOTEL"', "CHIŞINĂU")
    assert (d.cheie, d.tip, d.avertismente) == ("ARISTOTEL", "liceu_teoretic_republican", ())


def test_abbreviated_first_name_needs_a_human():
    d = normalizeaza('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "M.EMINESCU"', "BĂLŢI")
    assert d.cheie == "MEMINESCU"
    assert AVERT_INITIALA in d.avertismente


def test_full_first_name_is_clean():
    d = normalizeaza("Instituția Publică Liceul Teoretic „Mihai Eminescu”", "BALTI")
    assert (d.cheie, d.avertismente) == ("MIHAIEMINESCU", ())


def test_english_style_quotes_delimit_the_proper_name():
    d = normalizeaza("Liceul Teoretic “Ion Creangă”", "Chișinău")
    assert (d.cheie, d.avertismente) == ("IONCREANGA", ())


def test_name_without_quotes_is_flagged():
    d = normalizeaza("Liceul Teoretic din Cricova", "Cricova")
    assert d.cheie == "DINCRICOVA"
    assert d.avertismente == (AVERT_FARA_GHILIMELE,)


def test_name_without_proper_name_is_flagged():
    d = normalizeaza("Instituția Publică Liceul Teoretic", "Cricova")
    assert d.cheie == ""
    assert AVERT_FARA_NUME in d.avertismente


@pytest.mark.parametrize("scriere", ["CHIŞINĂU", "Chișinău", "  chisinau ", "CHIȘINĂU"])
def test_locality_spellings_normalise_identically(scriere):
    assert normalizeaza_localitate(scriere) == "CHISINAU"


def test_locality_inner_whitespace_is_collapsed():
    assert normalizeaza_localitate("Anenii  Noi") == "ANENII NOI"
