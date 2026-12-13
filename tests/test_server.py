"""P5a: the HTTP API (server/app.py) with FastAPI's TestClient.

Every test builds its own app on a temporary SQLite file with a fake model, and a COPY of the live glossary, so
nothing here can change data/linguagrid.db or data/glossary.csv. The live data/seed_tm.csv is loaded (read-only),
like the real server does. "Restarting the server" = a second create_app on the same database file.
Tests marked slow use the real MADLAD model.
"""
from __future__ import annotations

import io
import json
import re
import shutil
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

from engine import glossary, pipeline
from engine.paths import data_file
from engine.tm import TranslationMemory
from server import app as server
from server.app import create_app
from tests.conftest import FakeBackend

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "sample_content"
DOCX_FIXTURE = ROOT / "tests" / "fixtures" / "sample_report.docx"
TARGETS = ["hi", "ml", "ta", "ar", "sw"]
CUSTOMER = "Hello {{customer}}, SolYield detected a fault on your Sungrow inverter. A technician will visit on %s."


def like_model(text: str, call: int) -> str:
    """A fake model that misbehaves like the real one: it translates placeholder NAMES. Markers like [0] survive
    (upper-casing keeps them), so anything protected comes back unchanged."""
    return "ML:" + text.replace("{{customer}}", "{{ഉപഭോക്താവ്}}").upper()


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """A copy of the live glossary, and a shared TM that must stay empty (the server must pass its own TM
    everywhere; nothing may fall back to the shared one in data/linguagrid.db)."""
    copy = tmp_path / "glossary.csv"
    shutil.copyfile(data_file("glossary.csv"), copy)
    monkeypatch.setattr(glossary, "default_path", lambda: copy)
    monkeypatch.setattr(glossary, "_glossary", None)
    shared = TranslationMemory(tmp_path / "shared-must-stay-empty.db")
    monkeypatch.setattr(pipeline, "_default_tm", shared)
    live_glossary = data_file("glossary.csv").read_bytes()
    yield copy
    assert shared.count() == 0, "an endpoint used the shared TM instead of the app's own"
    assert data_file("glossary.csv").read_bytes() == live_glossary, "a test changed the live glossary"


@pytest.fixture
def db(tmp_path) -> Path:
    return tmp_path / "linguagrid.db"


@pytest.fixture
def fake() -> FakeBackend:
    return FakeBackend(like_model)


def start(db: Path, backend) -> TestClient:
    """A running server (the lifespan runs inside `with`)."""
    return TestClient(create_app(backend=backend, db_path=db))


def seed_rows() -> list[dict]:
    import csv
    with data_file("seed_tm.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---- health, CORS, web UI ------------------------------------------------------------------------------------------
def test_health_says_offline_and_model_loaded(db, fake, isolated):
    with start(db, fake) as c:
        h = c.get("/api/health").json()
    assert h["offline"] is True and h["model_loaded"] is True and h["engine"] == "fake"
    assert h["languages"] == ["en", "hi", "ml", "ta", "ar", "sw"]
    assert h["glossary_version"] == glossary.Glossary.from_csv(isolated).version
    assert h["model_calls"] == 0  # startup translates nothing
    assert {l["code"]: l["rtl"] for l in h["language_info"]}["ar"] is True


def test_without_the_model_files_translation_says_503(db, monkeypatch):
    monkeypatch.setattr(server, "_load_backend", lambda: None)
    with start(db, None) as c:
        assert c.get("/api/health").json()["model_loaded"] is False
        r = c.post("/api/translate", json={"text": "Site online.", "targets": ["ml"]})
        assert r.status_code == 503
        assert c.get("/api/templates").status_code == 200  # everything that needs no model still works


@pytest.mark.parametrize("origin,allowed", [
    ("http://localhost:5173", True), ("http://127.0.0.1:8000", True), ("http://192.168.43.10:8000", True),
    ("http://10.27.114.2:8081", True), ("http://172.20.1.5:3000", True),
    ("https://example.com", False), ("http://172.32.0.1", False), ("http://192.168.1.5.evil.com", False),
])
def test_cors_is_open_to_the_local_network_only(db, fake, origin, allowed):
    with start(db, fake) as c:
        pre = c.options("/api/translate", headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                                   "Access-Control-Request-Headers": "content-type"})
        get = c.get("/api/health", headers={"Origin": origin})
    assert get.status_code == 200
    if allowed:
        assert pre.status_code == 200 and pre.headers["access-control-allow-origin"] == origin
        assert get.headers["access-control-allow-origin"] == origin
    else:
        assert "access-control-allow-origin" not in get.headers
        assert pre.headers.get("access-control-allow-origin") != origin


def test_unknown_api_paths_are_404_and_other_paths_serve_the_ui(db, fake):
    with start(db, fake) as c:
        assert c.get("/api/nope").status_code == 404
        assert c.get("/api").status_code == 404
        ui = c.get("/m")
        assert ui.status_code == (200 if (server.DIST / "index.html").exists() else 503)
        assert c.get("/docs").status_code == 200  # OpenAPI docs are not swallowed by the UI route


def test_ui_cache_headers_let_a_new_build_replace_the_old_one(db, fake, tmp_path, monkeypatch):
    """P6: the page, service worker and manifest are always revalidated (so a rebuild is picked up on the next
    load); hashed files in assets/ are cached forever; /m gets index.html with no-cache too."""
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    for name, text in {"index.html": "<html></html>", "sw.js": "//sw", "manifest.webmanifest": "{}",
                       "assets/index-abc123.js": "//js", "assets/noto-sans-x.woff2": "font"}.items():
        (dist / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(server, "DIST", dist)
    with start(db, fake) as c:
        for path in ("/", "/m", "/index.html", "/sw.js", "/manifest.webmanifest"):
            r = c.get(path)
            assert r.status_code == 200 and r.headers["cache-control"] == "no-cache", path
        assert c.get("/m").text == "<html></html>"
        assert c.get("/sw.js").headers["content-type"].startswith("text/javascript")
        assert c.get("/manifest.webmanifest").headers["content-type"].startswith("application/manifest+json")
        for path in ("/assets/index-abc123.js", "/assets/noto-sans-x.woff2"):
            assert "immutable" in c.get(path).headers["cache-control"], path
        assert c.get("/assets/noto-sans-x.woff2").headers["content-type"] == "font/woff2"


def test_api_docs_load_nothing_from_the_internet(db, fake):
    """FastAPI's default /docs page loads Swagger UI from a CDN; ours must work with the network cable pulled."""
    with start(db, fake) as c:
        page = c.get("/docs").text
        assert re.findall(r"https?://", page) == [], "the /docs page refers to an online URL"
        assert '"validatorUrl": null' in page  # no badge image from validator.swagger.io
        for asset in ("/static/swagger/swagger-ui-bundle.js", "/static/swagger/swagger-ui.css"):
            assert asset in page and c.get(asset).status_code == 200
        assert c.get("/openapi.json").json()["info"]["title"] == "LinguaGrid"


# ---- translate -----------------------------------------------------------------------------------------------------
def test_raw_vs_no_glossary_vs_full_on_the_customer_sentence(db, fake):
    with start(db, fake) as c:
        def run(mode: str) -> dict:
            r = c.post("/api/translate", json={"text": CUSTOMER, "source": "en", "targets": ["ar"], "mode": mode})
            assert r.status_code == 200, r.text
            return r.json()["targets"]["ar"]
        raw, no_gloss, full = run("raw"), run("no_glossary"), run("full")
    assert "{{ഉപഭോക്താവ്}}" in raw["text"] and "{{customer}}" not in raw["text"]
    assert "SOLYIELD" in raw["text"]  # raw: brand names are translated too
    for out in (no_gloss, full):
        assert out["text"].count("{{customer}}") == 1 and out["text"].count("%s") == 1
    # CamelCase brands are hidden by the built-in "brand" pattern in every mode except raw (13 Dec, round 2)
    assert "SolYield" in full["text"] and "SolYield" in no_gloss["text"]
    seg = full["segments"][0]
    assert seg["source"].startswith("Hello {{customer}}") and seg["target"].startswith("ML:")
    assert {"issues", "from_memory", "fallback_split", "confidence", "needs_review", "protected_tokens"} <= set(seg)
    assert len(full["segments"]) == 2  # split into sentences


def test_translate_detects_the_source_and_validates_codes(db, fake):
    with start(db, fake) as c:
        r = c.post("/api/translate", json={"text": "ഡിസ്പ്ലേയിൽ E-21 എന്ന് കാണിക്കുന്നു.", "targets": ["en"]})
        assert r.json()["source"] == "ml"
        assert c.post("/api/translate", json={"text": "Hi.", "targets": ["fr"]}).status_code == 422
        assert c.post("/api/translate", json={"text": "Hi.", "targets": []}).status_code == 422
        assert c.post("/api/translate", json={"text": "Hi.", "targets": ["ml"], "mode": "x"}).status_code == 422


def test_confidence_is_returned_when_asked(db):
    echo = FakeBackend(lambda t, call: t)  # perfect back-translation
    with start(db, echo) as c:
        seg = c.post("/api/translate", json={"text": "The site is online.", "source": "en", "targets": ["hi"],
                                             "confidence": True}).json()["targets"]["hi"]["segments"][0]
    assert seg["confidence"] == 100


# ---- translation memory ---------------------------------------------------------------------------------------------
def test_put_tm_then_the_same_sentence_returns_the_human_text(db, fake):
    sentence, human = "Inverter INV-03 is back online.", "ഇൻവെർട്ടർ INV-03 വീണ്ടും ഓൺലൈനാണ്."
    with start(db, fake) as c:
        machine = c.post("/api/translate", json={"text": sentence, "source": "en", "targets": ["ml"]}).json()
        assert machine["targets"]["ml"]["text"].startswith("ML:")
        r = c.put("/api/tm", json={"src": "en", "tgt": "ml", "source_text": sentence, "target_text": human})
        assert r.status_code == 200 and r.json()["stored"][0]["tier"] == "exact"
        calls = fake.calls
        out = c.post("/api/translate", json={"text": sentence, "source": "en", "targets": ["ml"]}).json()
        seg = out["targets"]["ml"]["segments"][0]
        assert out["targets"]["ml"]["text"] == human and seg["from_memory"] and seg["memory_origin"] == "human"
        assert fake.calls == calls  # no model call
        entries = c.get("/api/tm", params={"q": "INV-03", "tgt": "ml"}).json()["entries"]
        assert any(e["origin"] == "human" and e["target_text"] == human for e in entries)


def test_put_tm_also_teaches_a_pattern_for_other_numbers(db, fake):
    human = "ഇന്ന് 412.5 kWh ഉൽപ്പാദിപ്പിച്ചു."
    with start(db, fake) as c:
        r = c.put("/api/tm", json={"src": "en", "tgt": "ml", "source_text": "Generated 412.5 kWh today.",
                                   "target_text": human}).json()
        assert {"tier": "pattern", "source_text": "Generated [0] today.",
                "target_text": "ഇന്ന് [0] ഉൽപ്പാദിപ്പിച്ചു."} in r["stored"]
        out = c.post("/api/translate", json={"text": "Generated 518.2 kWh today.", "source": "en",
                                             "targets": ["ml"]}).json()["targets"]["ml"]
    assert out["text"] == "ഇന്ന് 518.2 kWh ഉൽപ്പാദിപ്പിച്ചു."
    assert out["segments"][0]["rung"] == "memory_pattern" and out["segments"][0]["memory_origin"] == "human"
    assert fake.calls == 0


def test_put_tm_skips_the_pattern_when_a_token_is_missing(db, fake):
    with start(db, fake) as c:
        r = c.put("/api/tm", json={"src": "en", "tgt": "ml", "source_text": "Generated 412.5 kWh today.",
                                   "target_text": "ഇന്ന് ഉൽപ്പാദിപ്പിച്ചു."}).json()
        assert [s["tier"] for s in r["stored"]] == ["exact"] and "no pattern" in r["notes"][0]
        assert c.put("/api/tm", json={"src": "en", "tgt": "en", "source_text": "a",
                                      "target_text": "b"}).status_code == 400


def test_seed_import_is_insert_only_and_never_overwrites_a_ui_edit(db, fake):
    row = next(r for r in seed_rows() if r["tgt"] == "ml")
    with start(db, fake) as c:
        c.put("/api/tm", json={"src": "en", "tgt": "ml", "source_text": row["source_text"],
                               "target_text": "UI EDIT"})
    with start(db, fake) as c:  # restart: the seed file is imported again
        out = c.post("/api/translate", json={"text": row["source_text"], "source": "en", "targets": ["ml"]}).json()
        assert out["targets"]["ml"]["text"] == "UI EDIT"
        humans = [e for e in c.get("/api/tm", params={"tgt": "ml", "limit": 2000}).json()["entries"]
                  if e["source_text"] == row["source_text"] and e["tier"] == "exact"]
    assert [e["target_text"] for e in humans] == ["UI EDIT"]
    assert TranslationMemory(db).import_csv(data_file("seed_tm.csv")) == 0  # nothing new to add


# ---- app UI strings (bundles) --------------------------------------------------------------------------------------
def field_app() -> dict:
    return json.loads((SAMPLES / "field_app.en.json").read_text(encoding="utf-8"))


def test_localize_json_then_get_the_bundle_after_a_restart(db, fake):
    data = field_app()
    with start(db, fake) as c:
        r = c.post("/api/localize/json", json={"data": data, "source": "en", "targets": ["ml", "ar"]})
        assert r.status_code == 200, r.text
        ml = r.json()["targets"]["ml"]
        assert {"json", "translated_keys", "reused_keys", "issues"} <= set(ml)
        assert ml["translated_keys"] and not ml["reused_keys"]
    after = FakeBackend(like_model)
    with start(db, after) as c:  # a new server process on the same database
        assert c.get("/api/bundles/ml").json() == ml["json"]
        assert c.get("/api/bundles/en").json() == data
        listed = {(b["bundle_name"], b["lang"]) for b in c.get("/api/bundles").json()}
        assert {("field_app", "ml"), ("field_app", "ar"), ("field_app", "en")} <= listed
        assert c.get("/api/bundles/ta").status_code == 404
        assert c.get("/api/bundles/ml", params={"name": "other_app"}).status_code == 404
        assert c.get("/api/health").json()["model_calls"] == 0
    assert after.calls == 0  # served from SQLite, the model was never asked


def test_existing_targets_only_retranslates_changed_keys(db, fake):
    data = field_app()
    with start(db, fake) as c:
        first = c.post("/api/localize/json", json={"data": data, "source": "en", "targets": ["ml"]}).json()
        changed = json.loads(json.dumps(data))
        key = first["targets"]["ml"]["translated_keys"][0]
        node = changed
        *parents, last = key.split(".")
        for p in parents:
            node = node[p]
        node[last] = "Inverter INV-07 needs cleaning."
        r = c.post("/api/localize/json", json={"data": changed, "source": "en", "targets": ["ml"],
                                               "existing_targets": {"ml": first["targets"]["ml"]["json"]}})
        ml = r.json()["targets"]["ml"]
    assert ml["translated_keys"] == [key]
    assert len(ml["reused_keys"]) == len(first["targets"]["ml"]["translated_keys"]) - 1


def test_inline_edit_of_a_bundle_string(db, fake):
    with start(db, fake) as c:
        out = c.post("/api/localize/json", json={"data": field_app(), "source": "en", "targets": ["ml"]}).json()
        key = out["targets"]["ml"]["translated_keys"][0]
        r = c.put("/api/bundles/ml", params={"name": "field_app"}, json={"key": key, "value": "തിരുത്തിയത്"})
        assert r.status_code == 200 and r.json()["value"] == "തിരുത്തിയത്"
        node = c.get("/api/bundles/ml").json()
        for part in key.split("."):
            node = node[part]
        assert node == "തിരുത്തിയത്"
        assert any(e["origin"] == "human" and e["target_text"] == "തിരുത്തിയത്"
                   for e in c.get("/api/tm", params={"tgt": "ml"}).json()["entries"])
        assert c.put("/api/bundles/ml", json={"key": "no.such.key", "value": "x"}).status_code == 404
        assert c.put("/api/bundles/ta", json={"key": key, "value": "x"}).status_code == 404


def test_inline_edit_with_a_placeholder_also_teaches_a_pattern(db, fake):
    with start(db, fake) as c:
        c.post("/api/localize/json", json={"data": field_app(), "source": "en", "targets": ["ml"]})
        c.put("/api/bundles/ml", json={"key": "dashboard.last_sync", "value": "അവസാനം പുതുക്കിയത് {{time}}"})
        calls = fake.calls
        out = c.post("/api/translate", json={"text": "Last updated 10:45 AM", "source": "en",
                                             "targets": ["ml"]}).json()["targets"]["ml"]
    assert out["text"] == "അവസാനം പുതുക്കിയത് 10:45 AM" and out["segments"][0]["memory_origin"] == "human"
    assert fake.calls == calls


# ---- chat ---------------------------------------------------------------------------------------------------------
def test_chat_translate_detects_the_owner_s_language(db, fake):
    chat = json.loads((SAMPLES / "chat_session.json").read_text(encoding="utf-8"))
    with start(db, fake) as c:
        detected = [c.post("/api/chat/translate", json={"message": m["text"], "from": "auto", "to": "en"}).json()
                    for m in chat["messages"] if m["role"] == "owner"]
        tech = c.post("/api/chat/translate", json={"message": "Thank you.", "from": "en", "to": "ml"}).json()
    assert [d["detected"] for d in detected] == ["ml", "ml", "hi", "sw"]
    assert all({"detected", "text", "issues"} <= set(d) for d in detected)
    assert tech["detected"] == "en" and tech["text"].startswith("ML:")


# ---- documents ----------------------------------------------------------------------------------------------------
def test_markdown_document_job(db, fake):
    md = (SAMPLES / "weekly_report.template.md").read_bytes()
    with start(db, fake) as c:
        r = c.post("/api/documents", files={"file": ("weekly report.md", md, "text/markdown")},
                   data={"targets": "ml,ar"})
        assert r.status_code == 200, r.text
        job = c.get(f"/api/documents/{r.json()['job_id']}").json()  # background task already ran
        assert job["status"] == "done" and job["kind"] == "markdown" and job["source_preview"]
        assert set(job["results"]) == {"ml", "ar"}
        res = job["results"]["ar"]
        assert res["status"] == "done" and res["preview"] and res["summary"]["segments"] > 0
        dl = c.get(res["download_url"])
    assert dl.status_code == 200 and dl.headers["content-type"].startswith("text/markdown")
    assert 'filename="weekly_report.ar.md"' in dl.headers["content-disposition"]
    assert "{{site_name}}" in dl.text and "ML:" in dl.text


def test_docx_and_html_document_jobs_with_repeated_target_fields(db, fake):
    with start(db, fake) as c:
        r = c.post("/api/documents", files={"file": ("sample_report.docx", DOCX_FIXTURE.read_bytes())},
                   data={"targets": ["ml", "ar"]})
        job = c.get(f"/api/documents/{r.json()['job_id']}").json()
        assert job["status"] == "done", job["error"]
        doc = Document(io.BytesIO(c.get(job["results"]["ar"]["download_url"]).content))
        assert any("ML:" in p.text for p in doc.paragraphs)
        html = (SAMPLES / "service_request_form.html").read_bytes()
        r = c.post("/api/documents", files={"file": ("form.html", html)}, data={"targets": "ar"})
        job = c.get(f"/api/documents/{r.json()['job_id']}").json()
        assert job["status"] == "done"
        assert 'dir="rtl"' in c.get(job["results"]["ar"]["download_url"]).text


def test_document_errors(db, fake):
    with start(db, fake) as c:
        assert c.post("/api/documents", files={"file": ("x.pdf", b"%PDF")}, data={"targets": "ml"}).status_code == 400
        assert c.post("/api/documents", files={"file": ("x.md", b"Hi.")}, data={"targets": "fr"}).status_code == 400
        assert c.get("/api/documents/nope").status_code == 404
        assert c.get("/api/documents/nope/ml").status_code == 404


# ---- templates ----------------------------------------------------------------------------------------------------
def test_template_localize_once_then_render_without_the_model_even_after_a_restart(db, fake):
    with start(db, fake) as c:
        listed = {t["name"]: t for t in c.get("/api/templates").json()}
        assert {"Weekly solar health report", "Maintenance quote", "Service request form"} <= set(listed)
        quote = listed["Maintenance quote"]["id"]
        assert c.post(f"/api/templates/{quote}/render", json={"lang": "ml"}).status_code == 409  # not yet
        r = c.post(f"/api/templates/{quote}/localize", json={"targets": ["ml", "ar"]})
        assert r.status_code == 200 and set(r.json()["targets"]) == {"ml", "ar"}
        assert r.json()["targets"]["ml"]["issues"] == []
    after = FakeBackend(like_model)
    with start(db, after) as c:  # restart: the localized versions come from SQLite
        ml = c.post(f"/api/templates/{quote}/render", json={"lang": "ml"}).json()
        assert "₹1,25,000" in ml["body"] and ml["dir"] == "ltr" and ml["missing"] == []
        ar = c.post(f"/api/templates/{quote}/render", json={"lang": "ar", "values": {"total_price": 125000},
                                                            "arabic_digits": True}).json()
        assert ar["dir"] == "rtl" and "{{customer_name}}" in ar["body"] and "customer_name" in ar["missing"]
        assert re.search("[٠-٩]", ar["body"])
        full = c.get(f"/api/templates/{quote}").json()
        assert set(full["versions"]) == {"ml", "ar"} and "{{total_price}}" in full["versions"]["ml"]["body"]
        assert c.get("/api/health").json()["model_calls"] == 0
    assert after.calls == 0


def test_template_crud_and_errors(db, fake):
    body = "# Report for {{site_name}}\n\nEnergy: {{energy}} kWh.\n"
    with start(db, fake) as c:
        r = c.post("/api/templates", json={"name": "Mini report", "kind": "markdown", "body": body,
                                           "variables": {"energy": "kwh"}})
        assert r.status_code == 201, r.text
        t = r.json()
        assert [v["name"] for v in t["variables"]] == ["site_name", "energy"]
        assert c.post("/api/templates", json={"name": "Mini report", "kind": "markdown",
                                              "body": body}).status_code == 400  # duplicate name
        c.post(f"/api/templates/{t['id']}/localize", json={"targets": ["hi"]})
        assert c.get(f"/api/templates/{t['id']}").json()["localized"] == ["hi"]
        assert c.put(f"/api/templates/{t['id']}", json={"name": "Mini"}).json()["localized"] == ["hi"]
        changed = c.put(f"/api/templates/{t['id']}", json={"body": body + "Thanks.\n"}).json()
        assert changed["name"] == "Mini" and changed["localized"] == []  # a new body needs a new localize
        assert c.post(f"/api/templates/{t['id']}/render", json={"lang": "en"}).json()["missing"] == \
            ["site_name", "energy"]
        assert c.post("/api/templates", json={"name": "Bad", "kind": "markdown", "body": "x",
                                              "variables": {"x": "colour"}}).status_code == 400
        assert c.post("/api/templates", json={"name": "Bad", "kind": "docx", "body": "%%%"}).status_code == 400
        assert c.delete(f"/api/templates/{t['id']}").json() == {"deleted": t["id"]}
        assert c.get(f"/api/templates/{t['id']}").status_code == 404
        assert c.post("/api/templates/9999/render", json={"lang": "ml"}).status_code == 404


def test_docx_template_round_trip_as_base64(db, fake):
    import base64
    doc = Document()
    doc.add_paragraph("Hello {{customer}}, your site made {{energy}} kWh.")
    buf = io.BytesIO()
    doc.save(buf)
    with start(db, fake) as c:
        t = c.post("/api/templates", json={"name": "Letter", "kind": "docx",
                                           "body": base64.b64encode(buf.getvalue()).decode(),
                                           "variables": {"energy": "kwh"}}).json()
        c.post(f"/api/templates/{t['id']}/localize", json={"targets": ["ml"]})
        out = c.post(f"/api/templates/{t['id']}/render",
                     json={"lang": "ml", "values": {"customer": "Meera", "energy": 1250000}}).json()
    assert out["body_encoding"] == "base64"
    text = Document(io.BytesIO(base64.b64decode(out["body"]))).paragraphs[0].text
    assert "Meera" in text and "12,50,000" in text


# ---- glossary ----------------------------------------------------------------------------------------------------
def test_glossary_crud_changes_the_version_and_the_translation(db, isolated):
    echo = FakeBackend(lambda t, call: t)
    with start(db, echo) as c:
        g = c.get("/api/glossary").json()
        assert g["rules"][0]["id"] == 0 and g["rules"][0]["source_term"] == "SolYield"
        n, version = len(g["rules"]), g["version"]
        r = c.post("/api/glossary", json={"rule": "dnt", "source_term": "Kakkanad", "match": "word_cs",
                                          "note": "site name"})
        assert r.status_code == 201 and len(r.json()["rules"]) == n + 1
        assert r.json()["version"] != version == g["version"]
        assert c.get("/api/health").json()["glossary_version"] == r.json()["version"]
        c.post("/api/translate", json={"text": "Kakkanad is online.", "source": "en", "targets": ["ml"]})
        assert echo.inputs[-1] == ["[0] is online."]  # the new rule is live at once
        new_id = n
        r = c.put(f"/api/glossary/{new_id}", json={"rule": "dnt", "source_term": "Kochi", "match": "word_cs"})
        assert r.json()["rules"][new_id]["source_term"] == "Kochi"
        assert c.post("/api/glossary", json={"rule": "dnt", "source_term": "(", "match": "regex"}).status_code == 400
        assert c.post("/api/glossary", json={"rule": "nope", "source_term": "x"}).status_code == 422
        assert c.put("/api/glossary/999", json={"rule": "dnt", "source_term": "x"}).status_code == 404
        r = c.delete(f"/api/glossary/{new_id}")
        assert len(r.json()["rules"]) == n
    assert isolated.read_text(encoding="utf-8").count("Kochi") == 0


# ---- the real model ------------------------------------------------------------------------------------------------
@pytest.mark.slow
def test_real_raw_vs_full_on_the_customer_sentence(db, model):
    with start(db, model) as c:
        for lang in TARGETS:
            body = {"text": CUSTOMER, "source": "en", "targets": [lang]}
            raw = c.post("/api/translate", json={**body, "mode": "raw"}).json()["targets"][lang]["text"]
            full = c.post("/api/translate", json={**body, "mode": "full"}).json()["targets"][lang]
            assert "{{customer}}" not in raw, f"{lang}: raw kept the placeholder this time: {raw}"
            assert full["text"].count("{{customer}}") == 1 and full["text"].count("%s") == 1, full
            assert "SolYield" in full["text"] and not any(s["needs_review"] for s in full["segments"])
