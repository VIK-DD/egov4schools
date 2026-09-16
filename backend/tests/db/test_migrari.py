from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app.models import Base
from tests.db.baze import baza_temporara, coboara, migreaza, url_test

TABELE = {
    "utilizatori", "sesiuni_autentificare", "institutii", "aliasuri", "documente",
    "importuri", "randuri_import", "corectii", "publicari", "jurnal_audit",
}


def tabele(motor) -> set[str]:
    return set(inspect(motor).get_table_names()) - {"alembic_version"}


def test_migrations_create_every_table(motor):
    assert tabele(motor) == TABELE


def test_models_and_migrations_agree(motor):
    with motor.connect() as conexiune:
        context = MigrationContext.configure(conexiune, opts={"compare_type": True})
        assert compare_metadata(context, Base.metadata) == []


def test_migrations_downgrade_and_upgrade_cleanly():
    with baza_temporara(url_test("migrari")) as url:
        motor = create_engine(url)
        try:
            migreaza(url)
            coboara(url)
            assert tabele(motor) == set()
            migreaza(url)
            assert tabele(motor) == TABELE
        finally:
            motor.dispose()
