"""LinguaGrid web server (P0: minimal).

Serves two things on one port:
- the JSON API under /api (P0 has only /api/health; the rest arrives in P5a), and
- the built React UI from web/dist at / (including client-side routes such as /m).
OpenAPI docs are at /docs. Nothing here talks to the internet.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from engine.glossary import get_glossary

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
MODEL_DIR = ROOT / "models" / "nllb-200-distilled-600M-int8"
LANGUAGES = ["en", "hi", "ml", "ta", "ar", "sw"]

app = FastAPI(title="LinguaGrid", version="0.0.1", description="Offline translation & localization engine")


@app.get("/api/health")
def health() -> dict:
    """Tell the UI (and a phone) that the server is up. model_loaded becomes real in P5a."""
    return {
        "model_loaded": False,  # P0: the server does not load the model yet
        "model_files_present": (MODEL_DIR / "model.bin").exists(),
        "languages": LANGUAGES,
        "glossary_version": get_glossary().version,
        "offline": True,
    }


@app.get("/{path:path}", include_in_schema=False)
def web_ui(path: str) -> FileResponse:
    """Serve a file from web/dist if it exists, otherwise index.html so React routes like /m work."""
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Unknown API endpoint")
    if not (DIST / "index.html").exists():
        raise HTTPException(status_code=503, detail="Web UI not built yet: run `npm run build` in web/")
    candidate = (DIST / path).resolve()
    if path and candidate.is_file() and candidate.is_relative_to(DIST.resolve()):
        return FileResponse(candidate)
    return FileResponse(DIST / "index.html")
