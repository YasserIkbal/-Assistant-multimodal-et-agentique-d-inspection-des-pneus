import pytest
from fastapi.testclient import TestClient

from pneudoc.api.app import create_app
from tests.conftest import _docs, photo_bytes

H = {"Authorization": "Bearer demo-token-tech-casa"}


@pytest.fixture(scope="module")
def client(rt):
    return TestClient(create_app(rt))


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_auth_required(client):
    assert client.post("/ask", json={"question": "x"}).status_code == 401
    assert client.post("/ask", json={"question": "x"}, headers={"Authorization": "Bearer nope"}).status_code == 401


def test_ask_and_analyze(client, photos):
    assert client.post("/ask", json={"question": "Comment lire le code DOT ?"}, headers=H).json()["status"] == "answered"
    p = photos[0]
    r = client.post("/analyze", headers=H, data={"question": "Analyse pour VH03-AVG"}, files={"file": ("p.png", photo_bytes(p), "image/png")})
    assert r.status_code == 200


def test_bad_image_rejected(client):
    r = client.post("/analyze", headers=H, data={"question": "x"}, files={"file": ("p.png", b"not an image", "image/png")})
    assert r.status_code == 200 and r.json()["status"] in ("blocked", "needs_clarification")


def test_history_site_authorization(client):
    assert client.get("/history/VH01-AVG", headers=H).status_code == 200
    assert client.get("/history/VH12-E1G", headers=H).status_code == 403


def test_bot_key_flow(client):
    ok = client.get("/health")
    assert ok.status_code == 200
    h = {"X-Bot-Key": "dev-bot-key-change-me", "X-Telegram-Id": "1001"}
    assert client.post("/ask", json={"question": "Comment lire le code DOT ?"}, headers=h).status_code == 200
    assert client.post("/ask", json={"question": "x"}, headers={"X-Bot-Key": "mauvaise", "X-Telegram-Id": "1001"}).status_code == 401
    assert client.post("/ask", json={"question": "x"}, headers={"X-Bot-Key": "dev-bot-key-change-me", "X-Telegram-Id": "9999"}).status_code == 401


def test_document_access_control(client, rt):
    restricted = next(d for d in _docs() if "public" not in d["allowed_groups"])
    g = {"Authorization": "Bearer demo-token-guest"}
    assert client.get(f"/documents/{restricted['document_id']}", headers=g).status_code == 404
    assert client.get(f"/documents/{restricted['document_id']}", headers={"Authorization": "Bearer demo-token-resp-casa"}).status_code == 200
