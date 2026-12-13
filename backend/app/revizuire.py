"""Review: an operator decides what each extracted row is and corrects what was misread.

Every change happens only while the import is in `revizuire`, holds the import's row lock
(so it cannot race the step to `pregatit`) and writes its audit entry in the same transaction.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import delete, exists, select
from sqlalchemy.orm import Session

from app.audit import scrie_audit
from app.importuri import StareNepotrivita, _blocheaza
from app.models import (
    CAMPURI_NUMERICE,
    Alias,
    Corectie,
    DecizieRand,
    Import,
    Institutie,
    RandImport,
    StareImport,
    Utilizator,
)
from app.pipeline.extract import RandExtras
from app.pipeline.normalize import fara_diacritice, normalizeaza, normalizeaza_localitate
from app.validare import valideaza_rand

ENTITATE_RAND = "rand_import"
ENTITATE_INSTITUTIE = "institutie"

# Short, readable prefixes for the institution types normalize.py recognises.
_PREFIXE = {
    "liceu_teoretic_republican": "ltr",
    "liceu_creativitate": "lci",
    "liceu_teoretic": "lt",
    "gimnaziu_liceu": "gl",
    "colegiu": "col",
    "liceu": "l",
}


# What NUMERIC(10, 2) can hold.
_VALOARE_MAXIMA = Decimal(10) ** 8
_DOUA_ZECIMALE = Decimal("0.01")


class DecizieInvalida(ValueError):
    """The decision cannot be recorded; the message tells the operator why."""


class CorectieInvalida(ValueError):
    """The correction cannot be recorded; the message tells the operator why."""


class AnulareInvalida(ValueError):
    """The import cannot be cancelled as asked; the message tells the operator why."""


# Anything not yet live can be cancelled; extraction in progress finishes or fails first.
_ANULABILE = (StareImport.INCARCAT, StareImport.EROARE, StareImport.REVIZUIRE, StareImport.PREGATIT)


@dataclass(frozen=True)
class InstitutieNoua:
    """What the operator says about a new institution; anything left out comes from the row."""

    denumire: str | None = None
    raion: str | None = None
    localitate: str | None = None


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fara_diacritice(text).lower()).strip("-")


def id_institutie(tip: str | None, localitate: str, nume_propriu: str) -> str:
    """A stable, readable id: type, locality and proper name, e.g. `lt-chisinau-spiru-haret`."""
    return "-".join(p for p in (_PREFIXE.get(tip or "", "inst"), _slug(localitate), _slug(nume_propriu)) if p)


def _id_liber(sesiune: Session, baza: str) -> str:
    id_, n = baza, 1
    while sesiune.get(Institutie, id_) is not None:
        n += 1
        id_ = f"{baza}-{n}"
    return id_


def _import_in_revizuire(sesiune: Session, id_import: uuid.UUID) -> Import:
    importul = _blocheaza(sesiune, id_import)
    if importul.stare is not StareImport.REVIZUIRE:
        raise StareNepotrivita(importul.stare)
    return importul


def _rand_din(sesiune: Session, importul: Import, id_rand: int) -> RandImport:
    rand = sesiune.scalar(
        select(RandImport)
        .where(RandImport.id == id_rand, RandImport.import_id == importul.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if rand is None:
        raise LookupError(f"rândul {id_rand} nu există în importul {importul.id}")
    return rand


def _sterge_daca_orfana(sesiune: Session, id_institutie_: str, actor: Utilizator) -> None:
    """An institution created by a `noua` decision goes away once no row or alias points to it."""
    folosita = sesiune.scalar(
        select(
            exists().where(RandImport.institutie_id == id_institutie_)
            | exists().where(Alias.institutie_id == id_institutie_)
        )
    )
    if folosita:
        return
    inst = sesiune.get(Institutie, id_institutie_)
    if inst is None:
        return
    sesiune.delete(inst)
    sesiune.flush()
    scrie_audit(sesiune, "institutie_stearsa", ENTITATE_INSTITUTIE, id_institutie_, {"motiv": "creată pentru un rând redecis"}, actor=actor)


def _creeaza_institutie(sesiune: Session, rand: RandImport, noua: InstitutieNoua, actor: Utilizator) -> Institutie:
    localitate = noua.localitate or rand.localitate
    d = normalizeaza(rand.denumire_bruta, rand.localitate)
    if not d.cheie:
        raise DecizieInvalida(
            "denumirea nu are nume propriu, deci nu poate întemeia o instituție; "
            "alege una existentă sau exclude rândul"
        )
    localitate_cheie = normalizeaza_localitate(localitate)
    dublura = sesiune.scalar(
        select(Institutie.id).where(Institutie.localitate_cheie == localitate_cheie, Institutie.cheie == d.cheie)
    )
    if dublura is not None:
        raise DecizieInvalida(f"în localitate există deja instituția {dublura} cu același nume; alege-o ca existentă")

    inst = Institutie(
        id=_id_liber(sesiune, id_institutie(d.tip, localitate, d.nume_propriu)),
        cheie=d.cheie,
        denumire=noua.denumire or rand.denumire_bruta,
        raion=noua.raion or rand.raion,
        localitate=localitate,
        localitate_cheie=localitate_cheie,
        tip=d.tip,
    )
    sesiune.add(inst)
    sesiune.flush()
    scrie_audit(
        sesiune,
        "institutie_creata",
        ENTITATE_INSTITUTIE,
        inst.id,
        {"denumire": inst.denumire, "localitate": inst.localitate, "rand_id": rand.id},
        actor=actor,
    )
    return inst


def decide_rand(
    sesiune: Session,
    id_import: uuid.UUID,
    id_rand: int,
    *,
    decizie: DecizieRand,
    actor: Utilizator,
    institutie_id: str | None = None,
    motiv: str | None = None,
    noua: InstitutieNoua | None = None,
) -> RandImport:
    """Record the operator's decision for one row, replacing any earlier one. The caller commits."""
    id_actor = actor.id  # read before any half-made change: a refresh would autoflush it
    importul = _import_in_revizuire(sesiune, id_import)
    rand = _rand_din(sesiune, importul, id_rand)
    motiv = (motiv or "").strip() or None
    anterior = {"decizie": rand.decizie and str(rand.decizie), "institutie_id": rand.institutie_id}

    if decizie is DecizieRand.EXISTENTA and (
        institutie_id is None or sesiune.get(Institutie, institutie_id) is None
    ):
        raise DecizieInvalida(f"instituția {institutie_id} nu există în registru")
    if decizie is DecizieRand.EXCLUS and motiv is None:
        raise DecizieInvalida("excluderea unui rând cere un motiv")

    # Undecided first: a valid state from which the old institution can be released.
    with sesiune.no_autoflush:
        rand.decizie = rand.institutie_id = rand.decis_la = rand.decis_de = None
    sesiune.flush()
    if anterior["decizie"] == DecizieRand.NOUA and anterior["institutie_id"]:
        _sterge_daca_orfana(sesiune, anterior["institutie_id"], actor)

    if decizie is DecizieRand.NOUA:
        institutie_id = _creeaza_institutie(sesiune, rand, noua or InstitutieNoua(), actor).id
    elif decizie is DecizieRand.EXCLUS:
        institutie_id = None

    with sesiune.no_autoflush:
        rand.decizie = decizie
        rand.institutie_id = institutie_id
        rand.motiv_decizie = motiv
        rand.decis_de = id_actor
        rand.decis_la = datetime.now(UTC)
    sesiune.flush()
    scrie_audit(
        sesiune,
        "rand_decis",
        ENTITATE_RAND,
        str(rand.id),
        {
            "import_id": str(importul.id),
            "decizie": str(decizie),
            "institutie_id": institutie_id,
            "motiv": motiv,
            "anterior": anterior,
        },
        actor=actor,
    )
    return rand


def valori_efective(sesiune: Session, rand: RandImport) -> dict[str, Decimal | None]:
    """The row's numbers as extracted, with the latest correction of each field applied."""
    valori = {camp: getattr(rand, camp) for camp in CAMPURI_NUMERICE}
    for camp, valoare in sesiune.execute(
        select(Corectie.camp, Corectie.valoare_noua).where(Corectie.rand_id == rand.id).order_by(Corectie.id)
    ):
        valori[camp] = valoare
    return valori


def _revalideaza(sesiune: Session, rand: RandImport) -> None:
    valori = valori_efective(sesiune, rand)
    extras = RandExtras(
        pagina=rand.pagina,
        raion=rand.raion,
        localitate=rand.localitate,
        denumire=rand.denumire_bruta,
        **{camp: None if v is None else float(v) for camp, v in valori.items()},
    )
    rand.probleme = [p.ca_json() for p in valideaza_rand(extras)]


def corecteaza_rand(
    sesiune: Session,
    id_import: uuid.UUID,
    id_rand: int,
    *,
    camp: str,
    valoare: Decimal,
    motiv: str,
    actor: Utilizator,
) -> RandImport:
    """Correct a misread number. The extracted value stays on the row; the caller commits."""
    id_actor = actor.id
    if camp not in CAMPURI_NUMERICE:
        raise CorectieInvalida(f"câmpul „{camp}” nu se poate corecta; doar valorile numerice")
    motiv = motiv.strip()
    if not motiv:
        raise CorectieInvalida("corecția cere un motiv")
    if not valoare.is_finite() or abs(valoare) >= _VALOARE_MAXIMA:
        raise CorectieInvalida("valoarea nu este un număr plauzibil")
    if valoare != valoare.quantize(_DOUA_ZECIMALE):
        raise CorectieInvalida("valoarea are cel mult două zecimale, ca în raport")

    importul = _import_in_revizuire(sesiune, id_import)
    rand = _rand_din(sesiune, importul, id_rand)
    original = getattr(rand, camp)
    sesiune.add(
        Corectie(rand_id=rand.id, camp=camp, valoare_originala=original, valoare_noua=valoare, motiv=motiv, autor=id_actor)
    )
    sesiune.flush()
    _revalideaza(sesiune, rand)
    sesiune.flush()
    scrie_audit(
        sesiune,
        "rand_corectat",
        ENTITATE_RAND,
        str(rand.id),
        {
            "import_id": str(importul.id),
            "camp": camp,
            "original": None if original is None else str(original),
            "nou": str(valoare),
            "motiv": motiv,
        },
        actor=actor,
    )
    return rand


def anuleaza_import(sesiune: Session, id_import: uuid.UUID, *, actor: Utilizator, motiv: str) -> Import:
    """Take an unpublished import out of the flow, for good. The caller commits.

    Its rows stay, for the record. What only it put in the registry goes: the aliases it taught
    at `pregatit` and the institutions its `noua` decisions created that nothing else uses.
    """
    motiv = motiv.strip()
    if not motiv:
        raise AnulareInvalida("anularea cere un motiv")
    importul = _blocheaza(sesiune, id_import)
    if importul.stare not in _ANULABILE:
        raise StareNepotrivita(importul.stare)

    sesiune.execute(delete(Alias).where(Alias.import_id == importul.id))
    create_aici = sesiune.scalars(
        select(RandImport.institutie_id)
        .where(RandImport.import_id == importul.id, RandImport.decizie == DecizieRand.NOUA)
        .distinct()
    ).all()
    sterse = []
    for id_inst in create_aici:
        folosita_altundeva = sesiune.scalar(
            select(
                exists().where(RandImport.institutie_id == id_inst, RandImport.import_id != importul.id)
                | exists().where(Alias.institutie_id == id_inst)
            )
        )
        if folosita_altundeva:
            continue
        randuri = sesiune.scalars(
            select(RandImport).where(RandImport.import_id == importul.id, RandImport.institutie_id == id_inst)
        ).all()
        with sesiune.no_autoflush:
            for rand in randuri:
                rand.decizie = rand.institutie_id = rand.decis_la = rand.decis_de = rand.motiv_decizie = None
        sesiune.flush()
        _sterge_daca_orfana(sesiune, id_inst, actor)
        sterse.append(id_inst)

    anterioara = importul.stare
    importul.stare = StareImport.ANULAT
    sesiune.flush()
    scrie_audit(
        sesiune,
        "import_anulat",
        "import",
        str(importul.id),
        {"motiv": motiv, "din_starea": str(anterioara), "institutii_sterse": sterse},
        actor=actor,
    )
    return importul
