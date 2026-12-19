"""Accounts, for administrators: who can sign in, with which role. Creating one stays a CLI job."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.dependinte import cere_rol, sesiune_db
from app.api.erori import Problema
from app.conturi import (
    ContNecunoscut,
    OperatieInterzisa,
    deblocheaza_cont,
    dezactiveaza_din_panou,
    listeaza_conturi,
    reactiveaza_cont,
    schimba_rol,
)
from app.models import Rol, Utilizator

ruter = APIRouter(prefix="/api/conturi")


class ContRaspuns(BaseModel):
    email: str
    nume: str
    rol: Rol
    activ: bool
    # Locked after too many wrong passwords, until blocat_pana_la.
    blocat: bool
    blocat_pana_la: datetime | None
    creat_la: datetime


class RolCerere(BaseModel):
    rol: Rol


def _raspuns(c: Utilizator) -> ContRaspuns:
    blocat = c.blocat_pana_la is not None and c.blocat_pana_la > datetime.now(UTC)
    return ContRaspuns(
        email=c.email, nume=c.nume, rol=c.rol, activ=c.activ,
        blocat=blocat, blocat_pana_la=c.blocat_pana_la if blocat else None, creat_la=c.creat_la,
    )


def _schimba(sesiune: Session, operatie) -> ContRaspuns:  # noqa: ANN001
    try:
        cont = operatie()
    except ContNecunoscut as eroare:
        raise Problema(404, "contul nu există") from eroare
    except OperatieInterzisa as eroare:
        raise Problema(409, str(eroare)) from eroare
    sesiune.commit()
    return _raspuns(cont)


@ruter.get("")
def listeaza(
    _: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)),
    sesiune: Session = Depends(sesiune_db),
) -> list[ContRaspuns]:
    return [_raspuns(c) for c in listeaza_conturi(sesiune)]


@ruter.post("/{email}/dezactivare")
def dezactiveaza(email: str, cont: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)), sesiune: Session = Depends(sesiune_db)) -> ContRaspuns:
    """Signs the account out everywhere at once: its sessions stop validating."""
    return _schimba(sesiune, lambda: dezactiveaza_din_panou(sesiune, email, actor=cont))


@ruter.post("/{email}/activare")
def activeaza(email: str, cont: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)), sesiune: Session = Depends(sesiune_db)) -> ContRaspuns:
    return _schimba(sesiune, lambda: reactiveaza_cont(sesiune, email, actor=cont))


@ruter.post("/{email}/deblocare")
def deblocheaza(email: str, cont: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)), sesiune: Session = Depends(sesiune_db)) -> ContRaspuns:
    return _schimba(sesiune, lambda: deblocheaza_cont(sesiune, email, actor=cont))


@ruter.patch("/{email}")
def schimba(email: str, cerere: RolCerere, cont: Utilizator = Depends(cere_rol(Rol.ADMINISTRATOR)), sesiune: Session = Depends(sesiune_db)) -> ContRaspuns:
    return _schimba(sesiune, lambda: schimba_rol(sesiune, email, cerere.rol, actor=cont))
