"""What a route can ask for: a database session, the signed-in account, a minimum role."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Request
from pydantic import Field
from sqlalchemy.orm import Session

from app.api.erori import Problema
from app.autentificare import sesiune_valida
from app.config import Setari
from app.models import Rol, Utilizator

COOKIE_SESIUNE = "sesiune"

_METODE_SIGURE = frozenset({"GET", "HEAD", "OPTIONS"})
_RANG = {Rol.OPERATOR: 1, Rol.ADMINISTRATOR: 2}


def setari_aplicatie(request: Request) -> Setari:
    return request.app.state.setari


def sesiune_db(request: Request) -> Iterator[Session]:
    """Routes commit their own work; whatever is left uncommitted is rolled back on close."""
    with request.app.state.deschide_sesiune() as sesiune:
        yield sesiune


def verifica_origine(request: Request) -> None:
    """CSRF: SameSite=Strict on the cookie, plus this check on every request that changes something."""
    if request.method in _METODE_SIGURE:
        return
    if request.headers.get("origin") != setari_aplicatie(request).origine_permisa:
        raise Problema(403, "cererea nu vine de la o origine permisă")


def utilizator_curent(request: Request, sesiune: Session = Depends(sesiune_db)) -> Utilizator:
    token = request.cookies.get(COOKIE_SESIUNE)
    cont = sesiune_valida(sesiune, token) if token else None
    if cont is None:
        raise Problema(401, "autentificare necesară")
    return cont


def cere_rol(rol: Rol) -> Callable[..., Utilizator]:
    """An administrator can do everything an operator can."""

    def verifica(cont: Utilizator = Depends(utilizator_curent)) -> Utilizator:
        if _RANG[cont.rol] < _RANG[rol]:
            raise Problema(403, "rolul contului nu permite această acțiune")
        return cont

    return verifica


# Free text an operator types (a reason, a note) ends up in the audit trail and, for corrections,
# in the public dataset. Long enough for any explanation, short of a pasted document.
Motiv = Annotated[str, Field(max_length=1000)]
# A name, district or locality typed by an operator; the same bound as the registry edit.
Nume = Annotated[str, Field(max_length=200)]
