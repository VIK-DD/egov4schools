"""Accounts. There is no public sign-up: these run from the CLI or from the admin panel."""
from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.audit import scrie_audit
from app.models import Rol, SesiuneAutentificare, Utilizator
from app.securitate import LUNGIME_MAXIMA, LUNGIME_MINIMA, hash_parola, parola_valida

ENTITATE = "utilizator"


class ContExistent(Exception):
    """The address already belongs to an account."""


class ContNecunoscut(Exception):
    """No account for this address."""


class OperatieInterzisa(Exception):
    """A change that would lock its own author out; the message says why."""


class ParolaSlaba(Exception):
    """Shorter than the minimum length."""


def _inchide_sesiunile(sesiune: Session, cont: Utilizator) -> None:
    """Sign the account out everywhere: every token it holds stops working."""
    sesiune.execute(delete(SesiuneAutentificare).where(SesiuneAutentificare.utilizator_id == cont.id))


def normalizeaza_email(email: str) -> str:
    return email.strip().lower()


def gaseste_cont(sesiune: Session, email: str, *, blocheaza: bool = False) -> Utilizator | None:
    """`blocheaza` takes a row lock until the transaction ends, for read-then-write on the account."""
    interogare = select(Utilizator).where(Utilizator.email == normalizeaza_email(email))
    if blocheaza:
        # populate_existing: a copy already in this session would otherwise hide what the lock waited for.
        interogare = interogare.with_for_update().execution_options(populate_existing=True)
    return sesiune.scalar(interogare)


def _cere_cont(sesiune: Session, email: str) -> Utilizator:
    cont = gaseste_cont(sesiune, email)
    if cont is None:
        raise ContNecunoscut(f"nu există un cont pentru {normalizeaza_email(email)}")
    return cont


def _cere_parola_buna(parola: str) -> None:
    if not parola_valida(parola):
        raise ParolaSlaba(f"parola trebuie să aibă între {LUNGIME_MINIMA} și {LUNGIME_MAXIMA} de caractere")


def creeaza_cont(
    sesiune: Session,
    email: str,
    nume: str,
    parola: str,
    rol: Rol,
    *,
    actor: Utilizator | None = None,
) -> Utilizator:
    adresa = normalizeaza_email(email)
    _cere_parola_buna(parola)
    if gaseste_cont(sesiune, adresa) is not None:
        raise ContExistent(f"{adresa} are deja un cont")

    cont = Utilizator(email=adresa, nume=nume.strip(), parola_hash=hash_parola(parola), rol=rol)
    sesiune.add(cont)
    sesiune.flush()

    scrie_audit(
        sesiune,
        "cont_creat",
        ENTITATE,
        str(cont.id),
        {"email": adresa, "rol": rol.value},
        actor=actor,
    )
    return cont


def schimba_parola(
    sesiune: Session, email: str, parola_noua: str, *, actor: Utilizator | None = None
) -> None:
    _cere_parola_buna(parola_noua)
    cont = _cere_cont(sesiune, email)
    cont.parola_hash = hash_parola(parola_noua)
    # A new password ends the lockout: whoever set it proved they hold the account.
    cont.esecuri_autentificare = 0
    cont.blocat_pana_la = None
    _inchide_sesiunile(sesiune, cont)
    sesiune.flush()

    scrie_audit(sesiune, "parola_schimbata", ENTITATE, str(cont.id), {"email": cont.email}, actor=actor)


def dezactiveaza_cont(sesiune: Session, email: str, *, actor: Utilizator | None = None) -> None:
    """The account stays — the audit trail points at it — but it can no longer sign in."""
    cont = _cere_cont(sesiune, email)
    cont.activ = False
    # Deleted, not just refused: reactivating the account must not bring an old token back.
    _inchide_sesiunile(sesiune, cont)
    sesiune.flush()

    scrie_audit(sesiune, "cont_dezactivat", ENTITATE, str(cont.id), {"email": cont.email}, actor=actor)


def listeaza_conturi(sesiune: Session) -> list[Utilizator]:
    return list(sesiune.scalars(select(Utilizator).order_by(Utilizator.email)))


def _nu_pe_sine(cont: Utilizator, actor: Utilizator, ce: str) -> None:
    # The acting administrator is always active; refusing changes to themselves is what keeps at least one.
    if cont.id == actor.id:
        raise OperatieInterzisa(f"nu îți poți {ce} propriul cont; o face alt administrator")


def dezactiveaza_din_panou(sesiune: Session, email: str, *, actor: Utilizator) -> Utilizator:
    cont = _cere_cont(sesiune, email)
    _nu_pe_sine(cont, actor, "dezactiva")
    dezactiveaza_cont(sesiune, email, actor=actor)
    return cont


def reactiveaza_cont(sesiune: Session, email: str, *, actor: Utilizator) -> Utilizator:
    cont = _cere_cont(sesiune, email)
    if not cont.activ:
        cont.activ = True
        sesiune.flush()
        scrie_audit(sesiune, "cont_reactivat", ENTITATE, str(cont.id), {"email": cont.email}, actor=actor)
    return cont


def schimba_rol(sesiune: Session, email: str, rol: Rol, *, actor: Utilizator) -> Utilizator:
    cont = _cere_cont(sesiune, email)
    if cont.rol is rol:
        return cont
    _nu_pe_sine(cont, actor, "schimba rolul la")
    anterior = cont.rol
    cont.rol = rol
    sesiune.flush()
    scrie_audit(
        sesiune, "rol_schimbat", ENTITATE, str(cont.id),
        {"email": cont.email, "din": str(anterior), "in": str(rol)}, actor=actor,
    )
    return cont


def deblocheaza_cont(sesiune: Session, email: str, *, actor: Utilizator) -> Utilizator:
    """Lift a lockout after too many wrong passwords, before its 15 minutes run out."""
    cont = _cere_cont(sesiune, email)
    cont.esecuri_autentificare = 0
    cont.blocat_pana_la = None
    sesiune.flush()
    scrie_audit(sesiune, "cont_deblocat", ENTITATE, str(cont.id), {"email": cont.email}, actor=actor)
    return cont
