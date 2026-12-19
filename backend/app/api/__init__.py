"""The HTTP layer of the admin panel. Start it with:

    uv run --directory backend uvicorn app.api:creeaza_aplicatie --factory
"""
from __future__ import annotations

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.api import autentificare, conturi, importuri, institutii, panou, publicari, revizuire
from app.api.dependinte import verifica_origine
from app.api.erori import Problema, raspuns_problema
from app.api.limite import LimitaCorp
from app.config import Setari
from app.config import setari as setari_din_mediu
from app.db import creeaza_motor

_DETALII_HTTP = {404: "resursa nu există", 405: "metoda nu este permisă pentru această adresă"}


def creeaza_aplicatie(setari: Setari | None = None) -> FastAPI:
    setari = setari or setari_din_mediu()
    app = FastAPI(
        title="eGov4Schools — administrare",
        dependencies=[Depends(verifica_origine)],
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    app.state.setari = setari
    app.state.motor = creeaza_motor(setari.database_url)
    # One way to get a session, shared by the routes and the work they leave for after the response.
    app.state.deschide_sesiune = lambda: Session(app.state.motor)
    app.add_middleware(LimitaCorp)

    @app.exception_handler(Problema)
    def _problema(_: Request, eroare: Problema) -> JSONResponse:
        return raspuns_problema(eroare.stare, eroare.detaliu, **eroare.extra)

    @app.exception_handler(HTTPException)
    def _http(_: Request, eroare: HTTPException) -> JSONResponse:
        return raspuns_problema(
            eroare.status_code, _DETALII_HTTP.get(eroare.status_code, str(eroare.detail))
        )

    @app.exception_handler(RequestValidationError)
    def _validare(_: Request, eroare: RequestValidationError) -> JSONResponse:
        erori = [
            {"camp": ".".join(str(p) for p in e["loc"]), "mesaj": e["msg"]} for e in eroare.errors()
        ]
        return raspuns_problema(422, "datele trimise nu sunt valide", erori=erori)

    @app.exception_handler(Exception)
    def _neasteptata(_: Request, __: Exception) -> JSONResponse:
        # Starlette re-raises after this response, so the error still reaches the server log.
        return raspuns_problema(500, "eroare internă; încearcă din nou")

    app.include_router(autentificare.ruter)
    app.include_router(importuri.ruter)
    app.include_router(revizuire.ruter)
    app.include_router(institutii.ruter)
    app.include_router(publicari.ruter)
    app.include_router(panou.ruter)
    app.include_router(conturi.ruter)
    return app
