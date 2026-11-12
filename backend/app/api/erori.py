"""Errors leave the API as application/problem+json (RFC 9457), with `detail` in Romanian."""
from __future__ import annotations

from http import HTTPStatus
from typing import Any

from fastapi.responses import JSONResponse

TIP_PROBLEMA = "application/problem+json"

_TITLURI = {
    400: "Cerere greșită",
    401: "Neautentificat",
    403: "Acces refuzat",
    404: "Negăsit",
    405: "Metodă nepermisă",
    409: "Conflict",
    413: "Fișier prea mare",
    415: "Tip de fișier neacceptat",
    422: "Date invalide",
    500: "Eroare internă",
}


class Problema(Exception):
    """Raise anywhere under a request; the handler turns it into a problem+json response."""

    def __init__(self, stare: int, detaliu: str, **extra: Any) -> None:
        super().__init__(detaliu)
        self.stare = stare
        self.detaliu = detaliu
        self.extra = extra


def raspuns_problema(stare: int, detaliu: str, **extra: Any) -> JSONResponse:
    corp = {
        "type": "about:blank",
        "title": _TITLURI.get(stare, HTTPStatus(stare).phrase),
        "status": stare,
        "detail": detaliu,
        **extra,
    }
    return JSONResponse(corp, status_code=stare, media_type=TIP_PROBLEMA)
