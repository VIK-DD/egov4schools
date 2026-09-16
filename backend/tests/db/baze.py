"""Throwaway PostgreSQL databases for tests, migrated with the real Alembic scripts."""
from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import OperationalError

from app.config import setari

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


def url_test(sufix: str) -> URL:
    url = setari().database_url
    return url.set(database=f"{url.database}_{sufix}")


@contextmanager
def baza_temporara(url: URL) -> Iterator[URL]:
    """Create an empty database, yield its URL, drop it afterwards."""
    nume = url.database or ""
    if not re.fullmatch(r"[a-z0-9_]+", nume):
        raise ValueError(f"nume de bază neașteptat: {nume!r}")

    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conexiune:
            _sterge(conexiune, nume)
            conexiune.execute(text(f'CREATE DATABASE "{nume}"'))
    except OperationalError as eroare:
        admin.dispose()
        pytest.fail(
            f"PostgreSQL nu răspunde la {url.host}:{url.port}. Pornește baza: npm run db:up\n{eroare.orig}",
            pytrace=False,
        )

    try:
        yield url
    finally:
        with admin.connect() as conexiune:
            _sterge(conexiune, nume)
        admin.dispose()


def migreaza(url: URL, tinta: str = "head") -> None:
    command.upgrade(_config(url), tinta)


def coboara(url: URL, tinta: str = "base") -> None:
    command.downgrade(_config(url), tinta)


def _config(url: URL) -> Config:
    config = Config(str(_ALEMBIC_INI))
    config.attributes["url"] = url
    return config


def _sterge(conexiune: Connection, nume: str) -> None:
    conexiune.execute(text(f'DROP DATABASE IF EXISTS "{nume}" WITH (FORCE)'))
