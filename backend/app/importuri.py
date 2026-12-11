"""Imports: one per uploaded report, moving through the states of the import flow."""
from __future__ import annotations

import logging
import resource
import subprocess
import sys
import uuid
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

from sqlalchemy import and_, delete, func, not_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.audit import scrie_audit
from app.models import CAMPURI_NUMERICE, Alias, DecizieRand, Document, Import, RandImport, StareImport, Utilizator
from app.pipeline.extract import RandExtras, RaportPreaLung, extrage
from app.pipeline.normalize import normalizeaza
from app.potrivire import RegistruDb
from app.stocare import DocumentStocat
from app.validare import valideaza_rand

ENTITATE = "import"
MAX_PAGINI = 300
# Real reports take seconds; an import still in `extragere` after this was abandoned.
EXTRAGERE_BLOCATA_DUPA = timedelta(minutes=10)

log = logging.getLogger(__name__)


class StareNepotrivita(Exception):
    """The import is not in the state this step starts from."""

    def __init__(self, stare: StareImport) -> None:
        super().__init__(f"importul este în starea „{stare}”")
        self.stare = stare


class ImportNepregatit(Exception):
    """The import cannot become `pregatit` yet; the message says what is missing."""


def _randuri(n: int) -> str:
    """Romanian numeral agreement: 1 rând, 2 rânduri, 20 de rânduri."""
    if n == 1:
        return "1 rând"
    rest = n % 100
    return f"{n} {'de ' if rest == 0 or rest >= 20 else ''}rânduri"


class SumarRanduri(NamedTuple):
    randuri: int = 0
    # Rows, not problems: a row with a blocking problem counts once, under blocante.
    blocante: int = 0
    avertismente: int = 0
    # Decided by the matcher, still waiting for a person, and left out of the results.
    automate: int = 0
    nedecise: int = 0
    excluse: int = 0


def sumar_randuri(sesiune: Session, id_importuri: list[uuid.UUID]) -> dict[uuid.UUID, SumarRanduri]:
    """Row and problem counts for many imports in one grouped query; absent ids have no rows."""
    if not id_importuri:
        return {}
    blocant = RandImport.probleme.contains([{"blocant": True}])
    cu_probleme = func.jsonb_array_length(RandImport.probleme) > 0
    randuri = sesiune.execute(
        select(
            RandImport.import_id,
            func.count(),
            func.count().filter(blocant),
            func.count().filter(and_(cu_probleme, not_(blocant))),
            func.count().filter(and_(RandImport.decis_la.isnot(None), RandImport.decis_de.is_(None))),
            func.count().filter(RandImport.decizie.is_(None)),
            func.count().filter(RandImport.decizie == DecizieRand.EXCLUS),
        )
        .where(RandImport.import_id.in_(id_importuri))
        .group_by(RandImport.import_id)
    )
    return {id_import: SumarRanduri(*valori) for id_import, *valori in randuri}


def numara_probleme(sesiune: Session, id_import: uuid.UUID) -> tuple[int, int]:
    """(rows with a blocking problem, rows with advisories only) for one import."""
    sumar = sumar_randuri(sesiune, [id_import]).get(id_import, SumarRanduri())
    return sumar.blocante, sumar.avertismente


def marcheaza_pregatit(sesiune: Session, id_import: uuid.UUID, *, actor: Utilizator) -> Import:
    """revizuire → pregatit: zero blocking problems and every row decided. The caller commits."""
    importul = _blocheaza(sesiune, id_import)
    if importul.stare is not StareImport.REVIZUIRE:
        raise ImportNepregatit(f"importul este în starea „{importul.stare}”, nu în revizuire")

    blocante, _ = numara_probleme(sesiune, id_import)
    nedecise = sesiune.scalar(
        select(func.count()).where(RandImport.import_id == id_import, RandImport.decizie.is_(None))
    ) or 0
    motive = []
    if blocante:
        motive.append(f"{_randuri(blocante)} cu probleme blocante")
    if nedecise:
        motive.append(f"{_randuri(nedecise)} fără decizie")
    if motive:
        raise ImportNepregatit("; ".join(motive))

    importul.stare = StareImport.PREGATIT
    sesiune.flush()
    aliasuri_noi = _invata_aliasurile(sesiune, importul)
    scrie_audit(
        sesiune, "import_pregatit", ENTITATE, str(importul.id), {"aliasuri_noi": aliasuri_noi}, actor=actor
    )
    return importul


def _invata_aliasurile(sesiune: Session, importul: Import) -> int:
    """Each decided raw name becomes an alias, so the next report spelling it the same matches alone.

    Written only now, when decisions are final, so a changed mind leaves no wrong alias behind.
    """
    perechi = sesiune.execute(
        select(RandImport.institutie_id, RandImport.denumire_bruta)
        .where(
            RandImport.import_id == importul.id,
            RandImport.decizie.in_([DecizieRand.EXISTENTA, DecizieRand.NOUA]),
        )
        .distinct()
    ).all()
    if not perechi:
        return 0
    rezultat = sesiune.execute(
        insert(Alias)
        .values([{"institutie_id": i, "text_brut": t, "import_id": importul.id} for i, t in perechi])
        .on_conflict_do_nothing(index_elements=["institutie_id", "text_brut"])
    )
    return rezultat.rowcount


class DocumentExistent(Exception):
    """The same bytes were uploaded before; carries the import they belong to."""

    def __init__(self, import_existent: Import) -> None:
        super().__init__("documentul a fost deja încărcat")
        self.import_existent = import_existent


def _import_existent(sesiune: Session, amprenta: bytes) -> Import | None:
    return sesiune.scalar(
        select(Import)
        .join(Document, Import.document_id == Document.id)
        .where(Document.sha256 == amprenta)
        .order_by(Import.creat_la)
        .limit(1)
    )


def creeaza_import(
    sesiune: Session,
    document: DocumentStocat,
    *,
    nume_fisier: str,
    sesiune_an: int,
    url_sursa: str,
    descarcat_la: date,
    actor: Utilizator,
) -> Import:
    existent = _import_existent(sesiune, document.amprenta)
    if existent is not None:
        raise DocumentExistent(existent)

    stocat = Document(
        nume_fisier=nume_fisier,
        sha256=document.amprenta,
        dimensiune=document.octeti,
        # Relative to DIRECTOR_DOCUMENTE, so the directory can move without touching the rows.
        cale_stocare=document.cale.name,
        url_sursa=url_sursa,
        descarcat_la=descarcat_la,
        incarcat_de=actor.id,
    )
    try:
        with sesiune.begin_nested():
            sesiune.add(stocat)
    except IntegrityError:
        # Another upload of the same bytes committed between our lookup and this insert.
        existent = _import_existent(sesiune, document.amprenta)
        if existent is None:
            raise
        raise DocumentExistent(existent) from None

    importul = Import(
        document_id=stocat.id, sesiune_an=sesiune_an, stare=StareImport.INCARCAT, creat_de=actor.id
    )
    sesiune.add(importul)
    sesiune.flush()

    scrie_audit(
        sesiune,
        "import_creat",
        ENTITATE,
        str(importul.id),
        {"sha256": document.amprenta.hex(), "nume_fisier": nume_fisier, "sesiune_an": sesiune_an},
        actor=actor,
    )
    return importul


def _blocheaza(sesiune: Session, id_import: uuid.UUID) -> Import:
    importul = sesiune.get(Import, id_import, with_for_update=True, populate_existing=True)
    if importul is None:
        raise LookupError(f"importul {id_import} nu există")
    return importul


def _creator(sesiune: Session, importul: Import) -> Utilizator:
    # The background work acts on behalf of whoever uploaded the report.
    return sesiune.get_one(Utilizator, importul.creat_de)


def reia_extragerea(sesiune: Session, id_import: uuid.UUID, *, actor: Utilizator) -> Import:
    """Put an import whose extraction never finished back to `incarcat`. The caller commits.

    Allowed from `incarcat` (the background task never ran), from `eroare`, and from an
    `extragere` older than EXTRAGERE_BLOCATA_DUPA (the process died mid-way).
    """
    importul = _blocheaza(sesiune, id_import)
    blocata = importul.stare is StareImport.EXTRAGERE and (
        importul.actualizat_la < datetime.now(UTC) - EXTRAGERE_BLOCATA_DUPA
    )
    if importul.stare not in (StareImport.INCARCAT, StareImport.EROARE) and not blocata:
        raise StareNepotrivita(importul.stare)

    sesiune.execute(delete(RandImport).where(RandImport.import_id == importul.id))
    anterioara = importul.stare
    importul.stare = StareImport.INCARCAT
    importul.mesaj_eroare = None
    sesiune.flush()
    scrie_audit(
        sesiune, "extragere_reluata", ENTITATE, str(importul.id), {"din_starea": str(anterioara)}, actor=actor
    )
    return importul


def porneste_extragerea(sesiune: Session, id_import: uuid.UUID) -> Import:
    """incarcat → extragere. The caller commits, so the state is visible while the work runs."""
    importul = _blocheaza(sesiune, id_import)
    if importul.stare is not StareImport.INCARCAT:
        raise StareNepotrivita(importul.stare)

    importul.stare = StareImport.EXTRAGERE
    sesiune.flush()
    scrie_audit(sesiune, "extragere_pornita", ENTITATE, str(importul.id), actor=_creator(sesiune, importul))
    return importul


def _esueaza(sesiune: Session, importul: Import, mesaj: str) -> None:
    importul.stare = StareImport.EROARE
    importul.mesaj_eroare = mesaj
    sesiune.flush()
    scrie_audit(
        sesiune, "extragere_esuata", ENTITATE, str(importul.id), {"mesaj": mesaj}, actor=_creator(sesiune, importul)
    )


def _valoare(numar: float | None) -> Decimal | None:
    # Through str: the float 7.35 is not exactly 7.35, its printed form is.
    return None if numar is None else Decimal(str(numar))


def _rand(importul: Import, pozitie: int, extras: RandExtras, registru: RegistruDb) -> RandImport:
    p = registru.propune(extras.denumire, extras.localitate)
    # A sure match is decided by the machine: decis_de stays empty, the operator can still change it.
    decis = p.institutie_id is not None
    return RandImport(
        import_id=importul.id,
        pagina=extras.pagina,
        pozitie=pozitie,
        raion=extras.raion,
        localitate=extras.localitate,
        denumire_bruta=extras.denumire,
        cheie=normalizeaza(extras.denumire, extras.localitate).cheie,
        propunere=p.propunere,
        scor=p.scor,
        motiv_potrivire=p.motiv,
        sugestii=p.sugestii,
        decizie=DecizieRand.EXISTENTA if decis else None,
        institutie_id=p.institutie_id,
        decis_la=datetime.now(UTC) if decis else None,
        probleme=[p.ca_json() for p in valideaza_rand(extras)],
        **{camp: _valoare(getattr(extras, camp)) for camp in CAMPURI_NUMERICE},
    )


def extrage_import(sesiune: Session, id_import: uuid.UUID, *, director: Path) -> Import:
    """Read the stored report into rows: incarcat → extragere → revizuire | eroare.

    Commits twice: once on entering `extragere`, so a crash mid-way leaves the import visibly
    stuck there, and once at the end. A report that cannot be read becomes `eroare` with a
    message for the operator; it never escapes as an exception.
    """
    porneste_extragerea(sesiune, id_import)
    sesiune.commit()

    try:
        importul = _proceseaza(sesiune, id_import, director)
    except Exception:
        # A bug of ours, not the document's: the import must not stay in `extragere` forever,
        # and the error must still reach the server log.
        sesiune.rollback()
        _esueaza(
            sesiune,
            _blocheaza(sesiune, id_import),
            "eroare internă la extragere; detaliile sunt în jurnalul serverului",
        )
        sesiune.commit()
        raise

    sesiune.commit()
    return importul


def _proceseaza(sesiune: Session, id_import: uuid.UUID, director: Path) -> Import:
    importul = _blocheaza(sesiune, id_import)
    document = sesiune.get_one(Document, importul.document_id)
    try:
        extrase = extrage(director / document.cale_stocare, max_pagini=MAX_PAGINI)
    except RaportPreaLung as eroare:
        _esueaza(sesiune, importul, f"raportul are peste {MAX_PAGINI} de pagini, limita acceptată")
    except Exception as eroare:  # noqa: BLE001 — recorded on the import, and logged in case it is our bug
        log.exception("reading the report of import %s failed", importul.id)
        _esueaza(sesiune, importul, f"documentul nu a putut fi citit ca PDF ({type(eroare).__name__})")
    else:
        if not extrase:
            _esueaza(sesiune, importul, "nu am găsit niciun tabel de rezultate în document")
        else:
            _scrie_randuri(sesiune, importul, extrase)
    return importul


def _scrie_randuri(sesiune: Session, importul: Import, extrase: list[RandExtras]) -> None:
    try:
        with sesiune.begin_nested():
            registru = RegistruDb.incarca(sesiune)
            sesiune.add_all(
                _rand(importul, pozitie, extras, registru) for pozitie, extras in enumerate(extrase, start=1)
            )
    except DBAPIError as eroare:
        # The savepoint is gone and the rows with it; the import is still ours to mark.
        _esueaza(
            sesiune,
            importul,
            f"rândurile nu au putut fi salvate: o valoare depășește ce poate păstra registrul ({type(eroare.orig).__name__})",
        )
        return

    importul.stare = StareImport.REVIZUIRE
    sesiune.flush()
    scrie_audit(
        sesiune,
        "extragere_incheiata",
        ENTITATE,
        str(importul.id),
        {"randuri": len(extrase)},
        actor=_creator(sesiune, importul),
    )


def _limiteaza_memoria(memorie_mb: int) -> Callable[[], None]:
    def aplica() -> None:
        octeti = memorie_mb * 1024 * 1024
        try:
            resource.setrlimit(resource.RLIMIT_AS, (octeti, octeti))
        except (ValueError, OSError):
            pass  # macOS does not enforce RLIMIT_AS; the limit holds in the Linux container

    return aplica


def extrage_izolat(
    id_import: uuid.UUID,
    *,
    deschide_sesiune: Callable[[], AbstractContextManager[Session]],
    timp: int,
    memorie_mb: int,
    comanda: list[str] | None = None,
) -> None:
    """Extract in a child process with memory and time limits (`python -m app.extragere`).

    The child records its own outcome. If it is killed, overruns or dies before doing so, the
    import would stay in `extragere`; this marks it `eroare` instead, with the reason.
    """
    comanda = comanda or [sys.executable, "-m", "app.extragere", str(id_import)]
    try:
        rezultat = subprocess.run(
            comanda, timeout=timp, preexec_fn=_limiteaza_memoria(memorie_mb), capture_output=True, text=True
        )
        mesaj = f"procesul de extragere s-a oprit (cod {rezultat.returncode}); detaliile sunt în jurnalul serverului"
        if rezultat.returncode != 0:
            log.error("extraction of import %s exited with %s: %s", id_import, rezultat.returncode, rezultat.stderr[-2000:])
    except subprocess.TimeoutExpired:
        mesaj = f"extragerea a depășit {timp} s și a fost oprită"
        log.error("extraction of import %s overran %s s", id_import, timp)

    with deschide_sesiune() as sesiune:
        importul = _blocheaza(sesiune, id_import)
        if importul.stare in (StareImport.INCARCAT, StareImport.EXTRAGERE):
            _esueaza(sesiune, importul, mesaj)
            sesiune.commit()
