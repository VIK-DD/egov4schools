"""The request body is capped before anything parses it, signed in or not."""
import pytest

from app import stocare
from app.api import limite

PROBLEMA = "application/problem+json"
ANTET_FORMULAR = {"content-type": "multipart/form-data; boundary=limita"}


@pytest.fixture(autouse=True)
def limita_mica(monkeypatch):
    monkeypatch.setattr(stocare, "LIMITA_OCTETI", 64)
    monkeypatch.setattr(limite, "MARJA_FORMULAR", 1024)


def test_a_declared_body_over_the_cap_is_refused_before_sign_in_is_even_checked(client):
    raspuns = client.post("/api/importuri", content=b"x" * 5000, headers=ANTET_FORMULAR)

    # 413, not 401: the server did not read the body to find out who is asking.
    assert raspuns.status_code == 413
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_a_streamed_body_with_no_declared_length_is_cut_off_at_the_cap(client):
    def bucati():
        for _ in range(50):
            yield b"x" * 100

    raspuns = client.post("/api/importuri", content=bucati(), headers=ANTET_FORMULAR)

    assert "content-length" not in raspuns.request.headers
    assert raspuns.status_code == 413
    assert raspuns.headers["content-type"].startswith(PROBLEMA)


def test_a_body_under_the_cap_reaches_the_route(client):
    raspuns = client.post(
        "/api/importuri", files={"fisier": ("raport.pdf", b"%PDF-1.4 mic", "application/pdf")}
    )

    # Past the cap and on to the usual checks: nobody is signed in.
    assert raspuns.status_code == 401
