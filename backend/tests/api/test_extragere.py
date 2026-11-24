"""Extraction after an upload: the rows it writes, the states an import passes through, the audit."""
import io
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, select

from app.importuri import (
    EXTRAGERE_BLOCATA_DUPA,
    StareNepotrivita,
    creeaza_import,
    extrage_import,
    porneste_extragerea,
)
from app.models import Import, InregistrareAudit, RandImport, StareImport
from app.stocare import stocheaza_document
from tests.api.pdfuri import pdf_cu_tabel, pdf_gol, rand_raport
from tests.pipeline.test_extract import RADACINA, SURSE

METADATE = {
    "sesiune_an": "2025",
    "url_sursa": "https://ance.gov.md/sites/default/files/licee_an_curent_2025.pdf",
    "descarcat_la": "2026-11-10",
}
RAPORT = pdf_cu_tabel([rand_raport(1, "Liceul Teoretic Alfa"), rand_raport(2, "Liceul Teoretic Beta")])
STRICAT = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
PROBLEMA = "application/problem+json"


def incarca(client, continut: bytes):
    raspuns = client.post(
        "/api/importuri", files={"fisier": ("raport.pdf", continut, "application/pdf")}, data=METADATE
    )
    assert raspuns.status_code == 201, raspuns.text
    return raspuns.json()


def detaliu(client, id_import: str) -> dict:
    raspuns = client.get(f"/api/importuri/{id_import}")
    assert raspuns.status_code == 200, raspuns.text
    return raspuns.json()


def actiuni(sesiune, id_import: str) -> list[str]:
    return list(
        sesiune.scalars(
            select(InregistrareAudit.actiune)
            .where(InregistrareAudit.entitate_id == id_import)
            .order_by(InregistrareAudit.id)
        )
    )


@pytest.fixture
def import_incarcat(aplicatie, sesiune, cont) -> Import:
    """An uploaded report whose extraction has not started."""
    director = aplicatie.state.setari.director_documente
    stocat = stocheaza_document(io.BytesIO(RAPORT), director=director)
    return creeaza_import(
        sesiune,
        stocat,
        nume_fisier="raport.pdf",
        sesiune_an=2025,
        url_sursa=METADATE["url_sursa"],
        descarcat_la=date(2026, 11, 10),
        actor=cont,
    )


def test_the_upload_answers_before_extraction_and_still_says_incarcat(operator_autentificat):
    assert incarca(operator_autentificat, RAPORT)["stare"] == "incarcat"


def test_a_report_with_a_results_table_yields_rows_and_goes_to_review(operator_autentificat, sesiune):
    importul = incarca(operator_autentificat, RAPORT)

    dupa = detaliu(operator_autentificat, importul["id"])
    assert dupa["stare"] == "revizuire"
    assert dupa["randuri"] == 2
    assert dupa["mesaj_eroare"] is None

    randuri = list(sesiune.scalars(select(RandImport).order_by(RandImport.pozitie)))
    assert [(r.pozitie, r.pagina, r.denumire_bruta) for r in randuri] == [
        (1, 1, "Liceul Teoretic Alfa"),
        (2, 1, "Liceul Teoretic Beta"),
    ]
    primul = randuri[0]
    assert (primul.raion, primul.localitate) == ("CHISINAU", "CHISINAU")
    assert (primul.candidati, primul.promovati, primul.respinsi) == (Decimal(50), Decimal(40), Decimal(10))
    assert (primul.media_examen, primul.media_liceu, primul.diferenta) == (
        Decimal("7.5"), Decimal("8"), Decimal("0.5")
    )
    assert primul.cheie


def test_a_report_over_300_pages_ends_in_eroare_with_a_message(operator_autentificat):
    importul = incarca(operator_autentificat, pdf_gol(301))

    dupa = detaliu(operator_autentificat, importul["id"])
    assert dupa["stare"] == "eroare"
    assert "peste 300 de pagini" in dupa["mesaj_eroare"]


def test_an_unreadable_pdf_ends_in_eroare_instead_of_an_escaped_exception(operator_autentificat, sesiune):
    importul = incarca(operator_autentificat, STRICAT)

    dupa = detaliu(operator_autentificat, importul["id"])
    assert dupa["stare"] == "eroare"
    assert "nu a putut fi citit" in dupa["mesaj_eroare"]
    assert sesiune.scalar(select(RandImport)) is None


def test_a_report_without_a_results_table_ends_in_eroare(operator_autentificat):
    importul = incarca(operator_autentificat, pdf_gol(1))

    dupa = detaliu(operator_autentificat, importul["id"])
    assert dupa["stare"] == "eroare"
    assert "niciun tabel" in dupa["mesaj_eroare"]


def test_rows_the_database_cannot_hold_end_in_eroare_and_leave_no_rows(operator_autentificat, sesiune):
    urias = rand_raport(1, "Liceul Teoretic Alfa")
    urias[4] = "99999999999"  # past NUMERIC(10, 2)

    importul = incarca(operator_autentificat, pdf_cu_tabel([urias]))

    dupa = detaliu(operator_autentificat, importul["id"])
    assert dupa["stare"] == "eroare"
    assert dupa["randuri"] == 0
    assert sesiune.scalar(select(RandImport)) is None


def test_an_import_whose_extraction_has_started_is_visible_as_extragere(
    operator_autentificat, sesiune, import_incarcat
):
    porneste_extragerea(sesiune, import_incarcat.id)
    sesiune.commit()

    dupa = detaliu(operator_autentificat, str(import_incarcat.id))
    assert dupa["stare"] == "extragere"
    # The moment it started is all an operator has if the process died half-way.
    assert dupa["actualizat_la"]


def test_extraction_refuses_an_import_that_is_not_freshly_uploaded(aplicatie, sesiune, import_incarcat):
    director = aplicatie.state.setari.director_documente
    extrage_import(sesiune, import_incarcat.id, director=director)

    with pytest.raises(StareNepotrivita):
        extrage_import(sesiune, import_incarcat.id, director=director)

    assert len(list(sesiune.scalars(select(RandImport)))) == 2


def test_every_transition_of_a_good_import_is_audited(operator_autentificat, sesiune, cont):
    importul = incarca(operator_autentificat, RAPORT)

    assert actiuni(sesiune, importul["id"]) == ["import_creat", "extragere_pornita", "extragere_incheiata"]
    incheiere = sesiune.scalar(
        select(InregistrareAudit).where(InregistrareAudit.actiune == "extragere_incheiata")
    )
    assert incheiere.detalii == {"randuri": 2}
    assert incheiere.utilizator_id == cont.id


def test_a_failed_extraction_is_audited_with_its_reason(operator_autentificat, sesiune):
    importul = incarca(operator_autentificat, pdf_gol(1))

    assert actiuni(sesiune, importul["id"]) == ["import_creat", "extragere_pornita", "extragere_esuata"]
    esec = sesiune.scalar(select(InregistrareAudit).where(InregistrareAudit.actiune == "extragere_esuata"))
    assert "niciun tabel" in esec.detalii["mesaj"]


def test_the_list_shows_imports_newest_first(operator_autentificat, sesiune):
    vechi = incarca(operator_autentificat, RAPORT)
    nou = incarca(operator_autentificat, pdf_gol(1))
    # Both were created inside one transaction, so the database gave them the same timestamp.
    sesiune.get(Import, uuid.UUID(vechi["id"])).creat_la = datetime(2020, 1, 1, tzinfo=UTC)
    sesiune.flush()

    raspuns = operator_autentificat.get("/api/importuri")

    assert raspuns.status_code == 200
    assert [(i["id"], i["stare"]) for i in raspuns.json()] == [(nou["id"], "eroare"), (vechi["id"], "revizuire")]


def test_the_list_is_paginated(operator_autentificat):
    incarca(operator_autentificat, RAPORT)
    incarca(operator_autentificat, pdf_gol(1))

    prima = operator_autentificat.get("/api/importuri", params={"limita": 1}).json()
    a_doua = operator_autentificat.get("/api/importuri", params={"limita": 1, "deplasare": 1}).json()

    assert len(prima) == len(a_doua) == 1
    assert prima[0]["id"] != a_doua[0]["id"]


def test_the_list_costs_the_same_number_of_queries_however_many_imports(operator_autentificat, motor):
    def interogari() -> int:
        numarate = []
        ascultator = lambda *_: numarate.append(1)  # noqa: E731
        event.listen(motor, "before_cursor_execute", ascultator)
        try:
            assert operator_autentificat.get("/api/importuri").status_code == 200
        finally:
            event.remove(motor, "before_cursor_execute", ascultator)
        return len(numarate)

    incarca(operator_autentificat, RAPORT)
    cu_unul = interogari()
    incarca(operator_autentificat, pdf_gol(1))
    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, "Liceul Teoretic Gama")]))

    assert interogari() == cu_unul


@pytest.mark.parametrize("cale", ["/api/importuri", f"/api/importuri/{uuid.uuid4()}"])
def test_reading_imports_needs_a_signed_in_account(client, cale):
    assert client.get(cale).status_code == 401


def test_an_unknown_import_answers_404_as_a_problem(operator_autentificat):
    raspuns = operator_autentificat.get(f"/api/importuri/{uuid.uuid4()}")

    assert raspuns.status_code == 404
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_a_real_ance_report_goes_through_upload_and_extraction(operator_autentificat):
    sursa = next(s for s in SURSE if s["fisier"] == "licee_sesiune2026.pdf")
    cale = RADACINA / "data" / "raw" / sursa["fisier"]
    if not cale.is_file():
        pytest.skip("raportul nu e descărcat în data/raw/")

    importul = incarca(operator_autentificat, cale.read_bytes())

    dupa = detaliu(operator_autentificat, importul["id"])
    assert dupa["stare"] == "revizuire"
    assert dupa["randuri"] == sursa["randuri"]


def test_an_unexpected_failure_marks_the_import_and_still_reaches_the_log(
    aplicatie, sesiune, import_incarcat, monkeypatch
):
    def defect(_rand):
        raise RuntimeError("defect intern simulat")

    monkeypatch.setattr("app.importuri.valideaza_rand", defect)

    with pytest.raises(RuntimeError, match="defect intern simulat"):
        extrage_import(sesiune, import_incarcat.id, director=aplicatie.state.setari.director_documente)

    importul = sesiune.get(Import, import_incarcat.id)
    sesiune.refresh(importul)
    assert importul.stare is StareImport.EROARE
    assert "eroare internă" in importul.mesaj_eroare
    assert sesiune.scalar(select(RandImport)) is None


def test_a_reader_failure_reaches_the_server_log(aplicatie, sesiune, import_incarcat, monkeypatch, caplog):
    def stricat(*_args, **_kwargs):
        raise IndexError("regresie în extragere")

    monkeypatch.setattr("app.importuri.extrage", stricat)

    extrage_import(sesiune, import_incarcat.id, director=aplicatie.state.setari.director_documente)

    assert import_incarcat.stare is StareImport.EROARE
    [inregistrare] = [r for r in caplog.records if r.exc_info]
    assert inregistrare.levelname == "ERROR"
    assert inregistrare.exc_info[0] is IndexError


def reia(client, id_import):
    return client.post(f"/api/importuri/{id_import}/reluare")


def stare_in_db(sesiune, importul, stare, *, vechime=timedelta(0)):
    importul.stare = stare
    importul.mesaj_eroare = "eroare de test" if stare is StareImport.EROARE else None
    importul.actualizat_la = datetime.now(UTC) - vechime
    sesiune.flush()


def test_an_import_that_never_started_extraction_can_be_resumed(operator_autentificat, import_incarcat):
    raspuns = reia(operator_autentificat, import_incarcat.id)

    assert raspuns.status_code == 200, raspuns.text
    dupa = detaliu(operator_autentificat, str(import_incarcat.id))
    assert (dupa["stare"], dupa["randuri"]) == ("revizuire", 2)


def test_an_import_in_error_can_be_resumed_and_its_message_is_cleared(
    operator_autentificat, sesiune, import_incarcat
):
    stare_in_db(sesiune, import_incarcat, StareImport.EROARE)

    assert reia(operator_autentificat, import_incarcat.id).status_code == 200

    dupa = detaliu(operator_autentificat, str(import_incarcat.id))
    assert (dupa["stare"], dupa["mesaj_eroare"], dupa["randuri"]) == ("revizuire", None, 2)


def test_an_extraction_stuck_for_long_can_be_resumed(operator_autentificat, sesiune, import_incarcat):
    stare_in_db(sesiune, import_incarcat, StareImport.EXTRAGERE, vechime=EXTRAGERE_BLOCATA_DUPA + timedelta(minutes=1))

    assert reia(operator_autentificat, import_incarcat.id).status_code == 200
    assert detaliu(operator_autentificat, str(import_incarcat.id))["stare"] == "revizuire"


def test_an_extraction_still_running_cannot_be_resumed(operator_autentificat, sesiune, import_incarcat):
    stare_in_db(sesiune, import_incarcat, StareImport.EXTRAGERE)

    raspuns = reia(operator_autentificat, import_incarcat.id)

    assert raspuns.status_code == 409
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_an_import_under_review_cannot_be_resumed(operator_autentificat, sesiune, import_incarcat):
    stare_in_db(sesiune, import_incarcat, StareImport.REVIZUIRE)

    assert reia(operator_autentificat, import_incarcat.id).status_code == 409


def test_resuming_is_audited_and_unknown_imports_answer_404(operator_autentificat, sesiune, cont, import_incarcat):
    reia(operator_autentificat, import_incarcat.id)

    assert "extragere_reluata" in actiuni(sesiune, str(import_incarcat.id))
    assert reia(operator_autentificat, uuid.uuid4()).status_code == 404


def test_extraction_state_lives_in_the_database(sesiune, import_incarcat):
    porneste_extragerea(sesiune, import_incarcat.id)

    assert sesiune.get(Import, import_incarcat.id).stare is StareImport.EXTRAGERE
