"""Uploading reports and following their imports."""
from __future__ import annotations

import uuid
from collections.abc import Callable
from contextlib import AbstractContextManager as ContextManager
from datetime import date, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Query, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import stocare
from app.api.dependinte import Motiv, cere_rol, sesiune_db, setari_aplicatie
from app.api.erori import Problema
from app.config import Setari
from app.importuri import (
    DocumentExistent,
    ImportNepregatit,
    StareNepotrivita,
    SumarRanduri,
    creeaza_import,
    extrage_import,
    extrage_izolat,
    marcheaza_pregatit,
    reia_extragerea,
    sumar_randuri,
)
from app.models import Document, Import, Rol, StareImport, Utilizator
from app.revizuire import AnulareInvalida, anuleaza_import
from app.stocare import DocumentPreaMare, NuEstePdf, stocheaza_document

ruter = APIRouter(prefix="/api/importuri")
LUNGIME_NUME_FISIER = 255


class DocumentRaspuns(BaseModel):
    nume_fisier: str
    sha256: str
    dimensiune: int
    url_sursa: str
    descarcat_la: date


class ImportRaspuns(BaseModel):
    id: uuid.UUID
    sesiune_an: int
    stare: StareImport
    mesaj_eroare: str | None
    creat_la: datetime
    # When the state last changed: for an import stuck in `extragere`, when extraction started.
    actualizat_la: datetime
    randuri: int
    # Rows, not problems: a row with a blocking problem counts once, under probleme_blocante.
    probleme_blocante: int
    avertismente: int
    automate: int
    nedecise: int
    excluse: int
    document: DocumentRaspuns


def _raspuns(sesiune: Session, importul: Import) -> ImportRaspuns:
    document = sesiune.get_one(Document, importul.document_id)
    return _construieste(importul, document, sumar_randuri(sesiune, [importul.id]).get(importul.id, SumarRanduri()))


def _construieste(importul: Import, document: Document, sumar: SumarRanduri) -> ImportRaspuns:
    return ImportRaspuns(
        probleme_blocante=sumar.blocante,
        avertismente=sumar.avertismente,
        automate=sumar.automate,
        nedecise=sumar.nedecise,
        excluse=sumar.excluse,
        id=importul.id,
        sesiune_an=importul.sesiune_an,
        stare=importul.stare,
        mesaj_eroare=importul.mesaj_eroare,
        creat_la=importul.creat_la,
        actualizat_la=importul.actualizat_la,
        randuri=sumar.randuri,
        document=DocumentRaspuns(
            nume_fisier=document.nume_fisier,
            sha256=document.sha256.hex(),
            dimensiune=document.dimensiune,
            url_sursa=document.url_sursa,
            descarcat_la=document.descarcat_la,
        ),
    )


def _extrage_in_fundal(
    deschide_sesiune: Callable[[], ContextManager[Session]], id_import: uuid.UUID, setari: Setari
) -> None:
    if setari.extragere_izolata:
        extrage_izolat(
            id_import,
            deschide_sesiune=deschide_sesiune,
            timp=setari.extragere_timp_s,
            memorie_mb=setari.extragere_memorie_mb,
        )
        return
    with deschide_sesiune() as sesiune:
        extrage_import(sesiune, id_import, director=setari.director_documente)


@ruter.get("")
def listeaza(
    limita: int = Query(50, ge=1, le=200),
    deplasare: int = Query(0, ge=0),
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> list[ImportRaspuns]:
    """Newest first, one page at a time; three queries whatever the page holds."""
    perechi = sesiune.execute(
        select(Import, Document)
        .join(Document, Import.document_id == Document.id)
        .order_by(Import.creat_la.desc(), Import.id)
        .limit(limita)
        .offset(deplasare)
    ).all()
    sumare = sumar_randuri(sesiune, [importul.id for importul, _ in perechi])
    return [_construieste(i, d, sumare.get(i.id, SumarRanduri())) for i, d in perechi]


@ruter.get("/{id_import}")
def citeste(
    id_import: uuid.UUID,
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> ImportRaspuns:
    importul = sesiune.get(Import, id_import)
    if importul is None:
        raise Problema(404, "importul nu există")
    return _raspuns(sesiune, importul)


@ruter.post("/{id_import}/reluare")
def reia(
    id_import: uuid.UUID,
    request: Request,
    fundal: BackgroundTasks,
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> ImportRaspuns:
    """Run extraction again for an import that never got through it."""
    if sesiune.get(Import, id_import) is None:
        raise Problema(404, "importul nu există")
    try:
        importul = reia_extragerea(sesiune, id_import, actor=cont)
    except StareNepotrivita as eroare:
        raise Problema(409, f"{eroare}; extragerea se reia doar pentru un import blocat sau în eroare") from eroare

    sesiune.commit()
    raspuns = _raspuns(sesiune, importul)
    fundal.add_task(
        _extrage_in_fundal, request.app.state.deschide_sesiune, importul.id, setari
    )
    return raspuns


class AnulareCerere(BaseModel):
    motiv: Motiv


@ruter.post("/{id_import}/anulare")
def anuleaza(
    id_import: uuid.UUID,
    cerere: AnulareCerere,
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> ImportRaspuns:
    """Take an unpublished import out of the flow; a published one is retracted instead."""
    if sesiune.get(Import, id_import) is None:
        raise Problema(404, "importul nu există")
    try:
        importul = anuleaza_import(sesiune, id_import, actor=cont, motiv=cerere.motiv)
    except AnulareInvalida as eroare:
        raise Problema(422, str(eroare)) from eroare
    except StareNepotrivita as eroare:
        raise Problema(409, f"{eroare}; se anulează doar un import nepublicat") from eroare
    sesiune.commit()
    return _raspuns(sesiune, importul)


@ruter.post("/{id_import}/pregatit")
def pregateste(
    id_import: uuid.UUID,
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> ImportRaspuns:
    """revizuire → pregatit, once no row blocks and every row is decided."""
    if sesiune.get(Import, id_import) is None:
        raise Problema(404, "importul nu există")
    try:
        importul = marcheaza_pregatit(sesiune, id_import, actor=cont)
    except ImportNepregatit as eroare:
        raise Problema(409, str(eroare)) from eroare
    sesiune.commit()
    return _raspuns(sesiune, importul)


@ruter.post("", status_code=201)
def incarca(
    request: Request,
    fundal: BackgroundTasks,
    fisier: UploadFile,
    sesiune_an: int = Form(ge=2000, le=2100),
    # A host after the scheme, no spaces, and short enough to be an address rather than a paste.
    url_sursa: str = Form(pattern=r"^https?://[^\s/]+\S*$", max_length=2000),
    descarcat_la: date = Form(),
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> ImportRaspuns:
    # One day of slack: operators date in Moldova time, the server clock may be UTC.
    if descarcat_la > date.today() + timedelta(days=1):
        raise Problema(422, "data descărcării nu poate fi în viitor")
    # A session's report is published after its exam, so it cannot be downloaded in an earlier year.
    if descarcat_la.year < sesiune_an:
        raise Problema(422, f"raportul sesiunii {sesiune_an} nu putea fi descărcat în {descarcat_la.year}")

    try:
        stocat = stocheaza_document(fisier.file, director=setari.director_documente)
    except NuEstePdf as eroare:
        raise Problema(415, "fișierul nu este un PDF") from eroare
    except DocumentPreaMare as eroare:
        limita = stocare.LIMITA_OCTETI // (1024 * 1024)
        raise Problema(413, f"fișierul depășește limita de {limita} MB") from eroare

    try:
        importul = creeaza_import(
            sesiune,
            stocat,
            # Kept as text for the operator; never used as a path. Capped like a file system would.
            nume_fisier=(fisier.filename or "").strip()[:LUNGIME_NUME_FISIER] or "document.pdf",
            sesiune_an=sesiune_an,
            url_sursa=url_sursa,
            descarcat_la=descarcat_la,
            actor=cont,
        )
    except DocumentExistent as eroare:
        raise Problema(
            409, "acest document a fost deja încărcat", import_id=str(eroare.import_existent.id)
        ) from eroare

    sesiune.commit()
    raspuns = _raspuns(sesiune, importul)
    # After the response: the operator gets the import at once and follows its state.
    fundal.add_task(
        _extrage_in_fundal, request.app.state.deschide_sesiune, importul.id, setari
    )
    return raspuns
