"""Editing the institution registry. Identity (id, key, locality) is fixed; descriptions are not."""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.audit import scrie_audit
from app.models import LIMBI, PROFILURI, Institutie, Utilizator
from app.pipeline.normalize import TIPURI

ENTITATE = "institutie"
CAMPURI_EDITABILE = ("denumire", "raion", "tip", "profiluri", "limbi")
# Far longer than any school name; past it, the edit is a paste gone wrong.
LUNGIME_MAXIMA = 200


class EditareInvalida(ValueError):
    """The edit cannot be saved; the message tells the operator why."""


def _verifica(campuri: dict[str, Any]) -> None:
    for camp in ("denumire", "raion"):
        if camp in campuri and not (campuri[camp] or "").strip():
            raise EditareInvalida(f"câmpul „{camp}” nu poate fi gol")
        if camp in campuri and len((campuri[camp] or "").strip()) > LUNGIME_MAXIMA:
            raise EditareInvalida(f"câmpul „{camp}” are peste {LUNGIME_MAXIMA} de caractere")
    tip = (campuri.get("tip") or "").strip()
    if tip and tip not in TIPURI:
        raise EditareInvalida(f"tip necunoscut: {tip}; permise: {', '.join(TIPURI)}")
    for camp, permise in (("profiluri", PROFILURI), ("limbi", LIMBI)):
        necunoscute = sorted(set(campuri.get(camp) or ()) - set(permise))
        if necunoscute:
            raise EditareInvalida(f"{camp} necunoscute: {', '.join(necunoscute)}; permise: {', '.join(permise)}")


def editeaza_institutie(sesiune: Session, id_institutie: str, campuri: dict[str, Any], *, actor: Utilizator) -> Institutie:
    """Change descriptive fields and audit old → new for each one that changed. The caller commits."""
    inst = sesiune.get(Institutie, id_institutie, with_for_update=True)
    if inst is None:
        raise LookupError(f"instituția {id_institutie} nu există")
    straine = set(campuri) - set(CAMPURI_EDITABILE)
    if straine:
        raise EditareInvalida(f"nu se pot edita: {', '.join(sorted(straine))}")
    _verifica(campuri)

    schimbari = {}
    for camp, valoare in campuri.items():
        if isinstance(valoare, str):
            valoare = valoare.strip()
        if camp == "tip":
            # A blank type means "not specified", the same as the matcher leaving it unset.
            valoare = valoare or None
        if camp in ("profiluri", "limbi"):
            valoare = sorted(set(valoare or ()))
        vechi = getattr(inst, camp)
        if vechi != valoare:
            schimbari[camp] = [vechi, valoare]
            setattr(inst, camp, valoare)
    if schimbari:
        sesiune.flush()
        scrie_audit(sesiune, "institutie_editata", ENTITATE, inst.id, schimbari, actor=actor)
    return inst
