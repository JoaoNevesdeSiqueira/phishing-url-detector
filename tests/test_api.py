import socket

import pytest
from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_local(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Unexpected DNS")

    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    url = "https://example.org/login?key=PRIVATE"
    response = client.post("/analyze", json={"url": url})
    assert response.status_code == 200
    data = response.json()
    assert data["review"] == (data["score"] >= 0.5)
    assert 0 <= data["score"] <= 1
    assert len(data["reasons"]) == 3
    assert "PRIVATE" not in response.text
    assert data == client.post("/analyze", json={"url": url}).json()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"url": "PRIVATE"},
        {"url": None},
        {"url": "https://example.org", "extra": "PRIVATE"},
        {"url": "PRIVATE" * 1000},
    ],
)
def test_validation(payload):
    response = client.post("/analyze", json=payload)
    assert response.status_code == 422
    assert "PRIVATE" not in response.text


def test_routes():
    assert client.get("/health").json()["status"] == "ok"
    assert "/analyze" in client.get("/openapi.json").json()["paths"]
    assert client.get("/").status_code == 200
