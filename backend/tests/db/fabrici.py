"""Builders for valid test records and a helper that expects a named constraint to fire."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Document, Import, Institutie, RandImport, Rol, StareImport, Utilizator
from app.pipeline.match import Decizie

ACUM = datetime.now(UTC)


@contextmanager
def incalca(sesiune: Session, constrangere: str) -> Iterator[None]:
    with pytest.raises(IntegrityError, match=constrangere):
        yield
        sesiune.flush()


def adauga[T](sesiune: Session, obiect: T) -> T:
    sesiune.add(obiect)
    sesiune.flush()
    return obiect


def utilizator(email: str = "operator@example.md") -> Utilizator:
    return Utilizator(email=email, nume="Operator", parola_hash="hash", rol=Rol.OPERATOR)


def institutie(**campuri: Any) -> Institutie:
    implicit = dict(
        id="lt-chisinau-spiru-haret",
        cheie="SPIRUHARET",
        denumire="Liceul Teoretic „Spiru Haret”",
        raion="Chișinău",
        localitate="Chișinău",
        localitate_cheie="CHISINAU",
    )
    return Institutie(**(implicit | campuri))


def document(autor: Utilizator, **campuri: Any) -> Document:
    implicit = dict(
        nume_fisier="bac2025.pdf",
        sha256=bytes(32),
        dimensiune=1024,
        cale_stocare="documente/x.pdf",
        url_sursa="https://ance.gov.md/bac2025.pdf",
        descarcat_la=date(2025, 7, 10),
        incarcat_de=autor.id,
    )
    return Document(**(implicit | campuri))


def import_(doc: Document, **campuri: Any) -> Import:
    implicit = dict(
        document_id=doc.id,
        sesiune_an=2025,
        stare=StareImport.REVIZUIRE,
        creat_de=doc.incarcat_de,
    )
    return Import(**(implicit | campuri))


def rand(imp: Import, **campuri: Any) -> RandImport:
    implicit = dict(
        import_id=imp.id,
        pagina=1,
        pozitie=1,
        raion="Chișinău",
        localitate="Chișinău",
        denumire_bruta="Liceul Teoretic „Spiru Haret”",
        cheie="SPIRUHARET",
        propunere=Decizie.REVIZUIRE,
    )
    return RandImport(**(implicit | campuri))
