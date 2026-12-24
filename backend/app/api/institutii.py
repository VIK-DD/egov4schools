"""The institution registry: search, detail with aliases, and descriptive edits."""
from __future__ import annotations

import re
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.dependinte import cere_rol, sesiune_db
from app.api.erori import Problema
from app.models import Alias, Institutie, Rol, Utilizator
from app.pipeline.normalize import fara_diacritice, normalizeaza_localitate
from app.registru import EditareInvalida, editeaza_institutie

ruter = APIRouter(prefix="/api/institutii")


class InstitutieRaspuns(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    denumire: str
    raion: str
    localitate: str
    tip: str | None
    profiluri: list[str]
    limbi: list[str]


class AliasRaspuns(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    text_brut: str
    import_id: uuid.UUID | None
    creat_la: datetime


class InstitutieDetaliu(InstitutieRaspuns):
    aliasuri: list[AliasRaspuns]


class EditareCerere(BaseModel):
    # Identity fields are not here on purpose; anything else is refused, not ignored.
    model_config = ConfigDict(extra="forbid")

    denumire: str | None = None
    raion: str | None = None
    tip: str | None = None
    profiluri: list[str] | None = None
    limbi: list[str] | None = None


@ruter.get("")
def cauta(
    localitate: str | None = None,
    cautare: str | None = None,
    limita: int = Query(50, ge=1, le=200),
    deplasare: int = Query(0, ge=0),
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> list[InstitutieRaspuns]:
    """By locality (any spelling) and by name, matched on the display name or the matching key."""
    cerere = select(Institutie).order_by(Institutie.id)
    # A blank field from the search form means "any", not "an empty locality" (which matches nothing).
    localitate = (localitate or "").strip()
    cautare = (cautare or "").strip()
    if localitate:
        cerere = cerere.where(Institutie.localitate_cheie == normalizeaza_localitate(localitate))
    if cautare:
        conditii = [Institutie.denumire.icontains(cautare, autoescape=True)]
        cheie = re.sub(r"[^A-Z0-9]+", "", fara_diacritice(cautare).upper())
        if cheie:
            conditii.append(Institutie.cheie.contains(cheie))
        cerere = cerere.where(or_(*conditii))
    return [InstitutieRaspuns.model_validate(i) for i in sesiune.scalars(cerere.limit(limita).offset(deplasare))]


def _detaliu(sesiune: Session, inst: Institutie) -> InstitutieDetaliu:
    aliasuri = sesiune.scalars(select(Alias).where(Alias.institutie_id == inst.id).order_by(Alias.id))
    return InstitutieDetaliu(
        **InstitutieRaspuns.model_validate(inst).model_dump(),
        aliasuri=[AliasRaspuns.model_validate(a) for a in aliasuri],
    )


@ruter.get("/{id_institutie}")
def citeste(
    id_institutie: str,
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> InstitutieDetaliu:
    inst = sesiune.get(Institutie, id_institutie)
    if inst is None:
        raise Problema(404, "instituția nu există")
    return _detaliu(sesiune, inst)


@ruter.patch("/{id_institutie}")
def editeaza(
    id_institutie: str,
    cerere: EditareCerere,
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> InstitutieDetaliu:
    try:
        inst = editeaza_institutie(sesiune, id_institutie, cerere.model_dump(exclude_unset=True), actor=cont)
    except LookupError as eroare:
        raise Problema(404, "instituția nu există") from eroare
    except EditareInvalida as eroare:
        raise Problema(422, str(eroare)) from eroare
    sesiune.commit()
    return _detaliu(sesiune, inst)
