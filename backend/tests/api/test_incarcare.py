"""Uploading a report: what is accepted, where the file lands, and what a duplicate gets back."""
import hashlib
import io
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app import importuri, stocare
from app.importuri import DocumentExistent, creeaza_import
from app.models import Document, Import, InregistrareAudit
from app.stocare import DocumentPreaMare, NuEstePdf, stocheaza_document

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
METADATE = {
    "sesiune_an": "2025",
    "url_sursa": "https://ance.gov.md/sites/default/files/licee_an_curent_2025.pdf",
    "descarcat_la": "2026-11-10",
}
PROBLEMA = "application/problem+json"


def incarca(client, continut: bytes = PDF, nume: str = "raport.pdf", **metadate):
    return client.post(
        "/api/importuri",
        files={"fisier": (nume, continut, "application/pdf")},
        data=METADATE | metadate,
    )


def fisiere(director) -> list[str]:
    return sorted(p.name for p in director.iterdir()) if director.exists() else []


@pytest.fixture
def director(aplicatie):
    return aplicatie.state.setari.director_documente


# --- storage -----------------------------------------------------------------


def test_storage_names_the_file_after_its_hash_and_reports_size(tmp_path):
    stocat = stocheaza_document(io.BytesIO(PDF), director=tmp_path)

    assert stocat.amprenta == hashlib.sha256(PDF).digest()
    assert stocat.octeti == len(PDF)
    assert stocat.cale == tmp_path / f"{hashlib.sha256(PDF).hexdigest()}.pdf"
    assert stocat.cale.read_bytes() == PDF


def test_storage_refuses_what_does_not_start_like_a_pdf_and_leaves_nothing_behind(tmp_path):
    with pytest.raises(NuEstePdf):
        stocheaza_document(io.BytesIO(b"doar text, redenumit .pdf"), director=tmp_path)

    assert fisiere(tmp_path) == []


def test_storage_stops_reading_past_the_limit_and_leaves_nothing_behind(tmp_path, monkeypatch):
    monkeypatch.setattr(stocare, "LIMITA_OCTETI", 64)
    flux = io.BytesIO(PDF + b"x" * 1000)

    with pytest.raises(DocumentPreaMare):
        stocheaza_document(flux, director=tmp_path)

    assert fisiere(tmp_path) == []
    # It gave up early instead of pulling the whole stream in.
    assert flux.tell() < len(flux.getvalue())


def test_storing_the_same_bytes_twice_keeps_one_file(tmp_path):
    prima = stocheaza_document(io.BytesIO(PDF), director=tmp_path)
    a_doua = stocheaza_document(io.BytesIO(PDF), director=tmp_path)

    assert prima == a_doua
    assert len(fisiere(tmp_path)) == 1


# --- the route ---------------------------------------------------------------


def test_a_pdf_with_its_metadata_creates_an_import(operator_autentificat, cont, sesiune):
    raspuns = incarca(operator_autentificat)

    assert raspuns.status_code == 201, raspuns.text
    corp = raspuns.json()
    assert corp["stare"] == "incarcat"
    assert corp["sesiune_an"] == 2025
    assert corp["document"]["nume_fisier"] == "raport.pdf"
    assert corp["document"]["sha256"] == hashlib.sha256(PDF).hexdigest()

    salvat = sesiune.scalar(select(Import))
    assert str(salvat.id) == corp["id"]
    # Its state has moved on by now: extraction runs right after the response (test_extragere).
    assert salvat.creat_de == cont.id


def test_a_very_long_file_name_is_shortened_and_a_blank_one_gets_a_default(operator_autentificat):
    lung = incarca(operator_autentificat, nume="r" * 400 + ".pdf")
    assert len(lung.json()["document"]["nume_fisier"]) == 255

    gol = incarca(operator_autentificat, continut=PDF + b"%alt\n", nume="   ")
    assert gol.json()["document"]["nume_fisier"] == "document.pdf"


def test_the_file_lands_in_the_documents_directory_named_after_its_hash(operator_autentificat, director, sesiune):
    incarca(operator_autentificat)

    nume = f"{hashlib.sha256(PDF).hexdigest()}.pdf"
    assert fisiere(director) == [nume]
    assert sesiune.scalar(select(Document)).cale_stocare == nume


def test_a_text_file_renamed_pdf_is_refused_with_415(operator_autentificat, director, sesiune):
    raspuns = incarca(operator_autentificat, continut=b"doar text", nume="raport.pdf")

    assert raspuns.status_code == 415
    assert raspuns.headers["content-type"].startswith(PROBLEMA)
    assert fisiere(director) == []
    assert sesiune.scalar(select(Import)) is None


def test_a_file_over_the_limit_is_refused_with_413_and_nothing_is_written(
    operator_autentificat, director, sesiune, monkeypatch
):
    monkeypatch.setattr(stocare, "LIMITA_OCTETI", 64)

    raspuns = incarca(operator_autentificat, continut=PDF + b"x" * 1000)

    assert raspuns.status_code == 413
    assert raspuns.headers["content-type"].startswith(PROBLEMA)
    assert fisiere(director) == []
    assert sesiune.scalar(select(Import)) is None


def test_the_same_file_again_answers_409_pointing_at_the_existing_import(operator_autentificat, director):
    primul = incarca(operator_autentificat).json()

    al_doilea = incarca(operator_autentificat, nume="alt-nume.pdf")

    assert al_doilea.status_code == 409
    assert al_doilea.headers["content-type"].startswith(PROBLEMA)
    assert al_doilea.json()["import_id"] == primul["id"]
    assert len(fisiere(director)) == 1


@pytest.mark.parametrize("lipsa", ["sesiune_an", "url_sursa", "descarcat_la"])
def test_missing_metadata_is_refused_with_422(operator_autentificat, director, lipsa):
    metadate = {k: v for k, v in METADATE.items() if k != lipsa}

    raspuns = operator_autentificat.post(
        "/api/importuri", files={"fisier": ("raport.pdf", PDF, "application/pdf")}, data=metadate
    )

    assert raspuns.status_code == 422
    assert raspuns.headers["content-type"].startswith(PROBLEMA)
    assert fisiere(director) == []


@pytest.mark.parametrize(
    "camp, valoare",
    [("sesiune_an", "1999"), ("url_sursa", "ftp://ance.gov.md/raport.pdf"), ("descarcat_la", "2999-01-01"),
     ("url_sursa", "https://"), ("url_sursa", "https://ance.gov.md/raport 2025.pdf"),
     ("url_sursa", "https://ance.gov.md/" + "a" * 2000)],
)
def test_implausible_metadata_is_refused_with_422(operator_autentificat, director, camp, valoare):
    raspuns = incarca(operator_autentificat, **{camp: valoare})

    assert raspuns.status_code == 422
    assert fisiere(director) == []


def test_a_report_downloaded_before_its_session_year_is_refused(operator_autentificat, director):
    raspuns = incarca(operator_autentificat, sesiune_an="2026", descarcat_la="2025-12-31")

    assert raspuns.status_code == 422
    assert "2026" in raspuns.json()["detail"]
    assert fisiere(director) == []


def test_a_download_dated_tomorrow_is_accepted_for_operators_ahead_of_the_server_clock(operator_autentificat):
    maine = (date.today() + timedelta(days=1)).isoformat()

    assert incarca(operator_autentificat, descarcat_la=maine).status_code == 201


def test_a_download_dated_two_days_ahead_is_refused(operator_autentificat):
    poimaine = (date.today() + timedelta(days=2)).isoformat()

    assert incarca(operator_autentificat, descarcat_la=poimaine).status_code == 422


def test_a_simultaneous_duplicate_upload_answers_409_not_500(operator_autentificat, director, sesiune, cont, monkeypatch):
    primul = incarca(operator_autentificat).json()
    original = importuri._import_existent
    apeluri = []

    def ratat_o_data(*argumente):
        # The other request's insert lands between this one's lookup and its own insert.
        apeluri.append(argumente)
        return None if len(apeluri) == 1 else original(*argumente)

    monkeypatch.setattr(importuri, "_import_existent", ratat_o_data)
    stocat = stocheaza_document(io.BytesIO(PDF), director=director)

    with pytest.raises(DocumentExistent) as eroare:
        creeaza_import(
            sesiune,
            stocat,
            nume_fisier="dublura.pdf",
            sesiune_an=2025,
            url_sursa=METADATE["url_sursa"],
            descarcat_la=date(2026, 11, 10),
            actor=cont,
        )

    assert str(eroare.value.import_existent.id) == primul["id"]


def test_every_upload_is_written_to_the_audit_trail(operator_autentificat, cont, sesiune):
    corp = incarca(operator_autentificat).json()

    intrare = sesiune.scalar(select(InregistrareAudit).where(InregistrareAudit.actiune == "import_creat"))
    assert intrare.utilizator_id == cont.id
    assert intrare.entitate_id == corp["id"]
    assert intrare.detalii["sha256"] == hashlib.sha256(PDF).hexdigest()


def test_uploading_needs_a_signed_in_account(client, director):
    raspuns = incarca(client)

    assert raspuns.status_code == 401
    assert fisiere(director) == []
