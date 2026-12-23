import hashlib
import json
from pathlib import Path

import pytest

from app.pipeline.extract import (
    RandExtras,
    RaportPreaLung,
    extrage,
    mapeaza_coloane,
    numar,
    randuri_din_tabele,
)
from tests.api.pdfuri import pdf_gol

ANTET_11 = [
    "Nr. d/o", "Raion/Municipiu", "Localitate", "Instituția de învățământ",
    "Total candidați", "Candidați promovați", "Candidați respinși", "Rata de promovare (%)",
    "Media pe examen", "Media pe anii de liceu", "Diferența dintre medii",
]
ANTET_9 = ANTET_11[:9]
RADACINA = Path(__file__).resolve().parents[3]
RAPOARTE_REALE = sorted((RADACINA / "data" / "raw").glob("*.pdf"))
SURSE = json.loads((RADACINA / "data" / "surse.json").read_text(encoding="utf-8"))


def rand(nr: int, denumire: str | None) -> list[str | None]:
    return [str(nr), "Chișinău", "Chișinău", denumire, "62", "41", "21", "66,1", "7,35", "7,47", "-0,11"]


def test_maps_eleven_column_header():
    assert mapeaza_coloane(ANTET_11) == {
        "raion": 1, "localitate": 2, "denumire": 3, "candidati": 4, "promovati": 5,
        "respinsi": 6, "rata_promovare": 7, "media_examen": 8, "media_liceu": 9, "diferenta": 10,
    }


def test_nine_column_header_has_no_high_school_average():
    coloane = mapeaza_coloane(ANTET_9)
    assert coloane["media_examen"] == 8
    assert "media_liceu" not in coloane and "diferenta" not in coloane


def test_header_cells_wrapped_over_lines_still_map():
    impartit = [celula.replace(" ", "\n", 1) for celula in ANTET_11]
    assert mapeaza_coloane(impartit) == mapeaza_coloane(ANTET_11)


def test_pass_rate_column_is_not_taken_for_passed_count():
    antet = ["Raion", "Localitate", "Instituția", "Total candidați", "Rata de promovare (%)", "Candidați promovați"]
    coloane = mapeaza_coloane(antet)
    assert (coloane["rata_promovare"], coloane["promovati"]) == (4, 5)


@pytest.mark.parametrize(
    ("text", "asteptat"),
    [("7,35", 7.35), ("66.1 %", 66.1), ("-0,11", -0.11), ("1 234", 1234.0), ("", None), (None, None), ("—", None)],
)
def test_numar(text, asteptat):
    assert numar(text) == asteptat


def test_a_number_too_large_for_a_float_is_unreadable_not_infinite():
    assert numar("9" * 400) is None


def test_validation_of_a_row_with_an_overflowing_cell_reports_it_instead_of_raising():
    from app.validare import valideaza_rand

    tabele = [(1, [ANTET_11, ["1", "Chișinău", "Chișinău", "Liceul Teoretic Alfa", "9" * 400,
                              "40", "10", "80", "7,5", "8", "0,5"]])]
    [r] = randuri_din_tabele(tabele)

    assert [p.cod for p in valideaza_rand(r) if p.blocant] == ["numar_necitibil"]


def test_rows_follow_repeated_headers_and_keep_page_numbers():
    tabele = [
        (1, [ANTET_11, rand(1, "Liceul Teoretic „Spiru Haret”")]),
        (2, [ANTET_11, rand(2, "Liceul Teoretic „Mihai Eminescu”")]),
    ]
    randuri = list(randuri_din_tabele(tabele))
    assert [r.pagina for r in randuri] == [1, 2]
    assert randuri[0] == RandExtras(
        pagina=1, raion="Chișinău", localitate="Chișinău", denumire="Liceul Teoretic „Spiru Haret”",
        candidati=62, promovati=41, respinsi=21, rata_promovare=66.1,
        media_examen=7.35, media_liceu=7.47, diferenta=-0.11,
    )


def test_rows_before_any_header_are_ignored():
    tabele = [(1, [["ANEXA nr. 3", None], rand(1, "Liceul Teoretic „Spiru Haret”")])]
    assert list(randuri_din_tabele(tabele)) == []


def test_nine_column_rows_have_no_high_school_average():
    tabele = [(1, [ANTET_9, rand(1, "Liceul Teoretic „Spiru Haret”")[:9]])]
    [r] = randuri_din_tabele(tabele)
    assert (r.media_examen, r.media_liceu, r.diferenta) == (7.35, None, None)


def test_rows_without_a_usable_name_are_skipped():
    tabele = [(1, [ANTET_11, rand(1, None), rand(2, "—"), [None] * 11])]
    assert list(randuri_din_tabele(tabele)) == []


def test_whitespace_inside_cells_is_collapsed():
    tabele = [(1, [ANTET_11, rand(1, "Liceul Teoretic\n„Spiru  Haret”")])]
    [r] = randuri_din_tabele(tabele)
    assert r.denumire == "Liceul Teoretic „Spiru Haret”"


def test_a_report_longer_than_the_page_limit_is_refused(tmp_path):
    raport = tmp_path / "lung.pdf"
    raport.write_bytes(pdf_gol(3))

    with pytest.raises(RaportPreaLung) as eroare:
        extrage(raport, max_pagini=2)

    assert eroare.value.pagini == 3


def test_the_page_count_stops_one_past_the_limit_instead_of_walking_every_page(tmp_path):
    raport = tmp_path / "foarte-lung.pdf"
    raport.write_bytes(pdf_gol(50))

    with pytest.raises(RaportPreaLung) as eroare:
        extrage(raport, max_pagini=2)

    # A hostile file can declare an enormous page tree; reading stops at limit + 1.
    assert eroare.value.pagini == 3


def test_a_report_exactly_at_the_page_limit_is_read(tmp_path):
    raport = tmp_path / "la-limita.pdf"
    raport.write_bytes(pdf_gol(2))

    assert extrage(raport, max_pagini=2) == []


@pytest.mark.parametrize("raport", RAPOARTE_REALE, ids=lambda p: p.name)
def test_real_ance_report_yields_complete_rows(raport):
    randuri = extrage(raport)
    assert randuri
    assert all(r.denumire and r.candidati is not None for r in randuri)


@pytest.mark.parametrize("sursa", SURSE, ids=lambda s: s["fisier"])
def test_source_report_extracts_the_recorded_rows(sursa):
    """Pins what each published report yields, so a parser change cannot silently drop schools."""
    cale = RADACINA / "data" / "raw" / sursa["fisier"]
    if not cale.is_file():
        pytest.skip("raportul nu e descărcat în data/raw/")
    assert hashlib.sha256(cale.read_bytes()).hexdigest() == sursa["sha256"], "ANCE a republicat fișierul"

    randuri = extrage(cale)

    assert len(randuri) == sursa["randuri"]
    assert sum(r.candidati or 0 for r in randuri) == sursa["candidati"]
    assert all(r.candidati == r.promovati + r.respinsi for r in randuri)


def test_sources_list_one_report_per_session_type_and_population():
    chei = [(s["sesiune"], s["tip"], s["populatie"]) for s in SURSE]
    assert len(chei) == len(set(chei))
    assert all(s["url"].startswith("https://ance.gov.md/") for s in SURSE)


def test_extraction_never_loads_pillow_image_math(tmp_path):
    # Pillow comes in only through pdfplumber. CVE-2026-137940 lives in PIL.ImageMath, which has
    # no fixed release yet; this guards the claim that our extraction never reaches it.
    import subprocess
    import sys

    raport = tmp_path / "raport.pdf"
    raport.write_bytes(pdf_gol(1))
    cod = (
        "import sys\n"
        "from pathlib import Path\n"
        "from app.pipeline.extract import extrage\n"
        f"extrage(Path({str(raport)!r}))\n"
        "print('PIL.ImageMath' in sys.modules)\n"
    )
    rezultat = subprocess.run(
        [sys.executable, "-c", cod], capture_output=True, text=True, check=True,
        cwd=RADACINA / "backend",
    )
    assert rezultat.stdout.strip() == "False"
