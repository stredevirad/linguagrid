"""Step 3 (compliance): the desktop app's in-process bridge, the static phone pack and the static phone server.

The rules forbid a local server that runs AI inference. These tests prove: (1) the desktop bridge reaches every kind
of API call with no socket, (2) the phone pack is plain files made without a model call, (3) the phone server serves
files only and never even imports the engine. Fake model, temporary database.
"""
from __future__ import annotations

import base64
import json
import shutil
import socket
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

from app_desktop import DesktopApi
from engine import glossary, pipeline
from engine.paths import data_file
from engine.tm import TranslationMemory
from scripts import export_phone_pack, serve_phone
from tests.conftest import FakeBackend

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """A copy of the live glossary and an empty shared TM, like tests/test_server.py."""
    copy = tmp_path / "glossary.csv"
    shutil.copyfile(data_file("glossary.csv"), copy)
    monkeypatch.setattr(glossary, "default_path", lambda: copy)
    monkeypatch.setattr(glossary, "_glossary", None)
    monkeypatch.setattr(pipeline, "_default_tm", TranslationMemory(tmp_path / "shared.db"))


@pytest.fixture
def desktop(tmp_path):
    api = DesktopApi(backend=FakeBackend(lambda t, c: "ML:" + t), db_path=tmp_path / "lg.db")
    yield api
    api.close()


def test_bridge_answers_api_calls_in_process(desktop):
    health = desktop.request("GET", "/api/health")
    assert health["status"] == 200 and health["json"]["model_loaded"] is True
    r = desktop.request("POST", "/api/translate", {"text": "Hello {{customer}}.", "source": "en", "targets": ["ml"]})
    assert r["status"] == 200
    assert r["json"]["targets"]["ml"]["text"].count("{{customer}}") == 1
    assert desktop.request("GET", "/api/templates/9999")["status"] == 404
    assert desktop.request("GET", "/index.html")["status"] == 404  # only /api/ goes through the bridge


def test_bridge_upload_and_download_use_base64(desktop):
    md = b"# Weekly report\n\nYour site generated **412.5 kWh** today.\n"
    files = {"file": {"name": "report.md", "b64": base64.b64encode(md).decode(), "type": "text/markdown"}}
    r = desktop.request("POST", "/api/documents", {"targets": "ml", "source": "en"}, files)
    assert r["status"] == 200, r
    job = desktop.request("GET", f"/api/documents/{r['json']['job_id']}")["json"]
    assert job["status"] == "done", job
    dl = desktop.request("GET", job["results"]["ml"]["download_url"])
    assert dl["status"] == 200 and dl["filename"] == "report.ml.md" and dl["mime"].startswith("text/markdown")
    assert "412.5 kWh" in base64.b64decode(dl["b64"]).decode("utf-8")


def test_bridge_opens_no_listening_socket(desktop, monkeypatch):
    """Inference through the bridge must not bind or listen on any port."""
    calls = []
    monkeypatch.setattr(socket.socket, "bind", lambda self, *a: calls.append(("bind", a)))
    monkeypatch.setattr(socket.socket, "listen", lambda self, *a: calls.append(("listen", a)))
    r = desktop.request("POST", "/api/translate", {"text": "Inverter offline.", "source": "en", "targets": ["ar"]})
    assert r["status"] == 200 and calls == []


def test_phone_pack_is_static_files_made_without_the_model(desktop, tmp_path):
    db = tmp_path / "lg.db"
    desktop.request("POST", "/api/localize/json", {"data": {"home": {"title": "Site online"}}, "source": "en",
                                                   "targets": ["ml", "ar"]})
    out = tmp_path / "pack"
    r = export_phone_pack.export(db, out)
    assert r["bundles"] == 3  # en + ml + ar
    pack = json.loads((out / "pack.json").read_text(encoding="utf-8"))
    assert pack["bundles"]["ml"]["home"]["title"] == "ML:Site online"
    assert {t["name"] for t in pack["templates"]}  # the three sample templates (docx ones left out)
    assert json.loads((out / "bundles" / "ar.json").read_text(encoding="utf-8")) == pack["bundles"]["ar"]
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8"))["build"] == pack["build"]


def test_phone_server_never_imports_the_engine():
    code = ("import sys; sys.path.insert(0, r'%s'); import scripts.serve_phone; "
            "bad = [m for m in sys.modules if m.split('.')[0] in ('engine', 'server', 'ctranslate2', "
            "'sentencepiece', 'fastapi')]; print(bad)") % ROOT
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"


def test_phone_server_serves_files_and_nothing_else(tmp_path, monkeypatch):
    dist, pack = tmp_path / "dist", tmp_path / "pack"
    (dist / "assets").mkdir(parents=True)
    pack.mkdir()
    (dist / "index.html").write_text("<html>app</html>", encoding="utf-8")
    (dist / "assets" / "a.js").write_text("x", encoding="utf-8")
    (pack / "pack.json").write_text('{"bundles": {}}', encoding="utf-8")
    monkeypatch.setattr(serve_phone, "DIST", dist)
    monkeypatch.setattr(serve_phone, "PACK", pack)
    import functools
    import http.server
    handler = functools.partial(serve_phone.StaticHandler, directory=str(dist))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        get = lambda p: urllib.request.urlopen(base + p, timeout=5)  # noqa: E731
        assert get("/m").read() == b"<html>app</html>"                 # SPA route -> index.html
        assert get("/phone-pack/pack.json").read() == b'{"bundles": {}}'
        assert get("/phone-pack/pack.json").headers["Cache-Control"] == "no-cache"
        assert get("/assets/a.js").headers["Cache-Control"].startswith("public")
        for bad in ("/phone-pack/missing.json", "/phone-pack/../dist/index.html"):
            with pytest.raises(urllib.error.HTTPError) as e:
                get(bad)
            assert e.value.code == 404
        with pytest.raises(urllib.error.HTTPError) as e:  # no POST: there is no API to call
            urllib.request.urlopen(urllib.request.Request(base + "/api/translate", data=b"{}", method="POST"),
                                   timeout=5)
        assert e.value.code == 501
    finally:
        httpd.shutdown()


def test_bridge_carries_challenge_routes(tmp_path, packs):
    """The desktop window's in-process bridge reaches the Phase 1 / Phase 2 / Packs routes (no socket)."""
    from engine.proposals import ProposalStore
    api = DesktopApi(backend=FakeBackend(lambda t, c: t), db_path=tmp_path / "lg.db", packs=packs,
                     proposals=ProposalStore(root=tmp_path / "p"))
    r = api.request("POST", "/api/v2/translate", {"text": "The string is damaged.", "sourceLanguage": "en",
                                                  "targetLanguage": "ml", "context": {"domain": "solar"}})
    assert r["status"] == 200 and r["json"]["segments"][0]["prepared"] == "The PV string is damaged."
    assert api.request("POST", "/api/proposals/localize", {"templateId": "asset_care", "locale": "hi"})["status"] == 200
    assert api.request("POST", "/api/model/unload")["status"] == 200
    r = api.request("POST", "/api/proposals/render", {"templateId": "asset_care", "locale": "hi",
                                                      "customerId": "DEMO-C-003"})
    assert r["status"] == 200 and r["json"]["blocks"]
    assert api.request("DELETE", "/api/packs/ml")["status"] == 200
    r = api.request("POST", "/api/v2/translate", {"text": "Hello.", "sourceLanguage": "hi", "targetLanguage": "en"})
    assert r["status"] == 200
