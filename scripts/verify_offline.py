"""Offline + "no inference server" proof for the SUBMITTED app (the desktop app's in-process bridge).

What it does
  1. Blocks the internet inside this process (the same guard as scripts/offline_check.py: every lookup or connection
     to a host that is not this machine is refused AND recorded) and also records every socket bind() / listen():
     the engine must never open a port.
  2. Starts app_desktop.DesktopApi - exactly what the desktop window talks to - on a temporary COPY of
     data/linguagrid.db (and temporary pack / proposal folders), and runs the Challenge 1 flows through
     DesktopApi.request(): Phase 2 translate in 4 directions, the T04 contrast, Phase 1 localize + render with the
     model unloaded, removing the ml pack while hi keeps working.
  3. Checks the static side: web/dist has no external URL, and scripts/serve_phone.py (the phone's static server)
     imports nothing from engine/ or server/.
  Writes the table to evidence/verify_offline.txt. Exit code 0 = everything passed.

The pywebview window itself adds one listener: its built-in static file server for web/dist on 127.0.0.1 (random
port). It serves files only; it is not started here because no window is opened.

Run:  .venv\\Scripts\\python scripts\\verify_offline.py     (about 30 s: real model)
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

    # temporary copies: packs (so "remove ml" does not touch the real install) and the proposal store

    from engine.packs import PackManager
    from engine.proposals import ProposalStore
    packs = PackManager(source_dir=ROOT / "packs", install_dir=tmp / "packs" / "installed")
    packs.ensure_defaults()
    store = ProposalStore(root=tmp / "proposals")
    t0 = time.perf_counter()
    api = DesktopApi(db_path=db, packs=packs, proposals=store)
    results.append(("desktop app start (engine in-process, model loads lazily)", not oc.ATTEMPTS,
                    f"{time.perf_counter() - t0:.1f} s", time.perf_counter() - t0))

    def call(method, path, body=None, files=None):
        r = api.request(method, path, body, files)
        assert 200 <= r["status"] < 300, f"{method} {path} -> {r['status']}: {r.get('json')}"
        return r.get("json", r)

    @check("bridge: GET /api/health")
    def _():
        h = call("GET", "/api/health")
        assert h["model_loaded"] and h["offline"] is True
        return h["engine"]

    evaluation = ROOT / "sample_content" / "evaluation" / "texts"
    for src, tgt in (("en", "ml"), ("ml", "en"), ("en", "hi"), ("hi", "en")):
        @check(f"Phase 2: translate {src} -> {tgt} (T02 source, uncached)")
        def _(src=src, tgt=tgt):
            text = (evaluation / f"T02_{src}.txt").read_text(encoding="utf-8").strip()
            r = call("POST", "/api/v2/translate", {"text": text, "sourceLanguage": src, "targetLanguage": tgt,
                                                   "context": {"domain": "battery_management"}})
            assert r["text"].strip() and r["metrics"]["cached"] is False
            errors = [w["type"] for w in r["warnings"] if w["severity"] == "error"]
            return f"{r['metrics']['latencyMs']:.0f} ms, safeguard errors: {errors or 'none'}"

    @check("Phase 2: T04 context contrast (solar vs sewing, ml)")
    def _():
        s = "The string is damaged. Inspect it before continuing."
        solar = call("POST", "/api/v2/translate", {"text": s, "sourceLanguage": "en", "targetLanguage": "ml",
                                                   "context": {"domain": "solar"}})["text"]
        sewing = call("POST", "/api/v2/translate", {"text": s, "sourceLanguage": "en", "targetLanguage": "ml",
                                                    "context": {"domain": "general", "hint": "sewing"}})["text"]
        assert solar != sewing and "നൂ" in sewing and "സ്ട്രിങ" in solar, (solar, sewing)
        return "solar: PV string / sewing: thread"

    @check("Phase 1: localize a proposal (ml), then render another customer after unloading the model")
    def _():
        call("POST", "/api/proposals/localize", {"templateId": "annual_maintenance", "locale": "ml"})
        call("POST", "/api/model/unload")
        before = call("GET", "/api/model")["calls"]
        out = call("POST", "/api/proposals/render", {"templateId": "annual_maintenance", "locale": "ml",
                                                     "customerId": "DEMO-C-010"})
        assert call("GET", "/api/model")["calls"] == before and not call("GET", "/api/model")["loaded"]
        total = next(b for b in out["blocks"] if b["type"] == "totals")["lines"][-1]["value"]
        return f"rendered with 0 model calls, model unloaded; total {total}"

    @check("Packs: remove ml -> hi still works both ways, no network")
    def _():
        r = call("DELETE", "/api/packs/ml")
        assert r["assetsKept"] == ["en-indic", "indic-en"]
        miss = call("POST", "/api/v2/translate", {"text": "Hello.", "sourceLanguage": "en", "targetLanguage": "ml"})
        assert miss["warnings"][0]["type"] == "pack_missing"
        for src, tgt, text in (("en", "hi", "Alarm 039 is active."), ("hi", "en", "अलार्म 039 सक्रिय है।")):
            assert call("POST", "/api/v2/translate", {"text": text, "sourceLanguage": src,
                                                      "targetLanguage": tgt})["text"].strip()
        assert store.variant("annual_maintenance", "ml") is not None  # saved variant kept
        return "ml: explicit pack_missing warning; hi: en<->hi OK; ml variant kept"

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
