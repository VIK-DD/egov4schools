"""Uploaded documents and their imports."""
from app.models import StareImport
from tests.db.fabrici import adauga, document, import_, incalca


def test_document_hash_is_sha256(sesiune, operator):
    with incalca(sesiune, "ck_documente_sha256_lungime"):
        adauga(sesiune, document(operator, sha256=b"scurt"))


def test_document_is_stored_once(sesiune, operator, doc):
    with incalca(sesiune, "uq_documente_sha256"):
        adauga(sesiune, document(operator, sha256=doc.sha256))


def test_document_is_not_empty(sesiune, operator):
    with incalca(sesiune, "ck_documente_dimensiune_pozitiva"):
        adauga(sesiune, document(operator, dimensiune=0))


def test_document_source_is_a_web_address(sesiune, operator):
    with incalca(sesiune, "ck_documente_url_http"):
        adauga(sesiune, document(operator, url_sursa="file:///tmp/bac.pdf"))


def test_session_year_is_plausible(sesiune, doc):
    with incalca(sesiune, "ck_importuri_sesiune_an_plauzibil"):
        adauga(sesiune, import_(doc, sesiune_an=25))


def test_failed_import_explains_why(sesiune, doc):
    with incalca(sesiune, "ck_importuri_eroare_cu_mesaj"):
        adauga(sesiune, import_(doc, stare=StareImport.EROARE))


def test_only_one_published_import_per_session(sesiune, doc):
    adauga(sesiune, import_(doc, stare=StareImport.PUBLICAT))
    adauga(sesiune, import_(doc, stare=StareImport.INLOCUIT))
    adauga(sesiune, import_(doc, stare=StareImport.PUBLICAT, sesiune_an=2024))
    with incalca(sesiune, "ux_importuri_publicat_pe_sesiune"):
        adauga(sesiune, import_(doc, stare=StareImport.PUBLICAT))
