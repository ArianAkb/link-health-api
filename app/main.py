import time
import httpx
from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="link-health-api")


class CheckRequest(BaseModel):
    url: HttpUrl
    timeout_seconds: float = 5.0

@app.get("/")
def root():
    return {"service": "link-health-api", "docs": "/docs", "health": "/health"}

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/check")
def check_url(payload: CheckRequest):
    start = time.perf_counter()
    try:
        with httpx.Client(timeout=payload.timeout_seconds, follow_redirects=True) as client:
            resp = client.get(str(payload.url))
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "url": str(payload.url),
            "reachable": True,
            "status_code": resp.status_code,
            "latency_ms": elapsed_ms,
        }
    except httpx.HTTPError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "url": str(payload.url),
            "reachable": False,
            "status_code": None,
            "latency_ms": elapsed_ms,
            "error": str(exc) or exc.__class__.__name__,
        }