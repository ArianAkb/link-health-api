# Link Health API

[![tests](https://github.com/ArianAkb/link-health-api/actions/workflows/tests.yml/badge.svg)](https://github.com/ArianAkb/link-health-api/actions/workflows/tests.yml)

A small FastAPI service for checking whether a URL is reachable, and how long it takes to respond. It is a minimal synthetic-monitoring primitive: hand it a URL, get back reachability, HTTP status, and latency in milliseconds.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Service metadata and links to docs and health |
| `GET` | `/health` | Liveness endpoint, returns `{"status": "ok"}` |
| `POST` | `/check` | Probes a URL and returns reachability, status code, and latency |

Interactive API docs are available at `/docs` (Swagger UI) when the service is running.

## Usage

```bash
curl -X POST http://localhost:8000/check \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "timeout_seconds": 3}'
```

Successful probe:

```json
{
  "url": "https://example.com/",
  "reachable": true,
  "status_code": 200,
  "latency_ms": 184.27
}
```

Failed probe:

```json
{
  "url": "https://slow.example.com/",
  "reachable": false,
  "status_code": null,
  "latency_ms": 5003.11,
  "error": "Connection timed out"
}
```

`timeout_seconds` is optional and defaults to `5.0`. `url` is validated by Pydantic's `HttpUrl`, so a malformed value is rejected with `422` before any network call is made.

## How it works

- **Probe** — each request creates an `httpx.Client` with the supplied timeout and `follow_redirects=True`, performs a `GET`, and closes the client.
- **Latency** — measured with `time.perf_counter()` around the request and reported in milliseconds, rounded to two decimals.
- **Failure handling** — `httpx.HTTPError` (timeouts, DNS failures, connection errors) is caught and returned as a structured result rather than a stack trace. The endpoint still returns `200`, because the API call itself succeeded; `reachable` carries the probe outcome.
- **Validation** — `HttpUrl` rejects non-URL input at the edge, keeping malformed requests out of the network layer.

## Running locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The service listens on `http://127.0.0.1:8000`.

## Docker

```bash
docker build -t link-health-api .
docker run --rm -p 8000:8000 link-health-api
```

The image runs `uvicorn` on `0.0.0.0:8000`, with `PYTHONUNBUFFERED=1` and `PYTHONDONTWRITEBYTECODE=1` so logs stream immediately and no `.pyc` files are written into the container.

## Tests and CI

```bash
pytest -v
```

The suite covers the health endpoint, a successful probe, timeout handling, and invalid-URL rejection (`422`), using `monkeypatch` to replace the HTTP client so tests run without network access.

Every push and pull request runs the same suite in GitHub Actions (`.github/workflows/tests.yml`), so a regression shows up on the commit that introduced it rather than at review time.

## Design notes and limitations

- **No auth or rate limiting.** The endpoint is meant for internal or local use. Before exposing it publicly, it needs authentication, per-client limits, and an allow-list of target hosts.
- **SSRF risk.** A public deployment could be used to probe internal addresses. Restricting outbound targets to approved hosts is a prerequisite for production use.
- **One URL per request.** No batching, scheduling, or result history — the caller decides what to check and when.
- **No metrics yet.** Latency is returned per response but not recorded over time.

**Roadmap:** batch checks, a Prometheus `/metrics` endpoint with per-target latency and success counters, and scheduled checks that turn repeated failures into alerts — the pieces that would make this a real synthetic monitor instead of a single request.
