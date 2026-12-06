import httpx
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_check_reachable_url(monkeypatch):
    class DummyResponse:
        status_code = 200

    class DummyClient:
        def __init__(self, timeout, follow_redirects):
            self.timeout = timeout
            self.follow_redirects = follow_redirects

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url):
            assert url == "https://example.com/"
            return DummyResponse()

    monkeypatch.setattr(httpx, "Client", DummyClient)

    response = client.post("/check", json={"url": "https://example.com", "timeout_seconds": 3.0})
    assert response.status_code == 200
    data = response.json()
    assert data["reachable"] is True
    assert data["status_code"] == 200
    assert data["latency_ms"] >= 0


def test_check_unreachable_url_handles_http_error(monkeypatch):
    class FailingClient:
        def __init__(self, timeout, follow_redirects):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url):
            raise httpx.ConnectTimeout("Connection timed out")

    monkeypatch.setattr(httpx, "Client", FailingClient)

    response = client.post("/check", json={"url": "https://slow.example.com"})
    assert response.status_code == 200
    data = response.json()
    assert data["reachable"] is False
    assert data["status_code"] is None
    assert "timed out" in data["error"].lower()


def test_check_invalid_url_returns_422():
    response = client.post("/check", json={"url": "not-a-valid-url"})
    assert response.status_code == 422