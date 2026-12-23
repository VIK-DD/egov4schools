"""Signing in over HTTP: the session cookie, Origin checks, roles, and error format."""
from fastapi import Depends

from app.api.dependinte import cere_rol
from app.models import Rol
from tests.api.conftest import PAROLA, autentifica

PROBLEMA = "application/problem+json"


def test_the_right_password_answers_204_and_sets_the_session_cookie(client, cont):
    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": PAROLA})

    assert raspuns.status_code == 204
    assert client.cookies.get("sesiune")


def test_the_session_cookie_is_httponly_secure_strict_and_scoped_to_the_api(client, cont):
    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": PAROLA})

    atribute = {a.strip().lower() for a in raspuns.headers["set-cookie"].split(";")}
    assert {"httponly", "secure", "samesite=strict", "path=/api"} <= atribute


def test_plain_http_development_can_turn_the_secure_attribute_off(aplicatie, client, cont):
    aplicatie.state.setari = aplicatie.state.setari.model_copy(update={"cookie_secure": False})

    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": PAROLA})

    atribute = {a.strip().lower() for a in raspuns.headers["set-cookie"].split(";")}
    assert "secure" not in atribute
    assert "httponly" in atribute


def test_a_wrong_password_answers_401_as_a_problem_and_sets_no_cookie(client, cont):
    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": "altceva-gresit"})

    assert raspuns.status_code == 401
    assert raspuns.headers["content-type"].startswith(PROBLEMA)
    assert raspuns.json()["detail"] == "email sau parolă greșită"
    assert "set-cookie" not in raspuns.headers


def test_a_failed_sign_in_is_still_counted_on_the_account(client, cont, sesiune):
    client.post("/api/autentificare", json={"email": cont.email, "parola": "altceva-gresit"})

    sesiune.refresh(cont)
    assert cont.esecuri_autentificare == 1


def test_a_protected_route_without_a_cookie_answers_401(client):
    raspuns = client.get("/api/autentificare")

    assert raspuns.status_code == 401
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_a_signed_in_user_can_read_their_own_account(operator_autentificat, cont):
    raspuns = operator_autentificat.get("/api/autentificare")

    assert raspuns.status_code == 200
    assert raspuns.json() == {"email": cont.email, "nume": cont.nume, "rol": "operator"}


def test_a_closed_session_no_longer_opens_anything(operator_autentificat):
    token = operator_autentificat.cookies.get("sesiune")

    assert operator_autentificat.delete("/api/autentificare").status_code == 204

    # Replay the old token by hand: the server must have forgotten it, not just the browser.
    operator_autentificat.cookies.set("sesiune", token, domain="testserver", path="/api")
    assert operator_autentificat.get("/api/autentificare").status_code == 401


def test_signing_out_clears_the_cookie(operator_autentificat):
    operator_autentificat.delete("/api/autentificare")

    assert not operator_autentificat.cookies.get("sesiune")


def test_a_post_without_an_origin_header_is_refused(client, cont):
    del client.headers["Origin"]

    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": PAROLA})

    assert raspuns.status_code == 403
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_a_post_from_another_origin_is_refused(client, cont):
    raspuns = client.post(
        "/api/autentificare",
        json={"email": cont.email, "parola": PAROLA},
        headers={"Origin": "https://altundeva.example"},
    )

    assert raspuns.status_code == 403


def test_a_get_needs_no_origin_header(operator_autentificat):
    del operator_autentificat.headers["Origin"]

    assert operator_autentificat.get("/api/autentificare").status_code == 200


def test_a_role_requirement_refuses_a_lesser_role_and_admits_a_greater_one(
    aplicatie, client, cont, administrator
):
    @aplicatie.get("/api/doar-admin", dependencies=[Depends(cere_rol(Rol.ADMINISTRATOR))])
    def doar_admin() -> dict[str, bool]:
        return {"ok": True}

    refuzat = autentifica(client, cont).get("/api/doar-admin")
    admis = autentifica(client, administrator).get("/api/doar-admin")

    assert refuzat.status_code == 403
    assert refuzat.headers["content-type"].startswith(PROBLEMA)
    assert admis.status_code == 200


def test_a_malformed_body_answers_422_as_a_problem(client):
    raspuns = client.post("/api/autentificare", json={"email": "operator@example.md"})

    assert raspuns.status_code == 422
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_an_unknown_route_answers_404_as_a_problem(client):
    raspuns = client.get("/api/nu-exista")

    assert raspuns.status_code == 404
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_an_oversized_password_is_refused_before_it_is_checked(client, cont, sesiune):
    raspuns = client.post("/api/autentificare", json={"email": cont.email, "parola": "x" * 1025})

    assert raspuns.status_code == 422
    sesiune.refresh(cont)
    # Refused as malformed, not counted as a wrong password.
    assert cont.esecuri_autentificare == 0
