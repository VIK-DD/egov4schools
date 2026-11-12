"""API tests go through FastAPI's TestClient, against the same throwaway database."""
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api import creeaza_aplicatie
from app.api.dependinte import sesiune_db
from app.config import Setari
from app.conturi import creeaza_cont
from app.models import Rol, Utilizator
from tests.db.conftest import motor, sesiune

__all__ = ["motor", "sesiune"]

ORIGINE = "https://admin.example.md"
PAROLA = "parolă-lungă-de-test"


@pytest.fixture
def aplicatie(sesiune: Session, tmp_path) -> FastAPI:
    setari = Setari(
        _env_file=None,
        postgres_password="x",
        origine_permisa=ORIGINE,
        director_documente=tmp_path / "documente",
    )
    app = creeaza_aplicatie(setari)
    # Every request shares the test's session, so its work is rolled back with the test.
    app.dependency_overrides[sesiune_db] = lambda: sesiune
    return app


@pytest.fixture
def client(aplicatie: FastAPI) -> Iterator[TestClient]:
    # https: a client on plain http would never send the Secure cookie back.
    with TestClient(aplicatie, base_url="https://testserver", headers={"Origin": ORIGINE}) as c:
        yield c


@pytest.fixture
def cont(sesiune: Session) -> Utilizator:
    return creeaza_cont(sesiune, "operator@example.md", "Operator", PAROLA, Rol.OPERATOR)


@pytest.fixture
def administrator(sesiune: Session) -> Utilizator:
    return creeaza_cont(sesiune, "admin@example.md", "Administrator", PAROLA, Rol.ADMINISTRATOR)


def autentifica(client: TestClient, cont: Utilizator) -> TestClient:
    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": PAROLA})
    assert raspuns.status_code == 204, raspuns.text
    return client


@pytest.fixture
def operator_autentificat(client: TestClient, cont: Utilizator) -> TestClient:
    return autentifica(client, cont)
