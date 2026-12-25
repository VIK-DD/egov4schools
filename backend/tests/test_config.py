import pytest
from pydantic import ValidationError

from app.config import Setari

VARIABILE = ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")


@pytest.fixture(autouse=True)
def mediu_curat(monkeypatch):
    for nume in VARIABILE:
        monkeypatch.delenv(nume, raising=False)


def test_database_url_is_built_from_postgres_variables(monkeypatch):
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_DB", "egov")
    monkeypatch.setenv("POSTGRES_USER", "operator")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss:w/rd")

    url = Setari(_env_file=None).database_url

    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database, url.username) == ("db", 5432, "egov", "operator")
    assert url.password == "p@ss:w/rd"


def test_defaults_target_the_local_compose_database(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "x")
    url = Setari(_env_file=None).database_url
    assert (url.host, url.port, url.database, url.username) == ("localhost", 5433, "egov4schools", "egov")


def test_password_never_appears_in_repr(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret-de-test")
    setari = Setari(_env_file=None)
    assert "secret-de-test" not in repr(setari)
    assert "secret-de-test" not in repr(setari.database_url)


def test_password_is_required():
    with pytest.raises(ValidationError):
        Setari(_env_file=None)


@pytest.mark.parametrize("scris", ["https://licee.md/", "https://licee.md", " https://licee.md/ "])
def test_the_allowed_origin_matches_the_origin_header_whatever_its_trailing_slash(monkeypatch, scris):
    monkeypatch.setenv("POSTGRES_PASSWORD", "x")
    monkeypatch.setenv("ORIGINE_PERMISA", scris)

    assert Setari(_env_file=None).origine_permisa == "https://licee.md"


@pytest.mark.parametrize("variabila", ["EXTRAGERE_TIMP_S", "EXTRAGERE_MEMORIE_MB"])
@pytest.mark.parametrize("valoare", ["0", "-5"])
def test_extraction_limits_must_be_positive(monkeypatch, variabila, valoare):
    monkeypatch.setenv("POSTGRES_PASSWORD", "x")
    monkeypatch.setenv(variabila, valoare)

    with pytest.raises(ValidationError):
        Setari(_env_file=None)
