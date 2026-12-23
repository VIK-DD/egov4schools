"""Password hashing: argon2id, and what counts as an acceptable password."""
import pytest

from app.securitate import HASH_FALS, hash_parola, parola_valida, verifica_parola

PAROLA = "parolă-lungă-de-test"


def test_the_same_password_hashes_differently_each_time():
    assert hash_parola(PAROLA) != hash_parola(PAROLA)


def test_hash_says_argon2id():
    assert hash_parola(PAROLA).startswith("$argon2id$")


def test_the_right_password_verifies():
    assert verifica_parola(hash_parola(PAROLA), PAROLA)


def test_a_wrong_password_does_not():
    assert not verifica_parola(hash_parola(PAROLA), "altă-parolă-lungă")


@pytest.mark.parametrize("stricat", ["", "nu-i un hash", "$argon2id$stricat"])
def test_a_broken_hash_is_refused_without_raising(stricat):
    assert not verifica_parola(stricat, PAROLA)


def test_the_decoy_hash_verifies_against_nothing():
    assert not verifica_parola(HASH_FALS, PAROLA)
    assert HASH_FALS.startswith("$argon2id$")


@pytest.mark.parametrize("scurta", ["", "scurt", "unsprezece"])
def test_passwords_under_twelve_characters_are_refused(scurta):
    assert not parola_valida(scurta)


def test_twelve_characters_are_enough():
    assert parola_valida("a" * 12)


def test_a_password_longer_than_sign_in_accepts_is_refused():
    assert parola_valida("a" * 1024)
    assert not parola_valida("a" * 1025)
