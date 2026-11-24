"""A cap on request bodies, applied before anything parses them.

The framework reads and spools a multipart body before the route — and its sign-in check —
ever runs. Without this, anyone could make the server write an arbitrarily large upload to
disk just by sending it.
"""
from __future__ import annotations

from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import stocare
from app.api.erori import raspuns_problema

# Room for the multipart framing and the form fields that travel with the file.
MARJA_FORMULAR = 1024 * 1024


def limita_corp() -> int:
    return stocare.LIMITA_OCTETI + MARJA_FORMULAR


def _detaliu() -> str:
    return f"cererea depășește limita de {stocare.LIMITA_OCTETI // (1024 * 1024)} MB"


class LimitaCorp:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        limita = limita_corp()
        declarat = dict(scope["headers"]).get(b"content-length")
        if declarat is not None and declarat.isdigit() and int(declarat) > limita:
            # Answer without reading a single byte of the body.
            await raspuns_problema(413, _detaliu())(scope, receive, send)
            return

        primiti = 0

        async def receive_numarat() -> Message:
            # Covers bodies sent without a declared length, and declared lengths that lie.
            nonlocal primiti
            mesaj = await receive()
            if mesaj["type"] == "http.request":
                primiti += len(mesaj.get("body", b""))
                if primiti > limita:
                    raise HTTPException(413, _detaliu())
            return mesaj

        await self.app(scope, receive_numarat, send)
