"""Uploading reports and following their imports."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, Form, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import stocare
from app.api.dependinte import cere_rol, sesiune_db, setari_aplicatie
from app.api.erori import Problema
from app.config import Setari
from app.importuri import DocumentExistent, creeaza_import
from app.models import Document, Import, Rol, StareImport, Utilizator
from app.stocare import DocumentPreaMare, NuEstePdf, stocheaza_document

ruter = APIRouter(prefix="/api/importuri")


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
    document: DocumentRaspuns


def _raspuns(sesiune: Session, importul: Import) -> ImportRaspuns:
    document = sesiune.get_one(Document, importul.document_id)
    return ImportRaspuns(
        id=importul.id,
        sesiune_an=importul.sesiune_an,
        stare=importul.stare,
        mesaj_eroare=importul.mesaj_eroare,
        creat_la=importul.creat_la,
        document=DocumentRaspuns(
            nume_fisier=document.nume_fisier,
            sha256=document.sha256.hex(),
            dimensiune=document.dimensiune,
            url_sursa=document.url_sursa,
            descarcat_la=document.descarcat_la,
        ),
    )


@ruter.post("", status_code=201)
def incarca(
    fisier: UploadFile,
    sesiune_an: int = Form(ge=2000, le=2100),
    url_sursa: str = Form(pattern=r"^https?://"),
    descarcat_la: date = Form(),
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> ImportRaspuns:
    if descarcat_la > date.today():
        raise Problema(422, "data descărcării nu poate fi în viitor")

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
            # Kept as text for the operator; never used as a path.
            nume_fisier=fisier.filename or "document.pdf",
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
    return _raspuns(sesiune, importul)
