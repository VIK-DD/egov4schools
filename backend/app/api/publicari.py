"""Publishing and retracting snapshots (administrators), and previewing an import's statistics."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependinte import Motiv, cere_rol, sesiune_db, setari_aplicatie
from app.api.erori import Problema
from app.config import Setari
from app.importuri import StareNepotrivita
from app.models import Document, Import, Publicare, Rol, Utilizator
from app.publicare import (
    NimicDeRetras,
    PublicareInvalida,
    activeaza,
    publica,
    retrage,
    rezultate,
    ultima_versiune_activa,
)
from app.statistici import statistici_sesiune

ruter = APIRouter()


class PublicareRaspuns(BaseModel):
    versiune: int
    import_id: uuid.UUID
    sesiune_an: int
    nume_fisier: str
    # The version /data/ serves now: the latest one not retracted.
    live: bool
    import_inlocuit_id: uuid.UUID | None
    creat_la: datetime
    sha256: str
    nota: str | None
    retrasa: bool


class PublicareCerere(BaseModel):
    nota: Motiv | None = None


class RetragereCerere(BaseModel):
    motiv: Motiv


def _raspunsuri(sesiune: Session, publicari: list[Publicare]) -> list[PublicareRaspuns]:
    """Two queries whatever the page holds: the imports' session and file, and the live version."""
    detalii = {
        id_: (an, fisier)
        for id_, an, fisier in sesiune.execute(
            select(Import.id, Import.sesiune_an, Document.nume_fisier)
            .join(Document, Import.document_id == Document.id)
            .where(Import.id.in_({p.import_id for p in publicari}))
        )
    }
    live = ultima_versiune_activa(sesiune)
    return [_raspuns(p, *detalii[p.import_id], live=p.versiune == live) for p in publicari]


def _raspuns(p: Publicare, sesiune_an: int, nume_fisier: str, *, live: bool) -> PublicareRaspuns:
    return PublicareRaspuns(
        versiune=p.versiune,
        import_id=p.import_id,
        sesiune_an=sesiune_an,
        nume_fisier=nume_fisier,
        live=live,
        import_inlocuit_id=p.import_inlocuit_id,
        creat_la=p.creat_la,
        sha256=p.sha256_snapshot.hex(),
        nota=p.nota,
        retrasa=p.retrasa,
    )


def _pune_live(sesiune: Session, setari: Setari) -> None:
    # After the commit, and from the database: `curent` always follows the latest active version.
    activeaza(setari.director_publicare, ultima_versiune_activa(sesiune))


@ruter.post("/api/importuri/{id_import}/publicare")
def publica_import(
    id_import: uuid.UUID,
    cerere: PublicareCerere,
    cont: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)),
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> PublicareRaspuns:
    if sesiune.get(Import, id_import) is None:
        raise Problema(404, "importul nu există")
    try:
        pub = publica(sesiune, id_import, actor=cont, director=setari.director_publicare, nota=cerere.nota)
    except StareNepotrivita as eroare:
        raise Problema(409, f"{eroare}; se publică doar un import pregătit") from eroare
    sesiune.commit()
    _pune_live(sesiune, setari)
    return _raspunsuri(sesiune, [pub])[0]


@ruter.get("/api/publicari")
def listeaza(
    limita: int = Query(50, ge=1, le=200),
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> list[PublicareRaspuns]:
    return _raspunsuri(sesiune, list(sesiune.scalars(select(Publicare).order_by(Publicare.versiune.desc()).limit(limita))))


@ruter.post("/api/publicari/retragere")
def retrage_ultima(
    cerere: RetragereCerere,
    cont: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)),
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> PublicareRaspuns:
    """Retract the latest active version; the previous one goes back live."""
    try:
        pub = retrage(sesiune, actor=cont, motiv=cerere.motiv)
    except PublicareInvalida as eroare:
        raise Problema(422, str(eroare)) from eroare
    except NimicDeRetras as eroare:
        raise Problema(409, "nu există nicio publicare activă de retras") from eroare
    sesiune.commit()
    _pune_live(sesiune, setari)
    return _raspunsuri(sesiune, [pub])[0]


@ruter.get("/api/importuri/{id_import}/statistici")
def previzualizeaza(
    id_import: uuid.UUID,
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> dict[str, Any]:
    """The session's statistics from this import's decided rows, as they would be published."""
    if sesiune.get(Import, id_import) is None:
        raise Problema(404, "importul nu există")
    rezultate_, _corectii = rezultate(sesiune, [id_import])
    return statistici_sesiune(rezultate_)
