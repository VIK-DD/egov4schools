"""What the admin panel opens on: a summary of the work, and the activity journal."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependinte import cere_rol, sesiune_db
from app.api.importuri import ImportRaspuns, _raspuns
from app.models import Import, InregistrareAudit, Institutie, RandImport, Rol, StareImport, Utilizator
from app.publicare import ultima_versiune_activa

ruter = APIRouter()


class PanouRaspuns(BaseModel):
    institutii: int
    sesiuni_publicate: list[int]
    importuri_in_revizuire: int
    randuri_nedecise: int
    versiune_live: int | None
    ultimul_import: ImportRaspuns | None


class IntrareJurnal(BaseModel):
    id: int
    creat_la: datetime
    # The account's name, or "Sistem" for what the CLI did before any account existed.
    autor: str
    actiune: str
    entitate: str
    entitate_id: str | None
    detalii: dict[str, Any]


@ruter.get("/api/panou")
def panou(
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> PanouRaspuns:
    in_revizuire = select(Import.id).where(Import.stare == StareImport.REVIZUIRE)
    ultimul = sesiune.scalar(select(Import).order_by(Import.creat_la.desc(), Import.id).limit(1))
    return PanouRaspuns(
        institutii=sesiune.scalar(select(func.count()).select_from(Institutie)) or 0,
        sesiuni_publicate=sorted(sesiune.scalars(select(Import.sesiune_an).where(Import.stare == StareImport.PUBLICAT))),
        importuri_in_revizuire=sesiune.scalar(select(func.count()).select_from(in_revizuire.subquery())) or 0,
        randuri_nedecise=sesiune.scalar(
            select(func.count()).where(RandImport.import_id.in_(in_revizuire), RandImport.decizie.is_(None))
        ) or 0,
        versiune_live=ultima_versiune_activa(sesiune),
        ultimul_import=_raspuns(sesiune, ultimul) if ultimul else None,
    )


@ruter.get("/api/jurnal")
def jurnal(
    limita: int = Query(20, ge=1, le=100),
    inainte_de: int | None = Query(None, ge=1),
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> list[IntrareJurnal]:
    """Newest first. The next page starts before the last id seen, so new entries do not shift it."""
    cerere = (
        select(InregistrareAudit, Utilizator.nume)
        .outerjoin(Utilizator, InregistrareAudit.utilizator_id == Utilizator.id)
        .order_by(InregistrareAudit.id.desc())
        .limit(limita)
    )
    if inainte_de is not None:
        cerere = cerere.where(InregistrareAudit.id < inainte_de)
    randuri = sesiune.execute(cerere).all()
    return [
        IntrareJurnal(
            id=i.id, creat_la=i.creat_la, autor=nume or "Sistem", actiune=i.actiune,
            entitate=i.entitate, entitate_id=i.entitate_id, detalii=i.detalii,
        )
        for i, nume in randuri
    ]
