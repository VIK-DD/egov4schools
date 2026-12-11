"""The review queue over HTTP: listing rows, deciding, correcting, and the step to `pregatit`."""
import pytest

from app.models import InregistrareAudit
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import PROBLEMA, incarca
from tests.db.fabrici import adauga, institutie

ALFA = dict(id="lt-chisinau-alfa", cheie="ALFA", denumire='Liceul Teoretic "Alfa"', localitate_cheie="CHISINAU")


@pytest.fixture
def importul(operator_autentificat, sesiune) -> dict:
    adauga(sesiune, institutie(**ALFA))
    adauga(sesiune, institutie(**ALFA | dict(id="lt-chisinau-beta", cheie="BETAA", denumire='Liceul "Beta"')))
    gresit = rand_raport(3, 'Liceul Teoretic "Gama"')
    gresit[6] = "9"  # respinsi: 40 + 9 ≠ 50
    return incarca(
        operator_autentificat,
        pdf_cu_tabel([rand_raport(1, 'Liceul Teoretic "Alfa"'), rand_raport(2, 'Liceul Teoretic "Betaa X"'), gresit]),
    )


def randuri(client, importul, **parametri) -> list[dict]:
    raspuns = client.get(f"/api/importuri/{importul['id']}/randuri", params=parametri)
    assert raspuns.status_code == 200, raspuns.text
    return raspuns.json()


def test_rows_come_with_their_proposal_named_suggestions_and_values(operator_autentificat, importul):
    alfa, beta, gama = randuri(operator_autentificat, importul)

    assert (alfa["decizie"], alfa["institutie_id"], alfa["decis_automat"]) == ("existenta", "lt-chisinau-alfa", True)
    assert alfa["institutie"] == {"id": "lt-chisinau-alfa", "denumire": 'Liceul Teoretic "Alfa"', "localitate": "Chișinău"}
    assert beta["propunere"] == "revizuire" and beta["decizie"] is None
    assert beta["sugestii"][0]["institutie"]["denumire"] == 'Liceul "Beta"'
    assert gama["valori"]["respinsi"] == 9.0
    assert [p["cod"] for p in gama["probleme"]] == ["candidati_incoerenti"]


def test_the_queue_can_show_only_what_is_left_to_do(operator_autentificat, importul):
    assert [r["pozitie"] for r in randuri(operator_autentificat, importul, filtru="nedecise")] == [2, 3]
    assert [r["pozitie"] for r in randuri(operator_autentificat, importul, filtru="probleme")] == [3]
    assert [r["pozitie"] for r in randuri(operator_autentificat, importul, limita=1, deplasare=1)] == [2]


def test_a_decision_is_saved_and_returned(operator_autentificat, importul, sesiune):
    beta = randuri(operator_autentificat, importul)[1]

    raspuns = operator_autentificat.post(
        f"/api/importuri/{importul['id']}/randuri/{beta['id']}/decizie",
        json={"decizie": "existenta", "institutie_id": "lt-chisinau-beta"},
    )

    assert raspuns.status_code == 200, raspuns.text
    assert (raspuns.json()["decizie"], raspuns.json()["decis_automat"]) == ("existenta", False)
    assert randuri(operator_autentificat, importul, filtru="nedecise")[0]["pozitie"] == 3


def test_a_new_institution_can_be_named_by_the_operator(operator_autentificat, importul):
    gama = randuri(operator_autentificat, importul)[2]

    raspuns = operator_autentificat.post(
        f"/api/importuri/{importul['id']}/randuri/{gama['id']}/decizie",
        json={"decizie": "noua", "institutie_noua": {"denumire": "Liceul Teoretic „Gama”", "raion": "Chișinău"}},
    )

    assert raspuns.status_code == 200, raspuns.text
    assert raspuns.json()["institutie"]["denumire"] == "Liceul Teoretic „Gama”"


@pytest.mark.parametrize(
    ("corp", "stare"),
    [
        ({"decizie": "existenta", "institutie_id": "nimic"}, 422),
        ({"decizie": "exclus"}, 422),
        ({"decizie": "poate"}, 422),
    ],
)
def test_an_invalid_decision_is_a_problem(operator_autentificat, importul, corp, stare):
    beta = randuri(operator_autentificat, importul)[1]

    raspuns = operator_autentificat.post(f"/api/importuri/{importul['id']}/randuri/{beta['id']}/decizie", json=corp)

    assert raspuns.status_code == stare
    assert raspuns.headers["content-type"] == PROBLEMA


def test_an_unknown_row_or_import_is_not_found(operator_autentificat, importul):
    import uuid

    pe_rand = operator_autentificat.post(
        f"/api/importuri/{importul['id']}/randuri/999999/decizie", json={"decizie": "exclus", "motiv": "x"}
    )
    pe_import = operator_autentificat.get(f"/api/importuri/{uuid.uuid4()}/randuri")

    assert (pe_rand.status_code, pe_import.status_code) == (404, 404)


def test_a_correction_changes_the_effective_value_and_clears_the_problem(operator_autentificat, importul):
    gama = randuri(operator_autentificat, importul)[2]

    raspuns = operator_autentificat.post(
        f"/api/importuri/{importul['id']}/randuri/{gama['id']}/corectii",
        json={"camp": "respinsi", "valoare": "10", "motiv": "cifră citită greșit"},
    )

    assert raspuns.status_code == 200, raspuns.text
    corp = raspuns.json()
    assert (corp["valori"]["respinsi"], corp["probleme"]) == (10.0, [])
    assert corp["corectii"][0] | {"creat_la": None} == {
        "camp": "respinsi", "valoare_originala": 9.0, "valoare_noua": 10.0, "motiv": "cifră citită greșit", "creat_la": None
    }


def test_an_invalid_correction_is_a_problem(operator_autentificat, importul):
    gama = randuri(operator_autentificat, importul)[2]

    raspuns = operator_autentificat.post(
        f"/api/importuri/{importul['id']}/randuri/{gama['id']}/corectii",
        json={"camp": "denumire", "valoare": "1", "motiv": "x"},
    )

    assert (raspuns.status_code, raspuns.headers["content-type"]) == (422, PROBLEMA)


def test_ready_is_refused_with_what_is_missing_then_granted(operator_autentificat, importul, sesiune):
    url = f"/api/importuri/{importul['id']}"
    _, beta, gama = randuri(operator_autentificat, importul)

    refuz = operator_autentificat.post(f"{url}/pregatit")
    assert refuz.status_code == 409
    assert refuz.json()["detail"] == "1 rând cu probleme blocante; 2 rânduri fără decizie"

    operator_autentificat.post(f"{url}/randuri/{beta['id']}/decizie", json={"decizie": "exclus", "motiv": "filială"})
    operator_autentificat.post(f"{url}/randuri/{gama['id']}/corectii", json={"camp": "respinsi", "valoare": "10", "motiv": "x"})
    operator_autentificat.post(f"{url}/randuri/{gama['id']}/decizie", json={"decizie": "noua"})

    raspuns = operator_autentificat.post(f"{url}/pregatit")
    assert raspuns.status_code == 200, raspuns.text
    assert raspuns.json()["stare"] == "pregatit"

    dupa = operator_autentificat.post(f"{url}/randuri/{beta['id']}/decizie", json={"decizie": "exclus", "motiv": "x"})
    assert dupa.status_code == 409


def test_review_needs_a_signed_in_operator(client, importul):
    client.cookies.clear()

    assert client.get(f"/api/importuri/{importul['id']}/randuri").status_code == 401
