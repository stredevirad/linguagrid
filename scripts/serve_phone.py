"""Static file server for the phone demo. Serves files only: it runs NO translation and never imports the engine.

The hackathon rules allow "a local static file server" that does not execute AI inference. This is that server:
Python's standard http.server, serving
  /               -> web/dist/ (the built web UI; unknown paths such as /m get index.html, like any single-page app)
  /phone-pack/... -> data/phone-pack/ (written by scripts/export_phone_pack.py or the desktop app's button)
Nothing else. There is no /api: the phone page (/m) reads /phone-pack/pack.json and keeps it in localStorage.

Phone demo over USB (a "secure context", so the service worker installs and the page works after unplugging):
  PhoneServer.bat                      (or: .venv\\Scripts\\python scripts\\serve_phone.py)
  adb reverse tcp:8000 tcp:8000
  adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m

tests/test_phone_server.py checks that importing this file loads nothing from engine/ or server/.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
PACK = ROOT / "data" / "phone-pack"
ALWAYS_REVALIDATE = {"index.html", "sw.js", "manifest.webmanifest", "pack.json", "manifest.json"}
EXTRA_TYPES = {".webmanifest": "application/manifest+json", ".js": "text/javascript", ".woff2": "font/woff2",
               ".json": "application/json", ".svg": "image/svg+xml"}


class StaticHandler(http.server.SimpleHTTPRequestHandler):
    """GET/HEAD for files under web/dist and data/phone-pack only. No directory listings, no other methods."""

    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **EXTRA_TYPES}

    def translate_path(self, path: str) -> str:
        """Map a URL to a file inside DIST or PACK; anything else (or a folder) becomes index.html."""
        clean = path.split("?", 1)[0].split("#", 1)[0]
        parts = [p for p in clean.split("/") if p and p not in (".", "..")]
        if parts[:1] == ["phone-pack"]:
            base, rel = PACK, parts[1:]
        else:
            base, rel = DIST, parts
        candidate = base.joinpath(*rel).resolve() if rel else base / "index.html"
        if candidate.is_file() and candidate.is_relative_to(base.resolve()):
            return str(candidate)
        if parts[:1] == ["phone-pack"]:
            return str(PACK / "__missing__")  # a 404, never index.html, so the phone knows the pack is missing
        return str(DIST / "index.html")

    def list_directory(self, path):  # never list folders
        self.send_error(404)
        return None

    def end_headers(self) -> None:
        name = Path(self.translate_path(self.path)).name
        if name in ALWAYS_REVALIDATE or name.startswith("workbox-"):
            self.send_header("Cache-Control", "no-cache")
        elif "/assets/" in self.path:
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        super().end_headers()


def main() -> int:
    ap = argparse.ArgumentParser(description="Static file server for the phone demo (no inference).")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="0.0.0.0", help="0.0.0.0 = also reachable over a hotspot; 127.0.0.1 = USB only")
    args = ap.parse_args()
    if not (DIST / "index.html").exists():
        print("web/dist is missing: run `npm run build` in web/ first.")
        return 1
    if not (PACK / "pack.json").exists():
        print("Note: no phone pack yet (data/phone-pack/pack.json). Run scripts/export_phone_pack.py first.")
    handler = functools.partial(StaticHandler, directory=str(DIST))
    with http.server.ThreadingHTTPServer((args.host, args.port), handler) as httpd:
        print(f"Static phone server (files only, no translation) on http://{args.host}:{args.port}/m  - Ctrl+C stops")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
