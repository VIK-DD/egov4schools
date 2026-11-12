"""Imports: one per uploaded report, moving through the states of the import flow."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import scrie_audit
from app.models import Document, Import, StareImport, Utilizator
from app.stocare import DocumentStocat

ENTITATE = "import"


class DocumentExistent(Exception):
    """The same bytes were uploaded before; carries the import they belong to."""

    def __init__(self, import_existent: Import) -> None:
        super().__init__("documentul a fost deja încărcat")
        self.import_existent = import_existent


def creeaza_import(
    sesiune: Session,
    document: DocumentStocat,
    *,
    nume_fisier: str,
    sesiune_an: int,
    url_sursa: str,
    descarcat_la: date,
    actor: Utilizator,
) -> Import:
    existent = sesiune.scalar(
        select(Import)
        .join(Document, Import.document_id == Document.id)
        .where(Document.sha256 == document.amprenta)
        .order_by(Import.creat_la)
        .limit(1)
    )
    if existent is not None:
        raise DocumentExistent(existent)

    stocat = Document(
        nume_fisier=nume_fisier,
        sha256=document.amprenta,
        dimensiune=document.octeti,
        # Relative to DIRECTOR_DOCUMENTE, so the directory can move without touching the rows.
        cale_stocare=document.cale.name,
        url_sursa=url_sursa,
        descarcat_la=descarcat_la,
        incarcat_de=actor.id,
    )
    sesiune.add(stocat)
    sesiune.flush()

    importul = Import(
        document_id=stocat.id, sesiune_an=sesiune_an, stare=StareImport.INCARCAT, creat_de=actor.id
    )
    sesiune.add(importul)
    sesiune.flush()

    scrie_audit(
        sesiune,
        "import_creat",
        ENTITATE,
        str(importul.id),
        {"sha256": document.amprenta.hex(), "nume_fisier": nume_fisier, "sesiune_an": sesiune_an},
        actor=actor,
    )
    return importul
