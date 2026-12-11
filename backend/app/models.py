"""Database schema. Domain names stay in Romanian, as in the rest of the project."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    LargeBinary,
    MetaData,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedColumn, mapped_column

from app.pipeline.match import Decizie as Propunere

CAMPURI_NUMERICE = (
    "candidati",
    "promovati",
    "respinsi",
    "rata_promovare",
    "media_examen",
    "media_liceu",
    "diferenta",
)
# Same vocabulary as Profil and Limba in src/lib/types.ts.
PROFILURI = ("real", "umanist", "arte", "sport")
LIMBI = ("romana", "rusa")


def _lista_sql(valori: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in valori)


class Rol(StrEnum):
    OPERATOR = "operator"
    ADMINISTRATOR = "administrator"


class StareImport(StrEnum):
    INCARCAT = "incarcat"
    EXTRAGERE = "extragere"
    EROARE = "eroare"
    REVIZUIRE = "revizuire"
    PREGATIT = "pregatit"
    PUBLICAT = "publicat"
    INLOCUIT = "inlocuit"
    RETRAS = "retras"
    ANULAT = "anulat"


class DecizieRand(StrEnum):
    EXISTENTA = "existenta"
    NOUA = "noua"
    EXCLUS = "exclus"


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {
        str: Text(),
        bytes: LargeBinary(),
        datetime: DateTime(timezone=True),
    }


# Stored as text plus a CHECK, so adding a value is a plain migration.
def _enum(tip: type[StrEnum], nume: str) -> Enum:
    return Enum(
        tip,
        name=nume,
        native_enum=False,
        length=16,
        create_constraint=True,
        values_callable=lambda membri: [m.value for m in membri],
    )


def _id_uuid() -> MappedColumn[Any]:
    return mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))


def _id_serial() -> MappedColumn[Any]:
    return mapped_column(BigInteger, Identity(), primary_key=True)


def _creat_la() -> MappedColumn[Any]:
    return mapped_column(server_default=func.now())


def _valoare() -> MappedColumn[Any]:
    return mapped_column(Numeric(10, 2))


def _json(implicit: str) -> MappedColumn[Any]:
    return mapped_column(JSONB, server_default=text(f"'{implicit}'"))


def _lista_text() -> MappedColumn[Any]:
    return mapped_column(ARRAY(Text), server_default=text("'{}'"))


class Utilizator(Base):
    __tablename__ = "utilizatori"
    __table_args__ = (
        CheckConstraint("email = lower(email) AND position('@' in email) > 1", name="email_valid"),
    )

    id: Mapped[uuid.UUID] = _id_uuid()
    email: Mapped[str] = mapped_column(unique=True)
    nume: Mapped[str]
    parola_hash: Mapped[str]
    rol: Mapped[Rol] = mapped_column(_enum(Rol, "rol"))
    activ: Mapped[bool] = mapped_column(server_default=text("true"))
    esecuri_autentificare: Mapped[int] = mapped_column(server_default=text("0"))
    blocat_pana_la: Mapped[datetime | None]
    creat_la: Mapped[datetime] = _creat_la()


class SesiuneAutentificare(Base):
    __tablename__ = "sesiuni_autentificare"
    __table_args__ = (
        CheckConstraint("length(token_hash) = 32", name="token_sha256"),
        CheckConstraint("expira_la > creat_la", name="expira_dupa_creare"),
    )

    token_hash: Mapped[bytes] = mapped_column(primary_key=True)
    utilizator_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("utilizatori.id", ondelete="CASCADE"), index=True
    )
    creat_la: Mapped[datetime] = _creat_la()
    expira_la: Mapped[datetime] = mapped_column(index=True)


class Institutie(Base):
    __tablename__ = "institutii"
    __table_args__ = (
        UniqueConstraint("localitate_cheie", "cheie"),
        CheckConstraint("id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="id_slug"),
        CheckConstraint("cheie <> ''", name="cheie_nevida"),
        CheckConstraint(f"profiluri <@ ARRAY[{_lista_sql(PROFILURI)}]::text[]", name="profiluri_cunoscute"),
        CheckConstraint(f"limbi <@ ARRAY[{_lista_sql(LIMBI)}]::text[]", name="limbi_cunoscute"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    cheie: Mapped[str]
    denumire: Mapped[str]
    raion: Mapped[str]
    localitate: Mapped[str]
    localitate_cheie: Mapped[str]
    tip: Mapped[str | None]
    profiluri: Mapped[list[str]] = _lista_text()
    limbi: Mapped[list[str]] = _lista_text()
    creat_la: Mapped[datetime] = _creat_la()
    actualizat_la: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Document(Base):
    __tablename__ = "documente"
    __table_args__ = (
        CheckConstraint("length(sha256) = 32", name="sha256_lungime"),
        CheckConstraint("dimensiune > 0", name="dimensiune_pozitiva"),
        CheckConstraint("url_sursa ~ '^https?://'", name="url_http"),
    )

    id: Mapped[uuid.UUID] = _id_uuid()
    nume_fisier: Mapped[str]
    sha256: Mapped[bytes] = mapped_column(unique=True)
    dimensiune: Mapped[int] = mapped_column(BigInteger)
    cale_stocare: Mapped[str]
    url_sursa: Mapped[str]
    descarcat_la: Mapped[date]
    incarcat_de: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilizatori.id"))
    incarcat_la: Mapped[datetime] = _creat_la()


class Import(Base):
    __tablename__ = "importuri"
    __table_args__ = (
        CheckConstraint("sesiune_an BETWEEN 2000 AND 2100", name="sesiune_an_plauzibil"),
        CheckConstraint("stare <> 'eroare' OR mesaj_eroare IS NOT NULL", name="eroare_cu_mesaj"),
        # At most one published import per exam session; replaced ones stay for history.
        Index(
            "ux_importuri_publicat_pe_sesiune",
            "sesiune_an",
            unique=True,
            postgresql_where=text("stare = 'publicat'"),
        ),
    )

    id: Mapped[uuid.UUID] = _id_uuid()
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documente.id"), index=True)
    sesiune_an: Mapped[int]
    stare: Mapped[StareImport] = mapped_column(_enum(StareImport, "stare_import"))
    mesaj_eroare: Mapped[str | None]
    creat_de: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilizatori.id"))
    creat_la: Mapped[datetime] = _creat_la()
    actualizat_la: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Alias(Base):
    __tablename__ = "aliasuri"
    __table_args__ = (UniqueConstraint("institutie_id", "text_brut"),)

    id: Mapped[int] = _id_serial()
    institutie_id: Mapped[str] = mapped_column(ForeignKey("institutii.id"))
    text_brut: Mapped[str]
    import_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("importuri.id"))
    creat_la: Mapped[datetime] = _creat_la()


class RandImport(Base):
    """One row read from a report: raw values, the machine's proposal and the human decision."""

    __tablename__ = "randuri_import"
    __table_args__ = (
        UniqueConstraint("import_id", "pozitie"),
        CheckConstraint(
            "decizie IS NULL OR decizie = 'exclus' OR institutie_id IS NOT NULL",
            name="decizie_cu_institutie",
        ),
        CheckConstraint(
            "decizie IS DISTINCT FROM 'exclus' OR motiv_decizie IS NOT NULL",
            name="excludere_motivata",
        ),
        CheckConstraint("(decizie IS NULL) = (decis_la IS NULL)", name="decizie_datata"),
    )

    id: Mapped[int] = _id_serial()
    import_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("importuri.id", ondelete="CASCADE"))
    pagina: Mapped[int]
    pozitie: Mapped[int]
    raion: Mapped[str]
    localitate: Mapped[str]
    denumire_bruta: Mapped[str]
    cheie: Mapped[str]
    candidati: Mapped[Decimal | None] = _valoare()
    promovati: Mapped[Decimal | None] = _valoare()
    respinsi: Mapped[Decimal | None] = _valoare()
    rata_promovare: Mapped[Decimal | None] = _valoare()
    media_examen: Mapped[Decimal | None] = _valoare()
    media_liceu: Mapped[Decimal | None] = _valoare()
    diferenta: Mapped[Decimal | None] = _valoare()
    probleme: Mapped[list[dict[str, Any]]] = _json("[]")
    propunere: Mapped[Propunere] = mapped_column(_enum(Propunere, "propunere"))
    scor: Mapped[float | None]
    motiv_potrivire: Mapped[str | None]
    sugestii: Mapped[list[dict[str, Any]]] = _json("[]")
    decizie: Mapped[DecizieRand | None] = mapped_column(_enum(DecizieRand, "decizie_rand"))
    institutie_id: Mapped[str | None] = mapped_column(ForeignKey("institutii.id"), index=True)
    motiv_decizie: Mapped[str | None]
    decis_de: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("utilizatori.id"))
    decis_la: Mapped[datetime | None]


class Corectie(Base):
    __tablename__ = "corectii"
    __table_args__ = (
        CheckConstraint(f"camp IN ({_lista_sql(CAMPURI_NUMERICE)})", name="camp_numeric"),
        CheckConstraint("btrim(motiv) <> ''", name="motiv_nevid"),
    )

    id: Mapped[int] = _id_serial()
    rand_id: Mapped[int] = mapped_column(ForeignKey("randuri_import.id", ondelete="CASCADE"), index=True)
    camp: Mapped[str]
    valoare_originala: Mapped[Decimal | None] = _valoare()
    valoare_noua: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    motiv: Mapped[str]
    autor: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilizatori.id"))
    creat_la: Mapped[datetime] = _creat_la()


class Publicare(Base):
    __tablename__ = "publicari"
    __table_args__ = (CheckConstraint("length(sha256_snapshot) = 32", name="sha256_lungime"),)

    versiune: Mapped[int] = mapped_column(Identity(), primary_key=True)
    # What this version put live, and what it took down: retraction restores both.
    import_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("importuri.id"))
    import_inlocuit_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("importuri.id"))
    creat_de: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilizatori.id"))
    creat_la: Mapped[datetime] = _creat_la()
    sha256_snapshot: Mapped[bytes]
    nota: Mapped[str | None]
    retrasa: Mapped[bool] = mapped_column(server_default=text("false"))


class InregistrareAudit(Base):
    __tablename__ = "jurnal_audit"

    id: Mapped[int] = _id_serial()
    utilizator_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("utilizatori.id"))
    actiune: Mapped[str]
    entitate: Mapped[str]
    entitate_id: Mapped[str | None]
    detalii: Mapped[dict[str, Any]] = _json("{}")
    creat_la: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
