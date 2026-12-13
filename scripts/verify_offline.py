"""Offline + "no inference server" proof for the SUBMITTED app (the desktop app's in-process bridge).

What it does
  1. Blocks the internet inside this process (the same guard as scripts/offline_check.py: every lookup or connection
     to a host that is not this machine is refused AND recorded) and also records every socket bind() / listen():
     the engine must never open a port.
  2. Starts app_desktop.DesktopApi - exactly what the desktop window talks to - on a temporary COPY of
     data/linguagrid.db, and runs the whole demo through DesktopApi.request(): health; translate raw / no_glossary /
     full; app JSON sync; chat replay with auto-detect; template renders (no model call); a Word and an HTML document
     (base64 upload + download, as the window does it); the phone-pack export.
  3. Checks the static side: web/dist has no external URL, and scripts/serve_phone.py (the phone's static server)
     imports nothing from engine/ or server/.
  Writes the table to evidence/verify_offline.txt. Exit code 0 = everything passed.

The pywebview window itself adds one listener: its built-in static file server for web/dist on 127.0.0.1 (random
port). It serves files only; it is not started here because no window is opened.

Run:  .venv\\Scripts\\python scripts\\verify_offline.py     (about 2-4 minutes on the laptop: real model)
"""
from __future__ import annotations

import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Importing offline_check installs its network guard before anything from engine/ or server/ is loaded.
from scripts import offline_check as oc  # noqa: E402

LISTENERS: list[str] = []   # real listeners: a server socket someone could connect to
SOCKETPAIRS: list[str] = []  # Python's socket.socketpair() on Windows: a loopback listen that is connected and
                             # closed at once (asyncio uses it internally as a wake-up pipe) - not a server
_real_bind, _real_listen = socket.socket.bind, socket.socket.listen


def _inside_socketpair() -> bool:
    import inspect
    return any(f.function in ("socketpair", "_fallback_socketpair") and f.filename.replace("\\", "/").endswith("/socket.py")
               for f in inspect.stack()[2:12])


def guarded_bind(self, address):
    (SOCKETPAIRS if _inside_socketpair() else LISTENERS).append(f"bind {address}")
    return _real_bind(self, address)


def guarded_listen(self, *args):
    (SOCKETPAIRS if _inside_socketpair() else LISTENERS).append(f"listen {self.getsockname()}")
    return _real_listen(self, *args)


socket.socket.bind = guarded_bind
socket.socket.listen = guarded_listen

import base64  # noqa: E402
import json  # noqa: E402
import sqlite3  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402

from app_desktop import DesktopApi  # noqa: E402
from engine.tm import DEFAULT_DB  # noqa: E402

check, results = oc.check, oc.results
SAMPLES, DOCX, TARGETS, CUSTOMER = oc.SAMPLES, oc.DOCX, oc.TARGETS, oc.CUSTOMER


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    oc.guard_self_test()
    tmp = Path(tempfile.mkdtemp(prefix="linguagrid-verify-"))
    db = tmp / "linguagrid.db"
    if DEFAULT_DB.exists():
        with sqlite3.connect(DEFAULT_DB) as src, sqlite3.connect(db) as dst:
            src.backup(dst)
    print(f"Network blocked in this process. Working on a copy of the database: {db}", flush=True)

    t0 = time.perf_counter()
    api = DesktopApi(db_path=db)
    results.append(("desktop app start: load + warm up MADLAD in-process", not oc.ATTEMPTS,
                    f"{time.perf_counter() - t0:.1f} s", time.perf_counter() - t0))

    def call(method, path, body=None, files=None):
        r = api.request(method, path, body, files)
        assert 200 <= r["status"] < 300, f"{method} {path} -> {r['status']}: {r.get('json')}"
        return r.get("json", r)

    @check("bridge: GET /api/health")
    def _():
        h = call("GET", "/api/health")
        assert h["model_loaded"] and h["offline"] is True
        return f"{h['engine']} · glossary {h['glossary_version']}"

    for mode in ("raw", "no_glossary", "full"):
        @check(f"bridge: translate mode={mode} (en -> 5 languages)")
        def _(mode=mode):
            out = call("POST", "/api/translate", {"text": CUSTOMER, "source": "en", "targets": TARGETS,
                                                  "mode": mode})["targets"]
            if mode != "raw":
                lost = [lang for lang in TARGETS if "{{customer}}" not in out[lang]["text"]]
                assert not lost, f"{{{{customer}}}} lost in {lost}"
            else:
                broken = [lang for lang in TARGETS if "{{customer}}" not in out[lang]["text"]]
                return f"raw model broke {{{{customer}}}} in {len(broken)}/5: {broken}"
            return "ml: " + out["ml"]["text"][:60]

    @check("bridge: app JSON sync (field_app)")
    def _():
        data = json.loads((SAMPLES / "field_app.en.json").read_text(encoding="utf-8"))
        out = call("POST", "/api/localize/json", {"data": data, "source": "en", "targets": TARGETS})["targets"]
        return "; ".join(f"{k}: {len(v['translated_keys'])} new, {len(v['reused_keys'])} reused"
                         for k, v in out.items())

    @check("bridge: chat replay with auto-detect")
    def _():
        session = json.loads((SAMPLES / "chat_session.json").read_text(encoding="utf-8"))
        detected, owner_lang = [], "ml"
        for m in session["messages"]:
            if m["role"] == "owner":
                r = call("POST", "/api/chat/translate", {"message": m["text"], "from": "auto", "to": "en"})
                owner_lang = r["detected"]
                detected.append(owner_lang)
            else:
                r = call("POST", "/api/chat/translate", {"message": m["text"], "from": "en", "to": owner_lang})
            assert r["text"].strip()
        assert detected == ["ml", "ml", "hi", "sw"], detected
        return f"owner languages detected: {detected}"

    @check("bridge: template renders, no model call")
    def _():
        before = call("GET", "/api/health")["model_calls"]
        done = 0
        for t in call("GET", "/api/templates"):
            for lang in ("ml", "ar", "hi"):
                if lang in t["localized"]:
                    call("POST", f"/api/templates/{t['id']}/render", {"lang": lang})
                    done += 1
        assert done, "no localized template (run scripts/prepare_demo.py)"
        assert call("GET", "/api/health")["model_calls"] == before
        return f"{done} renders, 0 model calls"

    def run_document(path: Path) -> str:
        files = {"file": {"name": path.name, "b64": base64.b64encode(path.read_bytes()).decode(), "type": ""}}
        job_id = call("POST", "/api/documents", {"targets": "ml,ar", "source": "en"}, files)["job_id"]
        job = call("GET", f"/api/documents/{job_id}")
        assert job["status"] == "done", job.get("error")
        sizes = []
        for lang in ("ml", "ar"):
            d = api.request("GET", f"/api/documents/{job_id}/{lang}")
            assert d["status"] == 200 and d["b64"]
            sizes.append(f"{d['filename']} {len(base64.b64decode(d['b64']))} B")
        return ", ".join(sizes)

    @check("bridge: document HTML -> ml, ar (base64 up/down)")
    def _():
        return run_document(SAMPLES / "maintenance_quote.template.html")

    @check("bridge: document Word -> ml, ar (base64 up/down)")
    def _():
        return run_document(DOCX)

    @check("phone pack export (static JSON, no model call)")
    def _():
        from scripts.export_phone_pack import export
        before = call("GET", "/api/health")["model_calls"]
        r = export(db, tmp / "phone-pack")
        assert r["bundles"] >= 2 and r["templates"] >= 1, r
        assert call("GET", "/api/health")["model_calls"] == before
        return f"{r['bundles']} bundles, {r['templates']} templates"

    api.close()

    @check("no socket bound or listening in the engine process")
    def _():
        assert not LISTENERS, LISTENERS[:5]
        note = f" (+{len(SOCKETPAIRS) // 2} internal socketpair wake-up pipe(s) of asyncio, not servers)" \
            if SOCKETPAIRS else ""
        return "0 server sockets during the whole run" + note

    @check("phone server imports nothing from engine/ or server/")
    def _():
        code = ("import sys; sys.path.insert(0, r'%s'); import scripts.serve_phone; "
                "print([m for m in sys.modules if m.split('.')[0] in ('engine','server','ctranslate2','fastapi')])"
                % ROOT)
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        assert out.returncode == 0 and out.stdout.strip() == "[]", out.stdout + out.stderr
        return "serve_phone.py: static files only"

    @check("web/dist: no external http(s) asset/CDN URL")
    def _():
        assert oc.DIST.exists(), "web/dist not built"
        problems, allowed = oc.scan_dist()
        assert not problems, "; ".join(problems[:5])
        return "clean"

    width = max(len(r[0]) for r in results)
    lines = [f"verify_offline.py - {time.strftime('%Y-%m-%d %H:%M')} - network blocked, desktop bridge, real model",
             "", f"{'check'.ljust(width)}  result  time    detail", "-" * (width + 60)]
    for name, ok, detail, secs in results:
        lines.append(f"{name.ljust(width)}  {'PASS' if ok else 'FAIL'}    {secs:5.1f}s  {detail}")
    failed = [r for r in results if not r[1]]
    lines += ["", f"blocked network attempts: {len(oc.ATTEMPTS)}; server sockets: {len(LISTENERS)}; "
              f"socketpair internals: {len(SOCKETPAIRS)}",
              "OFFLINE OK - no inference server" if not failed else f"{len(failed)} CHECK(S) FAILED"]
    text = "\n".join(lines) + "\n"
    (ROOT / "evidence" / "verify_offline.txt").write_text(text, encoding="utf-8")
    print(text)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
