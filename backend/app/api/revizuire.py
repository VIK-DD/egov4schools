"""The review queue: rows of one import, the operator's decisions and corrections."""
from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.api.dependinte import Motiv, Nume, cere_rol, sesiune_db
from app.api.erori import Problema
from app.importuri import StareNepotrivita
from app.models import CAMPURI_NUMERICE, Corectie, DecizieRand, Import, Institutie, RandImport, Rol, Utilizator
from app.pipeline.match import Decizie as Propunere
from app.revizuire import (
    CorectieInvalida,
    DecizieInvalida,
    InstitutieNoua,
    corecteaza_rand,
    decide_rand,
)

ruter = APIRouter(prefix="/api/importuri/{id_import}/randuri")


class Filtru(StrEnum):
    TOATE = "toate"
    NEDECISE = "nedecise"
    PROBLEME = "probleme"


class InstitutieScurta(BaseModel):
    id: str
    denumire: str
    localitate: str


class SugestieRaspuns(BaseModel):
    institutie_id: str
    scor: float
    motiv: str
    institutie: InstitutieScurta | None


class CorectieRaspuns(BaseModel):
    camp: str
    valoare_originala: float | None
    valoare_noua: float
    motiv: str
    creat_la: datetime


class RandRaspuns(BaseModel):
    id: int
    pagina: int
    pozitie: int
    raion: str
    localitate: str
    denumire_bruta: str
    cheie: str
    # Extracted values with the latest correction of each field applied.
    valori: dict[str, float | None]
    corectii: list[CorectieRaspuns]
    probleme: list[dict[str, Any]]
    propunere: Propunere
    scor: float | None
    motiv_potrivire: str | None
    sugestii: list[SugestieRaspuns]
    decizie: DecizieRand | None
    institutie_id: str | None
    institutie: InstitutieScurta | None
    motiv_decizie: str | None
    # Decided by the matcher, not by a person.
    decis_automat: bool
    decis_la: datetime | None


class InstitutieNouaCerere(BaseModel):
    denumire: Nume | None = None
    raion: Nume | None = None
    localitate: Nume | None = None


class DecizieCerere(BaseModel):
    decizie: DecizieRand
    institutie_id: str | None = None
    motiv: Motiv | None = None
    institutie_noua: InstitutieNouaCerere | None = None


class CorectieCerere(BaseModel):
    camp: str
    valoare: Decimal
    motiv: Motiv


def _f(valoare: Decimal | None) -> float | None:
    return None if valoare is None else float(valoare)


def raspunsuri(sesiune: Session, randuri: list[RandImport]) -> list[RandRaspuns]:
    """Three queries whatever the page holds: corrections and named institutions in bulk."""
    corectii: dict[int, list[Corectie]] = defaultdict(list)
    for c in sesiune.scalars(
        select(Corectie).where(Corectie.rand_id.in_([r.id for r in randuri])).order_by(Corectie.id)
    ):
        corectii[c.rand_id].append(c)

    id_uri = {r.institutie_id for r in randuri if r.institutie_id}
    id_uri |= {s["institutie_id"] for r in randuri for s in r.sugestii}
    institutii = {
        i.id: InstitutieScurta(id=i.id, denumire=i.denumire, localitate=i.localitate)
        for i in sesiune.scalars(select(Institutie).where(Institutie.id.in_(id_uri)))
    }

    def unul(r: RandImport) -> RandRaspuns:
        valori = {camp: _f(getattr(r, camp)) for camp in CAMPURI_NUMERICE}
        for c in corectii[r.id]:
            valori[c.camp] = _f(c.valoare_noua)
        return RandRaspuns(
            id=r.id,
            pagina=r.pagina,
            pozitie=r.pozitie,
            raion=r.raion,
            localitate=r.localitate,
            denumire_bruta=r.denumire_bruta,
            cheie=r.cheie,
            valori=valori,
            corectii=[
                CorectieRaspuns(
                    camp=c.camp,
                    valoare_originala=_f(c.valoare_originala),
                    valoare_noua=float(c.valoare_noua),
                    motiv=c.motiv,
                    creat_la=c.creat_la,
                )
                for c in corectii[r.id]
            ],
            probleme=r.probleme,
            propunere=r.propunere,
            scor=r.scor,
            motiv_potrivire=r.motiv_potrivire,
            sugestii=[SugestieRaspuns(**s, institutie=institutii.get(s["institutie_id"])) for s in r.sugestii],
            decizie=r.decizie,
            institutie_id=r.institutie_id,
            institutie=institutii.get(r.institutie_id) if r.institutie_id else None,
            motiv_decizie=r.motiv_decizie,
            decis_automat=r.decis_la is not None and r.decis_de is None,
            decis_la=r.decis_la,
        )

    return [unul(r) for r in randuri]


def _cere_import(sesiune: Session, id_import: uuid.UUID) -> None:
    if sesiune.get(Import, id_import) is None:
        raise Problema(404, "importul nu există")


def _filtreaza(cerere: Select[tuple[RandImport]], filtru: Filtru) -> Select[tuple[RandImport]]:
    if filtru is Filtru.NEDECISE:
        return cerere.where(RandImport.decizie.is_(None))
    if filtru is Filtru.PROBLEME:
        return cerere.where(func.jsonb_array_length(RandImport.probleme) > 0)
    return cerere


@ruter.get("")
def listeaza(
    id_import: uuid.UUID,
    filtru: Filtru = Filtru.TOATE,
    limita: int = Query(100, ge=1, le=500),
    deplasare: int = Query(0, ge=0),
    _: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> list[RandRaspuns]:
    """Rows in report order, one page at a time."""
    _cere_import(sesiune, id_import)
    cerere = select(RandImport).where(RandImport.import_id == id_import).order_by(RandImport.pozitie)
    randuri = list(sesiune.scalars(_filtreaza(cerere, filtru).limit(limita).offset(deplasare)))
    return raspunsuri(sesiune, randuri)


def _schimba(sesiune: Session, id_import: uuid.UUID, operatie) -> RandRaspuns:  # noqa: ANN001
    _cere_import(sesiune, id_import)
    try:
        rand = operatie()
    except StareNepotrivita as eroare:
        raise Problema(409, f"{eroare}; rândurile se schimbă doar în revizuire") from eroare
    except LookupError as eroare:
        raise Problema(404, "rândul nu există în acest import") from eroare
    except (DecizieInvalida, CorectieInvalida) as eroare:
        raise Problema(422, str(eroare)) from eroare
    sesiune.commit()
    return raspunsuri(sesiune, [rand])[0]


@ruter.post("/{id_rand}/decizie")
def decide(
    id_import: uuid.UUID,
    id_rand: int,
    cerere: DecizieCerere,
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> RandRaspuns:
    noua = InstitutieNoua(**cerere.institutie_noua.model_dump()) if cerere.institutie_noua else None
    return _schimba(
        sesiune,
        id_import,
        lambda: decide_rand(
            sesiune,
            id_import,
            id_rand,
            decizie=cerere.decizie,
            institutie_id=cerere.institutie_id,
            motiv=cerere.motiv,
            noua=noua,
            actor=cont,
        ),
    )


@ruter.post("/{id_rand}/corectii")
def corecteaza(
    id_import: uuid.UUID,
    id_rand: int,
    cerere: CorectieCerere,
    cont: Utilizator = Depends(cere_rol(Rol.OPERATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> RandRaspuns:
    return _schimba(
        sesiune,
        id_import,
        lambda: corecteaza_rand(
            sesiune, id_import, id_rand, camp=cerere.camp, valoare=cerere.valoare, motiv=cerere.motiv, actor=cont
        ),
    )
