"""Offline proof: run the whole demo flow with the internet blocked inside this process, then print a pass/fail table.

What it does
  1. Installs a network guard BEFORE anything from engine/ or server/ is imported: socket.create_connection,
     socket.socket.connect / connect_ex and socket.getaddrinfo refuse every host that is not this machine
     (localhost, 127.x, ::1). Every refused attempt is also RECORDED, so a library that catches the error and
     carries on quietly still makes the check fail.
  2. Starts the real server (create_app: loads + warms the MADLAD model) on a temporary COPY of data/linguagrid.db,
     so the demo data is never changed, and drives it with FastAPI's TestClient (in-process, no real socket):
     health; translate in raw / no_glossary / full (+ confidence); app JSON (one language forced to re-translate);
     chat replay with auto-detect; template render in ml/ar/hi (+ Arabic-Indic digits); an HTML page and a Word
     file through the document jobs; the offline /docs page; / and /m.
  3. Scans web/dist (what the browser and the phone load) for any http:// or https:// URL. Only the XML
     namespace names of www.w3.org and two known text-only strings are allowed (listed with their reason below);
     anything else fails. Protocol-relative src/href/url("//...") references fail too.

Run:  .venv\\Scripts\\python scripts\\offline_check.py      (exit code 0 = everything passed; about 30-60 s)
"""
from __future__ import annotations

import ipaddress
import socket
import sys
import time

# ---- 1. the network guard (must run before engine/server are imported) ------------------------------------------
ATTEMPTS: list[str] = []  # every blocked attempt, "how -> host"
_real_create_connection = socket.create_connection
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_getaddrinfo = socket.getaddrinfo


def is_local(host) -> bool:
    """True for this machine only: localhost, 127.0.0.0/8, ::1 (and an empty host = bind to all, not a connection)."""
    if host is None:
        return True
    host = host.decode() if isinstance(host, bytes) else str(host)
    host = host.strip("[]").lower()
    if host in ("", "localhost", "localhost.localdomain"):
        return True
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


def _blocked(how: str, host) -> OSError:
    ATTEMPTS.append(f"{how} -> {host}")
    return OSError(f"offline_check: network access to {host!r} is blocked")


def guarded_create_connection(address, *args, **kwargs):
    if not is_local(address[0]):
        raise _blocked("socket.create_connection", address[0])
    return _real_create_connection(address, *args, **kwargs)


def guarded_connect(self, address):
    if isinstance(address, tuple) and not is_local(address[0]):
        raise _blocked("socket.connect", address[0])
    return _real_connect(self, address)


def guarded_connect_ex(self, address):
    if isinstance(address, tuple) and not is_local(address[0]):
        raise _blocked("socket.connect_ex", address[0])
    return _real_connect_ex(self, address)


def guarded_getaddrinfo(host, *args, **kwargs):
    if not is_local(host):
        raise _blocked("socket.getaddrinfo", host)
    return _real_getaddrinfo(host, *args, **kwargs)


socket.create_connection = guarded_create_connection
socket.socket.connect = guarded_connect
socket.socket.connect_ex = guarded_connect_ex
socket.getaddrinfo = guarded_getaddrinfo

# ---- only now: the app ----------------------------------------------------------------------------------------------
import json  # noqa: E402
import re  # noqa: E402
import sqlite3  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from server.app import DEFAULT_DB, DIST, create_app  # noqa: E402

SAMPLES = ROOT / "sample_content"
DOCX = ROOT / "tests" / "fixtures" / "sample_report.docx"
TARGETS = ["hi", "ml", "ta", "ar", "sw"]
CUSTOMER = ("Hello {{customer}}, SolYield detected a fault on your Sungrow inverter. "
            "Today's plant yield was 412.5 kWh.")

# URLs that may appear in web/dist because the browser never loads them:
ALLOWED_URL_PREFIXES = {
    "http://www.w3.org/": "XML namespace name (SVG, XLink, MathML, xml:) - an identifier, never fetched",
}
ALLOWED_URLS = {
    "https://react.dev/errors/": "React's production error text (console message link), never fetched",
    "https://bit.ly/wb-precache": "Workbox error-message text inside the service worker, never fetched",
}

results: list[tuple[str, bool, str, float]] = []  # (check, passed, detail, seconds)


def check(name: str):
    """Decorator: run a check, record pass/fail + time; an exception is a failure with its message."""
    def wrap(fn):
        attempts_before = len(ATTEMPTS)
        t0 = time.perf_counter()
        try:
            detail = fn() or ""
            ok = True
        except AssertionError as e:
            ok, detail = False, str(e) or "assertion failed"
        except Exception as e:  # noqa: BLE001 - every failure must show up in the table, not as a traceback
            ok, detail = False, f"{type(e).__name__}: {e}"
        new = ATTEMPTS[attempts_before:]
        if new:
            ok, detail = False, f"tried the network: {new[:3]}"
        results.append((name, ok, detail, time.perf_counter() - t0))
        return fn
    return wrap


def segments_clean(target: dict) -> bool:
    return all(not s["needs_review"] for s in target["segments"])


def scan_dist() -> tuple[list[str], list[str]]:
    """(problems, allowed notes) for every URL in web/dist."""
    problems, allowed = [], set()
    url_re = re.compile(r"""https?://[^\s"'`()<>\\]+""")
    proto_relative = re.compile(r"""(?:\b(?:src|href)\s*=\s*["']|url\(\s*["']?)//[^/]""", re.I)
    for f in sorted(DIST.rglob("*")):
        if not f.is_file() or f.suffix in (".woff", ".woff2", ".png", ".ico"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(DIST).as_posix()
        for url in url_re.findall(text):
            prefix = next((p for p in ALLOWED_URL_PREFIXES if url.startswith(p)), None)
            if prefix:
                allowed.add(f"{prefix}*  ({ALLOWED_URL_PREFIXES[prefix]})")
            elif url in ALLOWED_URLS:
                allowed.add(f"{url}  ({ALLOWED_URLS[url]})")
            else:
                problems.append(f"{rel}: {url}")
        for m in proto_relative.finditer(text):
            problems.append(f"{rel}: protocol-relative URL near {text[m.start():m.end() + 30]!r}")
    return problems, sorted(allowed)


def guard_self_test() -> None:
    """Prove the guard works: a lookup and a connection to an internet host must both be refused (and recorded);
    the two test attempts are then removed from the record."""
    start = len(ATTEMPTS)
    for attempt in (lambda: socket.getaddrinfo("example.com", 443),
                    lambda: socket.create_connection(("93.184.215.14", 443), timeout=1)):
        try:
            attempt()
        except OSError:
            continue
        raise SystemExit("offline_check: the network guard did NOT block a test connection - stopping")
    assert len(ATTEMPTS) == start + 2
    del ATTEMPTS[start:]
    results.append(("network guard self-test (example.com refused)", True, "lookup + connect both refused", 0.0))


def main() -> int:
    guard_self_test()
    tmp = Path(tempfile.mkdtemp(prefix="linguagrid-offline-"))
    db = tmp / "linguagrid.db"
    if DEFAULT_DB.exists():  # SQLite backup = a consistent copy even if the server is running right now
        with sqlite3.connect(DEFAULT_DB) as src, sqlite3.connect(db) as dst:
            src.backup(dst)
    print(f"Network blocked in this process. Working on a copy of the database: {db}")

    t0 = time.perf_counter()
    with TestClient(create_app(db_path=db)) as c:
        results.append(("server start: load + warm up MADLAD, open TM/bundles/templates", not ATTEMPTS[:],
                        "" if not ATTEMPTS else f"tried the network: {ATTEMPTS[:3]}", time.perf_counter() - t0))

        @check("GET /api/health")
        def _():
            h = c.get("/api/health").json()
            assert h["model_loaded"], "model not loaded (run scripts/setup_models.py while online)"
            assert h["offline"] is True
            return f"{h['engine']} · glossary {h['glossary_version']}"

        for mode in ("raw", "no_glossary", "full"):
            @check(f"translate, mode={mode} (en -> 5 languages)")
            def _(mode=mode):
                r = c.post("/api/translate", json={"text": CUSTOMER, "source": "en", "targets": TARGETS,
                                                   "mode": mode})
                assert r.status_code == 200, r.text
                out = r.json()["targets"]
                assert set(out) == set(TARGETS)
                if mode != "raw":
                    lost = [lang for lang in TARGETS if "{{customer}}" not in out[lang]["text"]]
                    assert not lost, f"{{{{customer}}}} lost in {lost}"
                return "ml: " + out["ml"]["text"][:60]

        @check("translate full + confidence (back-translation, chrF)")
        def _():
            r = c.post("/api/translate", json={"text": CUSTOMER, "source": "auto", "targets": ["ml", "ar"],
                                               "mode": "full", "confidence": True}).json()
            assert r["source"] == "en"
            scores = [s["confidence"] for t in r["targets"].values() for s in t["segments"]]
            assert all(isinstance(x, (int, float)) for x in scores), scores
            return f"confidence {scores}"

        @check("app JSON: field_app sync (sw forced to re-translate)")
        def _():
            data = json.loads((SAMPLES / "field_app.en.json").read_text(encoding="utf-8"))
            r = c.post("/api/localize/json", json={"data": data, "source": "en", "targets": TARGETS,
                                                   "existing_targets": {"sw": {}}})
            assert r.status_code == 200, r.text
            out = r.json()["targets"]
            assert out["sw"]["translated_keys"], "sw was not re-translated"
            bundle = c.get("/api/bundles/ar").json()
            assert bundle, "no saved Arabic bundle"
            return (f"sw translated {len(out['sw']['translated_keys'])} keys; "
                    f"ml reused {len(out['ml']['reused_keys'])}")

        @check("chat replay with auto-detect (script + word lists, no model)")
        def _():
            session = json.loads((SAMPLES / "chat_session.json").read_text(encoding="utf-8"))
            detected, owner_lang = [], "ml"
            for m in session["messages"]:
                if m["role"] == "owner":
                    r = c.post("/api/chat/translate", json={"message": m["text"], "from": "auto", "to": "en"}).json()
                    owner_lang = r["detected"]
                    detected.append(owner_lang)
                else:
                    r = c.post("/api/chat/translate", json={"message": m["text"], "from": "en",
                                                            "to": owner_lang}).json()
                assert r["text"].strip(), "empty translation"
            assert detected == ["ml", "ml", "hi", "sw"], detected
            return f"owner languages detected: {detected}"

        @check("template render: 3 templates x ml/ar/hi, no model call")
        def _():
            before = c.get("/api/health").json()["model_calls"]
            templates = c.get("/api/templates").json()
            done = 0
            for t in templates:
                for lang in ("ml", "ar", "hi"):
                    if lang in t["localized"]:
                        r = c.post(f"/api/templates/{t['id']}/render", json={"lang": lang})
                        assert r.status_code == 200, r.text
                        done += 1
            r = c.post(f"/api/templates/{templates[0]['id']}/render", json={"lang": "ar", "arabic_digits": True})
            assert r.status_code in (200, 409)
            assert done, "no localized template in the database (localize them in the Templates tab first)"
            after = c.get("/api/health").json()["model_calls"]
            assert after == before, f"render called the model ({after - before} calls)"
            return f"{done} renders, 0 model calls"

        def run_document(path: Path) -> str:
            with path.open("rb") as f:
                r = c.post("/api/documents", files={"file": (path.name, f)}, data={"targets": "ml,ar"})
            assert r.status_code == 200, r.text
            job_id = r.json()["job_id"]
            for _ in range(600):
                job = c.get(f"/api/documents/{job_id}").json()
                if job["status"] in ("done", "error"):
                    break
                time.sleep(0.2)
            assert job["status"] == "done", job.get("error") or job["status"]
            sizes = []
            for lang in ("ml", "ar"):
                d = c.get(f"/api/documents/{job_id}/{lang}")
                assert d.status_code == 200 and d.content
                sizes.append(f"{lang} {len(d.content)} B")
            return ", ".join(sizes)

        @check("document: HTML (maintenance quote) -> ml, ar")
        def _():
            return run_document(SAMPLES / "maintenance_quote.template.html")

        @check("document: Word (sample_report.docx) -> ml, ar")
        def _():
            return run_document(DOCX)

        @check("GET /docs works offline (local Swagger UI)")
        def _():
            page = c.get("/docs").text
            assert not re.findall(r"https?://", page), "the /docs page refers to an online URL"
            assert c.get("/static/swagger/swagger-ui-bundle.js").status_code == 200
            return "no http(s) URL in the page"

        @check("GET / and /m serve the built web UI")
        def _():
            assert (DIST / "index.html").exists(), "web/dist not built: cd web; npm run build"
            for path in ("/", "/m"):
                r = c.get(path)
                assert r.status_code == 200 and '<div id="root">' in r.text, path
            assert c.get("/sw.js").status_code == 200, "no service worker in web/dist"
            return "index.html + sw.js"

    @check("web/dist: no external http(s) asset/CDN URL")
    def _():
        assert DIST.exists(), "web/dist not built"
        problems, allowed = scan_dist()
        assert not problems, "; ".join(problems[:5])
        return "allowed (never fetched): " + " | ".join(allowed)

    @check("web/dist: every .woff2 font is in the service-worker precache")
    def _():
        fonts = {p.name for p in (DIST / "assets").glob("*.woff2")}
        sw = (DIST / "sw.js").read_text(encoding="utf-8")
        missing = sorted(f for f in fonts if f not in sw)
        assert fonts, "no .woff2 fonts in web/dist/assets"
        assert not missing, f"{len(missing)} fonts not precached, e.g. {missing[:2]}"
        return f"{len(fonts)}/{len(fonts)} .woff2 precached"

    # ---- the table ----
    width = max(len(r[0]) for r in results)
    print()
    print(f"{'check'.ljust(width)}  result  time    detail")
    print("-" * (width + 60))
    for name, ok, detail, secs in results:
        print(f"{name.ljust(width)}  {'PASS' if ok else 'FAIL'}    {secs:5.1f}s  {detail}")
    print("-" * (width + 60))
    failed = [r for r in results if not r[1]]
    print(f"Blocked network attempts: {len(ATTEMPTS)}" + (f" -> {ATTEMPTS}" if ATTEMPTS else ""))
    print(f"{len(results) - len(failed)}/{len(results)} passed" + (" - OFFLINE OK" if not failed else " - FAILED"))
    return 1 if failed or ATTEMPTS else 0


if __name__ == "__main__":
    sys.exit(main())
