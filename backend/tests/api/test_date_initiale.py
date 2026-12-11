"""Initial data: the first session founds the registry and goes live; later ones wait for review."""
import json

import pytest

from app.date_initiale import incarca_date_initiale
from app.models import Import, Institutie, StareImport
from tests.api.pdfuri import pdf_cu_tabel, rand_raport


@pytest.fixture
def date(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "a2024.pdf").write_bytes(pdf_cu_tabel([rand_raport(1, 'Liceul Teoretic "Alfa"'), rand_raport(2, 'Liceul "Beta"')]))
    (raw / "a2025.pdf").write_bytes(pdf_cu_tabel([
        rand_raport(1, 'Liceul Teoretic "Alfa"', candidati=60), rand_raport(2, 'Liceul "Beta"', candidati=60),
        rand_raport(3, 'Liceul Teoretic "Gama"'),
    ]))
    sursa = dict(tip="licee", populatie="absolventi", url="https://ance.gov.md/x.pdf", descarcat_la="2026-11-10T10:00:00Z")
    (tmp_path / "surse.json").write_text(json.dumps([
        sursa | dict(sesiune=2025, fisier="a2025.pdf"),
        sursa | dict(sesiune=2024, fisier="a2024.pdf"),
        sursa | dict(sesiune=2023, fisier="lipsa.pdf"),
        sursa | dict(sesiune=2024, tip="colegii", fisier="a2024.pdf"),
    ]))
    return tmp_path


def incarca(sesiune, date, administrator, tmp_path):
    return incarca_date_initiale(
        sesiune, date, actor=administrator,
        director_documente=tmp_path / "documente", director_publicare=tmp_path / "publicat",
    )


def test_the_oldest_session_founds_the_registry_and_is_published(sesiune, date, administrator, tmp_path):
    rezumat = incarca(sesiune, date, administrator, tmp_path)

    assert [(r.sesiune, r.stare) for r in rezumat] == [(2024, StareImport.PUBLICAT), (2025, StareImport.REVIZUIRE)]
    assert sesiune.query(Institutie).count() == 2
    assert (tmp_path / "publicat" / "curent" / "licee.json").is_file()


def test_later_sessions_match_what_they_can_and_leave_the_rest_to_a_human(sesiune, date, administrator, tmp_path):
    [_, al_doilea] = incarca(sesiune, date, administrator, tmp_path)

    assert (al_doilea.randuri, al_doilea.automate, al_doilea.nedecise) == (3, 2, 1)


def test_running_it_again_skips_what_was_already_loaded(sesiune, date, administrator, tmp_path):
    incarca(sesiune, date, administrator, tmp_path)

    rezumat = incarca(sesiune, date, administrator, tmp_path)

    assert [r.mesaj for r in rezumat] == ["deja încărcat", "deja încărcat"]
    assert sesiune.query(Import).count() == 2


def test_only_an_administrator_loads_initial_data(sesiune, date, cont, tmp_path):
    with pytest.raises(PermissionError):
        incarca(sesiune, date, cont, tmp_path)
