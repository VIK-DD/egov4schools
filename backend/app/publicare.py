"""Publishing: approved results become a versioned set of JSON files the public site reads.

The database is the only source; demo data never mixes in. Each version is written to its own
directory under a temporary name and renamed into place; `curent` is a symlink switched with
os.replace, so the web server always sees one complete version.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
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
    Publicare,
    RandImport,
    StareImport,
    Utilizator,
)
from app.statistici import Rezultat, diferenta_nationala, evolutie, pozitie, rotunjeste, statistici_sesiune

ENTITATE = "publicare"
FISIERE = ("licee.json", "statistici.json", "aliasuri.json", "corectii.json")
# Publications and retractions run one at a time, so each snapshot sees every published import.
_LACAT_PUBLICARE = 0x65676F76  # "egov"
NOTA = (
    "Date din rapoartele ANCE pe instituții, publicate după verificare umană. "
    "Media BAC nu măsoară predarea: depinde și de elevii admiși. O sesiune nu e o tendință."
)


class NimicDeRetras(Exception):
    """No active publication left to retract."""


class PublicareInvalida(ValueError):
    """The request cannot be carried out; the message tells the administrator why."""


def _serializeaza(obiect: Any) -> bytes:
    return (json.dumps(obiect, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def amprenta(fisiere: dict[str, bytes]) -> bytes:
    h = hashlib.sha256()
    for nume in FISIERE:
        h.update(nume.encode() + b"\0" + fisiere[nume])
    return h.digest()


def _combina(rezultate: list[Rezultat]) -> Rezultat:
    """Two rows decided to one institution in one session (e.g. a branch listed apart): one result."""
    if len(rezultate) == 1:
        return rezultate[0]
    total = sum((r.candidati for r in rezultate), Decimal(0))

    def medie(camp: str) -> Decimal | None:
        perechi = [(getattr(r, camp), r.candidati) for r in rezultate]
        if any(v is None for v, _ in perechi) or not total:
            return None
        return sum((v * c for v, c in perechi), Decimal(0)) / total

    primul = rezultate[0]
    return Rezultat(
        institutie_id=primul.institutie_id,
        an=primul.an,
        raion=primul.raion,
        candidati=total,
        promovati=sum((r.promovati for r in rezultate), Decimal(0)),
        respinsi=sum((r.respinsi for r in rezultate), Decimal(0)),
        media_examen=medie("media_examen"),
        media_liceu=medie("media_liceu"),
    )


def _rezultate(sesiune: Session, id_importuri: list[uuid.UUID]) -> tuple[list[Rezultat], list[dict[str, Any]]]:
    randuri = sesiune.execute(
        select(RandImport, Import.sesiune_an)
        .join(Import, RandImport.import_id == Import.id)
        .where(
            RandImport.import_id.in_(id_importuri),
            RandImport.decizie.in_([DecizieRand.EXISTENTA, DecizieRand.NOUA]),
        )
        .order_by(RandImport.import_id, RandImport.pozitie)
    ).all()
    corectii: dict[int, list[Corectie]] = defaultdict(list)
    for c in sesiune.scalars(
        select(Corectie).where(Corectie.rand_id.in_([r.id for r, _ in randuri])).order_by(Corectie.id)
    ):
        corectii[c.rand_id].append(c)

    institutii = {i.id: i for i in sesiune.scalars(select(Institutie).where(Institutie.id.in_({r.institutie_id for r, _ in randuri})))}
    grupe: dict[tuple[str, int], list[Rezultat]] = defaultdict(list)
    dezvaluite = []
    for rand, an in randuri:
        valori = {camp: getattr(rand, camp) for camp in CAMPURI_NUMERICE}
        for c in corectii[rand.id]:
            valori[c.camp] = c.valoare_noua
            dezvaluite.append({
                "institutie_id": rand.institutie_id, "an": an, "camp": c.camp,
                "valoare_originala": rotunjeste(c.valoare_originala), "valoare_noua": rotunjeste(c.valoare_noua),
                "motiv": c.motiv, "data": c.creat_la.date().isoformat(),
            })
        grupe[(rand.institutie_id, an)].append(
            Rezultat(
                institutie_id=rand.institutie_id,
                an=an,
                raion=institutii[rand.institutie_id].raion,
                candidati=valori["candidati"],
                promovati=valori["promovati"],
                respinsi=valori["respinsi"],
                media_examen=valori["media_examen"],
                media_liceu=valori["media_liceu"],
            )
        )
    return [_combina(g) for g in grupe.values()], dezvaluite


def construieste_snapshot(
    sesiune: Session, *, versiune: int, generat_la: datetime, id_importuri: list[uuid.UUID]
) -> dict[str, bytes]:
    rezultate, corectii = _rezultate(sesiune, id_importuri)
    pe_an: dict[int, list[Rezultat]] = defaultdict(list)
    pe_institutie: dict[str, list[Rezultat]] = defaultdict(list)
    for r in rezultate:
        pe_an[r.an].append(r)
        pe_institutie[r.institutie_id].append(r)

    institutii = {i.id: i for i in sesiune.scalars(select(Institutie).where(Institutie.id.in_(pe_institutie)))}
    licee, fara_medie = [], []
    for id_, ale_ei in sorted(pe_institutie.items()):
        sesiuni = []
        for r in sorted(ale_ei, key=lambda r: r.an):
            # The public schema needs an exam average; ANCE leaves it empty when nobody passed.
            if r.media_examen is None:
                fara_medie.append({"institutie_id": id_, "an": r.an})
                continue
            sesiuni.append({
                "an": r.an,
                "candidati": int(r.candidati),
                "promovati": int(r.promovati),
                "respinsi": int(r.respinsi),
                "rataPromovare": rotunjeste(r.promovati / r.candidati * 100) if r.candidati else 0.0,
                "mediaExamen": rotunjeste(r.media_examen),
                "mediaLiceu": rotunjeste(r.media_liceu),
                "diferenta": rotunjeste(r.diferenta),
            })
        if sesiuni:
            inst = institutii[id_]
            licee.append({
                "id": inst.id, "denumire": inst.denumire, "raion": inst.raion, "localitate": inst.localitate,
                "profiluri": list(inst.profiluri), "limbi": list(inst.limbi), "sesiuni": sesiuni,
            })

    pe_sesiuni = {an: statistici_sesiune(grup) for an, grup in pe_an.items()}
    pozitii = {}
    for an, grup in pe_an.items():
        nationala = diferenta_nationala(grup)
        pozitii[str(an)] = {
            r.institutie_id: {"diferenta": rotunjeste(r.diferenta), "pozitie": pozitie(r.diferenta, nationala)}
            for r in grup
            if r.diferenta is not None
        }

    aliasuri = sesiune.execute(
        select(Alias.institutie_id, Alias.text_brut)
        .where(Alias.institutie_id.in_([l["id"] for l in licee]))
        .order_by(Alias.institutie_id, Alias.text_brut)
    ).all()
    generat = generat_la.isoformat()
    return {
        "licee.json": _serializeaza({
            "provenienta": "ance", "versiune": versiune, "generatLa": generat,
            "sesiuni": sorted(pe_an), "note": NOTA, "licee": licee,
        }),
        "statistici.json": _serializeaza({
            "versiune": versiune, "generatLa": generat,
            "sesiuni": {str(an): s for an, s in pe_sesiuni.items()},
            "evolutie": evolutie(pe_sesiuni), "pozitii": pozitii, "fara_medie_examen": fara_medie,
        }),
        "aliasuri.json": _serializeaza([{"institutie_id": i, "text_brut": t} for i, t in aliasuri]),
        "corectii.json": _serializeaza(sorted(corectii, key=lambda c: (c["institutie_id"], c["an"], c["camp"]))),
    }


def scrie_versiune(director: Path, versiune: int, fisiere: dict[str, bytes]) -> Path:
    """Write the whole version under a temporary name, then rename it into place."""
    versiuni = director / "versiuni"
    versiuni.mkdir(parents=True, exist_ok=True)
    temporar = Path(tempfile.mkdtemp(prefix=f".v{versiune}-", dir=versiuni))
    temporar.chmod(0o755)  # mkdtemp is private; the web server must read it
    for nume, continut in fisiere.items():
        (temporar / nume).write_bytes(continut)
    tinta = versiuni / f"v{versiune}"
    os.rename(temporar, tinta)
    return tinta


def activeaza(director: Path, versiune: int | None) -> None:
    """Point `curent` at a version, atomically; with no version left, take the data down."""
    curent = director / "curent"
    if versiune is None:
        curent.unlink(missing_ok=True)
        return
    temporar = director / f".curent-{uuid.uuid4().hex}"
    os.symlink(Path("versiuni") / f"v{versiune}", temporar)
    os.replace(temporar, curent)


def ultima_versiune_activa(sesiune: Session) -> int | None:
    return sesiune.scalar(select(func.max(Publicare.versiune)).where(Publicare.retrasa.is_(False)))


def _serializeaza_publicarile(sesiune: Session) -> None:
    sesiune.execute(select(func.pg_advisory_xact_lock(_LACAT_PUBLICARE)))


def publica(
    sesiune: Session, id_import: uuid.UUID, *, actor: Utilizator, director: Path, nota: str | None = None
) -> Publicare:
    """pregatit → publicat, and write the new version. The caller commits, then calls `activeaza`."""
    id_actor = actor.id
    _serializeaza_publicarile(sesiune)
    importul = _blocheaza(sesiune, id_import)
    if importul.stare is not StareImport.PREGATIT:
        raise StareNepotrivita(importul.stare)

    anterior = sesiune.scalar(
        select(Import)
        .where(Import.sesiune_an == importul.sesiune_an, Import.stare == StareImport.PUBLICAT)
        .with_for_update()
    )
    if anterior is not None:
        anterior.stare = StareImport.INLOCUIT
        sesiune.flush()  # before the new one: one published import per session, enforced by an index
    importul.stare = StareImport.PUBLICAT
    pub = Publicare(
        import_id=importul.id,
        import_inlocuit_id=anterior.id if anterior else None,
        creat_de=id_actor,
        sha256_snapshot=bytes(32),
        nota=(nota or "").strip() or None,
    )
    sesiune.add(pub)
    sesiune.flush()

    publicate = list(sesiune.scalars(select(Import.id).where(Import.stare == StareImport.PUBLICAT)))
    fisiere = construieste_snapshot(sesiune, versiune=pub.versiune, generat_la=datetime.now(UTC), id_importuri=publicate)
    pub.sha256_snapshot = amprenta(fisiere)
    sesiune.flush()
    scrie_versiune(director, pub.versiune, fisiere)
    scrie_audit(
        sesiune,
        "publicare",
        ENTITATE,
        str(pub.versiune),
        {
            "import_id": str(importul.id),
            "sesiune_an": importul.sesiune_an,
            "import_inlocuit_id": str(anterior.id) if anterior else None,
            "sha256": pub.sha256_snapshot.hex(),
        },
        actor=actor,
    )
    return pub


def retrage(sesiune: Session, *, actor: Utilizator, motiv: str) -> Publicare:
    """Retract the latest active version: its import → retras, the one it replaced → publicat again.

    The caller commits, then calls `activeaza` with the latest active version left.
    """
    motiv = motiv.strip()
    if not motiv:
        raise PublicareInvalida("retragerea cere un motiv")
    _serializeaza_publicarile(sesiune)
    pub = sesiune.scalar(
        select(Publicare).where(Publicare.retrasa.is_(False)).order_by(Publicare.versiune.desc()).limit(1).with_for_update()
    )
    if pub is None:
        raise NimicDeRetras

    importul = _blocheaza(sesiune, pub.import_id)
    if importul.stare is StareImport.PUBLICAT:
        importul.stare = StareImport.RETRAS
        sesiune.flush()
    restaurat = None
    if pub.import_inlocuit_id is not None:
        inlocuit = _blocheaza(sesiune, pub.import_inlocuit_id)
        if inlocuit.stare is StareImport.INLOCUIT:
            inlocuit.stare = StareImport.PUBLICAT
            restaurat = str(inlocuit.id)
    pub.retrasa = True
    sesiune.flush()
    scrie_audit(
        sesiune,
        "publicare_retrasa",
        ENTITATE,
        str(pub.versiune),
        {"motiv": motiv, "import_id": str(importul.id), "import_restaurat_id": restaurat},
        actor=actor,
    )
    return pub
