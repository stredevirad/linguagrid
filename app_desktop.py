"""LinguaGrid desktop app: one window, the translation engine inside this process, NO inference server.

Why a desktop app: the hackathon rules allow "a local static file server", but it "must not execute AI inference".
So the model must not sit behind an HTTP server. Here:

  * The window (pywebview, using Windows' built-in Edge WebView2) shows the built web UI from web/dist. pywebview's
    own small HTTP server serves those files on 127.0.0.1 - static files only (HTML, JS, CSS, fonts, samples).
  * The UI never calls an HTTP API. web/src/api.ts sees `window.pywebview.api` and calls
    `DesktopApi.request(method, path, body, files)` instead: a direct Python function call through the webview's
    JavaScript bridge (no socket).
  * `DesktopApi.request` hands the call to the SAME FastAPI app the tests use, but in-process (Starlette's
    TestClient - an in-memory ASGI transport, nothing listens on a port). So every route, every test and the whole
    engine stay exactly as they were; only the transport changed.

Run:  LinguaGrid.bat   (or: .venv\\Scripts\\python app_desktop.py)
      .venv\\Scripts\\python app_desktop.py --check   (no window: load everything, translate once, print, exit)
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "web" / "dist"
sys.path.insert(0, str(ROOT))


class DesktopApi:
    """The object the web UI talks to (window.pywebview.api). Only public methods are visible to JavaScript;
    everything else is kept in underscore attributes so pywebview does not try to expose it."""

    def __init__(self, backend=None, db_path: Path | str | None = None, packs=None, proposals=None) -> None:
        from fastapi.testclient import TestClient

        from server.app import create_app
        from engine.tm import DEFAULT_DB

        self._app = create_app(backend=backend, db_path=db_path or DEFAULT_DB, packs=packs, proposals=proposals)
        self._client = TestClient(self._app, raise_server_exceptions=False)
        self._client.__enter__()  # runs the app's startup: loads the model, opens the database

    # ---- called from JavaScript ---------------------------------------------------------------------------------
    def request(self, method: str, path: str, body=None, files=None) -> dict:
        """One API call, in-process. Returns {status, json} for JSON answers, or {status, b64, filename, mime} for
        files (document downloads). `files` (uploads) = {field: {name, b64, type}}; `body` is then the form fields.
        """
        if not path.startswith("/api/"):
            return {"status": 404, "json": {"detail": "only /api/ paths go through the bridge"}}
        kwargs: dict = {}
        if files:
            kwargs["files"] = {field: (f["name"], base64.b64decode(f["b64"]), f.get("type") or None)
                               for field, f in files.items()}
            kwargs["data"] = body or {}
        elif body is not None:
            kwargs["json"] = body
        r = self._client.request(method.upper(), path, **kwargs)
        mime = r.headers.get("content-type", "")
        if mime.startswith("application/json"):
            return {"status": r.status_code, "json": r.json()}
        disposition = r.headers.get("content-disposition", "")
        filename = disposition.split('filename="')[-1].rstrip('"') if 'filename="' in disposition else "download"
        return {"status": r.status_code, "b64": base64.b64encode(r.content).decode("ascii"),
                "filename": filename, "mime": mime}

    def export_phone_pack(self) -> dict:
        """Write every localized bundle and template into web/dist/phone-pack/ (static JSON for the phone)."""
        from scripts.export_phone_pack import export
        return export()

    def close(self) -> None:
        """Stop the in-process app (closes nothing on the network: nothing was opened)."""
        self._client.__exit__(None, None, None)


def check() -> int:
    """Headless self-test: start the in-process app, translate one sentence, print the result."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.perf_counter()
    api = DesktopApi()
    health = api.request("GET", "/api/health")["json"]
    print(f"started in {time.perf_counter() - t0:.1f} s: {health['engine']} · model_loaded={health['model_loaded']}")
    out = api.request("POST", "/api/v2/translate", {"text": "The string is damaged.", "sourceLanguage": "en",
                                                     "targetLanguage": "ml", "context": {"domain": "solar"}})
    print("Phase 2:", json.dumps(out["json"]["text"], ensure_ascii=False), f"{out['json']['metrics']['latencyMs']} ms")
    tpl = api.request("GET", "/api/proposals/templates")["json"]
    print(f"Phase 1: {len(tpl)} templates;", "packs:", [p["locale"] for p in api.request("GET", "/api/packs")["json"]["packs"]
                                                        if p["active"]])
    api.close()
    return 0 if out["status"] == 200 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="LinguaGrid desktop app")
    ap.add_argument("--check", action="store_true", help="no window: start, translate one sentence, exit")
    ap.add_argument("--debug", action="store_true", help="open the WebView2 developer tools")
    args = ap.parse_args()
    if args.check:
        return check()
    if not (DIST / "index.html").exists():
        print("web/dist is missing: run `npm run build` in web/ (LinguaGrid.bat does this for you).")
        return 1
    import webview

    print("LinguaGrid: starting (the model loads on the first translation, about 5 s)...", flush=True)
    api = DesktopApi()
    print("LinguaGrid: ready, opening the window.", flush=True)
    webview.create_window("LinguaGrid — offline localization", str(DIST / "index.html"), js_api=api,
                          width=1400, height=900, min_size=(900, 600), text_select=True)
    # http_server: pywebview's built-in static file server on 127.0.0.1 (a random port) serves web/dist only.
    # private_mode=False + storage_path: keep the UI's localStorage between runs, inside the repo's data/ folder.
    webview.start(http_server=True, private_mode=False, storage_path=str(ROOT / "data" / "webview"),
                  debug=args.debug)
    api.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
