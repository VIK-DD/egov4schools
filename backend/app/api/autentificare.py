"""Signing in and out over HTTP. The rules live in app/autentificare.py; this only carries the cookie."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.dependinte import COOKIE_SESIUNE, sesiune_db, setari_aplicatie, utilizator_curent
from app.api.erori import Problema
from app.autentificare import (
    DURATA_SESIUNE,
    AutentificareEsuata,
    autentifica,
    creeaza_sesiune,
    inchide_sesiune,
)
from app.config import Setari
from app.securitate import LUNGIME_MAXIMA
from app.models import Rol, Utilizator

CALE_COOKIE = "/api"

ruter = APIRouter(prefix="/api/autentificare")


class Credentiale(BaseModel):
    # Bounded so an oversized password is refused before argon2 spends time hashing it.
    email: str = Field(max_length=320)
    parola: str = Field(max_length=LUNGIME_MAXIMA)


class ContCurent(BaseModel):
    email: str
    nume: str
    rol: Rol


@ruter.post("", status_code=204)
def intra(
    date: Credentiale,
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> Response:
    try:
        cont = autentifica(sesiune, date.email, date.parola)
    except AutentificareEsuata as eroare:
        # The failure counter and its audit entry must outlive the refusal.
        sesiune.commit()
        raise Problema(401, str(eroare)) from eroare

    token = creeaza_sesiune(sesiune, cont)
    sesiune.commit()

    raspuns = Response(status_code=204)
    raspuns.set_cookie(
        COOKIE_SESIUNE,
        token,
        max_age=int(DURATA_SESIUNE.total_seconds()),
        path=CALE_COOKIE,
        secure=setari.cookie_secure,
        httponly=True,
        samesite="strict",
    )
    return raspuns


@ruter.get("")
def cont_curent(cont: Utilizator = Depends(utilizator_curent)) -> ContCurent:
    return ContCurent(email=cont.email, nume=cont.nume, rol=cont.rol)


@ruter.delete("", status_code=204)
def iese(
    request: Request,
    sesiune: Session = Depends(sesiune_db),
    setari: Setari = Depends(setari_aplicatie),
) -> Response:
    token = request.cookies.get(COOKIE_SESIUNE)
    if token:
        inchide_sesiune(sesiune, token)
        sesiune.commit()

    raspuns = Response(status_code=204)
    raspuns.delete_cookie(
        COOKIE_SESIUNE, path=CALE_COOKIE, secure=setari.cookie_secure, httponly=True, samesite="strict"
    )
    return raspuns
