from collections.abc import Iterator

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.db import creeaza_motor
from tests.db.baze import baza_temporara, migreaza, url_test


@pytest.fixture(scope="session")
def motor() -> Iterator[Engine]:
    with baza_temporara(url_test("test")) as url:
        migreaza(url)
        motor = creeaza_motor(url)
        yield motor
        motor.dispose()


@pytest.fixture
def sesiune(motor: Engine) -> Iterator[Session]:
    """A session whose work is rolled back after the test, even if the test commits."""
    with motor.connect() as conexiune:
        tranzactie = conexiune.begin()
        try:
            with Session(bind=conexiune, join_transaction_mode="create_savepoint") as s:
                yield s
        finally:
            tranzactie.rollback()
