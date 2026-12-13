"""Publishing over HTTP: administrators only, and the live link follows the database."""
import json

import pytest

from tests.api.conftest import autentifica
from tests.api.pdfuri import rand_raport
from tests.api.test_extragere import PROBLEMA
from tests.api.test_publicare import incarca_an, pregatit


@pytest.fixture
def admin(client, administrator):
    return autentifica(client, administrator)


@pytest.fixture
def gata(admin, sesiune, administrator):
    importul = pregatit(admin, sesiune, administrator, [rand_raport(1, 'Liceul Teoretic "Alfa"')])
    sesiune.commit()
    return importul


def test_an_administrator_publishes_and_the_data_goes_live(admin, aplicatie, gata):
    raspuns = admin.post(f"/api/importuri/{gata.id}/publicare", json={"nota": "sesiunea 2025"})

    assert raspuns.status_code == 200, raspuns.text
    corp = raspuns.json()
    assert (corp["import_id"], corp["nota"], corp["retrasa"]) == (str(gata.id), "sesiunea 2025", False)
    curent = aplicatie.state.setari.director_publicare / "curent" / "licee.json"
    assert json.loads(curent.read_text(encoding="utf-8"))["versiune"] == corp["versiune"]
    assert [p["versiune"] for p in admin.get("/api/publicari").json()] == [corp["versiune"]]


def test_an_operator_cannot_publish(client, cont, gata):
    client.cookies.clear()
    operator = autentifica(client, cont)

    assert operator.post(f"/api/importuri/{gata.id}/publicare", json={}).status_code == 403


def test_an_import_that_is_not_ready_is_a_conflict(admin):
    id_import = incarca_an(admin, [rand_raport(1, 'Liceul Teoretic "Beta"')], 2024)

    raspuns = admin.post(f"/api/importuri/{id_import}/publicare", json={})

    assert (raspuns.status_code, raspuns.headers["content-type"]) == (409, PROBLEMA)


def test_a_retraction_needs_a_reason_and_something_to_retract(admin, aplicatie, gata):
    admin.post(f"/api/importuri/{gata.id}/publicare", json={})

    assert admin.post("/api/publicari/retragere", json={"motiv": " "}).status_code == 422
    raspuns = admin.post("/api/publicari/retragere", json={"motiv": "cifre greșite"})
    assert (raspuns.status_code, raspuns.json()["retrasa"]) == (200, True)
    assert not (aplicatie.state.setari.director_publicare / "curent").exists()
    assert admin.post("/api/publicari/retragere", json={"motiv": "din nou"}).status_code == 409


def test_statistics_can_be_previewed_before_publishing(admin, gata):
    raspuns = admin.get(f"/api/importuri/{gata.id}/statistici")

    assert raspuns.status_code == 200, raspuns.text
    assert (raspuns.json()["candidati"], raspuns.json()["diferenta"]) == (50, -0.5)


def test_the_list_says_which_session_file_and_version_is_live(admin, gata):
    v = admin.post(f"/api/importuri/{gata.id}/publicare", json={}).json()["versiune"]

    [publicare] = admin.get("/api/publicari").json()
    assert (publicare["versiune"], publicare["sesiune_an"], publicare["nume_fisier"], publicare["live"]) == (
        v, 2025, "raport.pdf", True
    )

    admin.post("/api/publicari/retragere", json={"motiv": "test"})
    assert admin.get("/api/publicari").json()[0]["live"] is False
