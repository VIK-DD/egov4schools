"""Signing in, locking out, and the life of a session.

One rule runs through this module: the caller learns only that signing in failed.
Wrong password, unknown address, locked or disabled account all raise the same error
with the same message. The real reason goes to the audit trail, where an operator can
read it and an attacker cannot.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.audit import scrie_audit
from app.conturi import gaseste_cont, normalizeaza_email
from app.models import SesiuneAutentificare, Utilizator
from app.securitate import HASH_FALS, verifica_parola

MAX_ESECURI = 5
DURATA_BLOCARE = timedelta(minutes=15)
DURATA_SESIUNE = timedelta(hours=8)
OCTETI_TOKEN = 32

ENTITATE = "sesiune"


class AutentificareEsuata(Exception):
    """Raised for every failed sign-in, whatever the reason."""

    def __init__(self) -> None:
        super().__init__("email sau parolă greșită")


def _amprenta(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def _blocat(cont: Utilizator, acum: datetime) -> bool:
    return cont.blocat_pana_la is not None and cont.blocat_pana_la > acum


def _inregistreaza_esec(sesiune: Session, cont: Utilizator, acum: datetime, motiv: str) -> None:
    cont.esecuri_autentificare += 1
    if cont.esecuri_autentificare >= MAX_ESECURI:
        cont.blocat_pana_la = acum + DURATA_BLOCARE
    sesiune.flush()

    scrie_audit(
        sesiune,
        "autentificare_esuata",
        ENTITATE,
        str(cont.id),
        {"email": cont.email, "motiv": motiv, "esecuri": cont.esecuri_autentificare},
    )


def autentifica(sesiune: Session, email: str, parola: str) -> Utilizator:
    acum = datetime.now(UTC)
    # Locked until the caller commits: parallel guesses queue up here, so each one sees the
    # failures counted before it and the lockout cannot be outrun.
    cont = gaseste_cont(sesiune, email, blocheaza=True)

    if cont is None:
        # Verify against a decoy so the answer takes the same time as for a real account.
        verifica_parola(HASH_FALS, parola)
        scrie_audit(
            sesiune,
            "autentificare_esuata",
            ENTITATE,
            None,
            {"email": normalizeaza_email(email), "motiv": "cont inexistent"},
        )
        raise AutentificareEsuata

    if _blocat(cont, acum):
        # Refused without counting: if attempts on a locked account extended the lock, anyone
        # knowing the address could keep it locked forever.
        scrie_audit(
            sesiune,
            "autentificare_esuata",
            ENTITATE,
            str(cont.id),
            {"email": cont.email, "motiv": "cont blocat", "esecuri": cont.esecuri_autentificare},
        )
        raise AutentificareEsuata

    if cont.blocat_pana_la is not None:
        # The lock has run out: start counting afresh, so one more mistake does not relock.
        cont.esecuri_autentificare = 0
        cont.blocat_pana_la = None
        sesiune.flush()

    if not cont.activ:
        _inregistreaza_esec(sesiune, cont, acum, "cont dezactivat")
        raise AutentificareEsuata

    if not verifica_parola(cont.parola_hash, parola):
        _inregistreaza_esec(sesiune, cont, acum, "parolă greșită")
        raise AutentificareEsuata

    # A good sign-in ends both the counter and any lock left over from earlier failures.
    cont.esecuri_autentificare = 0
    cont.blocat_pana_la = None
    sesiune.flush()

    scrie_audit(sesiune, "autentificare", ENTITATE, str(cont.id), {"email": cont.email}, actor=cont)
    return cont


def creeaza_sesiune(sesiune: Session, cont: Utilizator) -> str:
    """Returns the token in the clear, once. Only its hash is kept."""
    token = secrets.token_urlsafe(OCTETI_TOKEN)
    acum = datetime.now(UTC)

    sesiune.add(
        SesiuneAutentificare(
            token_hash=_amprenta(token),
            utilizator_id=cont.id,
            creat_la=acum,
            expira_la=acum + DURATA_SESIUNE,
        )
    )
    sesiune.flush()
    return token


def sesiune_valida(sesiune: Session, token: str) -> Utilizator | None:
    """The account behind a live session, or None — expired, unknown or disabled."""
    stocata = sesiune.scalar(
        select(SesiuneAutentificare).where(SesiuneAutentificare.token_hash == _amprenta(token))
    )
    if stocata is None or stocata.expira_la <= datetime.now(UTC):
        return None

    cont = sesiune.get(Utilizator, stocata.utilizator_id)
    if cont is None or not cont.activ:
        return None
    return cont


def inchide_sesiune(sesiune: Session, token: str) -> None:
    sesiune.execute(
        delete(SesiuneAutentificare).where(SesiuneAutentificare.token_hash == _amprenta(token))
    )
    sesiune.flush()


def sterge_sesiuni_expirate(sesiune: Session) -> int:
    """Housekeeping: expired sessions are dead weight, not history."""
    rezultat = sesiune.execute(
        delete(SesiuneAutentificare).where(SesiuneAutentificare.expira_la <= datetime.now(UTC))
    )
    sesiune.flush()
    return rezultat.rowcount or 0
