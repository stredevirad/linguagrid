"""Event-day T1: IndicTrans2 helpers, detokenise, marker styles, language packs and the translate() module API.
No model needed (a FakeBackend stands in); the real-model checks are in test_t1_model.py (slow)."""
from __future__ import annotations

import json
import re
import zipfile

import pytest

from tests.conftest import FakeBackend
from engine import api, pipeline, postfix, protect
from engine.backends.indictrans2_ct2 import from_devanagari, to_devanagari
from engine.packs import PackError


# ---- script unification ------------------------------------------------------------------------------------------
def test_malayalam_input_is_fully_devanagari_after_unification():
    ml = "സോളാർ പ്ലാന്റിൽ ഇൻവെർട്ടർ ഓഫ്‌ലൈൻ ആയിരുന്നു. ൽ ൾ ൺ ൿ"
    out = to_devanagari(ml, "ml")
    assert not [c for c in out if 0x0D00 <= ord(c) <= 0x0D7F]  # chillus expanded before transliteration
    assert "‌" not in out and "‍" not in out


def test_tamil_input_is_fully_devanagari_after_unification():
    out = to_devanagari("இன்வெர்ட்டர் நின்றது.", "ta")
    assert not [c for c in out if 0x0B80 <= ord(c) <= 0x0BFF]


def test_devanagari_output_becomes_malayalam_and_tamil_without_dandas_or_native_digits():
    for lang, lo, hi in (("ml", 0x0D00, 0x0D7F), ("ta", 0x0B80, 0x0BFF)):
        out = from_devanagari("सौर संयंत्र । यह ठीक है॥ १२३", lang)
        assert not [c for c in out if 0x0900 <= ord(c) <= 0x097F]
        assert "123" in out and out.count(".") == 2
        assert any(lo <= ord(c) <= hi for c in out)


def test_hindi_and_english_are_not_transliterated():
    assert to_devanagari("सौर", "hi") == "सौर"
    assert from_devanagari("सौर ।", "hi") == "सौर ।"
    assert to_devanagari("solar", "en") == "solar"


# ---- post-fix rule 7: detokenise ----------------------------------------------------------------------------------
@pytest.mark.parametrize("raw, fixed", [
    ("ആയിരുന്നു .", "ആയിരുന്നു."), ("है ।", "है।"), ("is faulty ?", "is faulty?"),
    ("( [0] ) ok", "([0]) ok"), ("[0] .", "[0]."), ("a  b", "a b"), ("3.5 kW", "3.5 kW"),
])
def test_detokenize(raw, fixed):
    assert postfix.detokenize(raw) == fixed


def test_hindi_danda_survives_detokenise_then_full_stop_rule():
    out = pipeline.finish("It is fine.", protect.mask("It is fine."), "यह ठीक है .", "bracket", "primary",
                          "en", "hi", None)
    assert out.text == "यह ठीक है।"


# ---- protection of IDs and signed values ------------------------------------------------------------------------
def test_ids_and_signed_values_are_protected_whole():
    m = protect.mask("Alarm at DEMO-PV-1001, INV-03 and E-21; meter -2.5 kW.")
    assert m.tokens == ["DEMO-PV-1001", "INV-03", "E-21", "-2.5 kW"]


# ---- marker styles per backend ------------------------------------------------------------------------------------
def test_backend_chooses_marker_styles_and_hash_markers_are_read_back():
    class ZZBackend(FakeBackend):
        marker_styles = ("zz", "hash")
    seen = []

    def rule(text, call):
        seen.append(text)
        return text.replace("ZZ0ZZ", "ZZ 0 ZZ")
    out = pipeline.localize_batch(["Generated 412.5 kWh today."], "en", "hi", mode="no_glossary",
                                  backend=ZZBackend(rule))
    assert seen[0] == "Generated ZZ0ZZ today." and out[0]["text"].startswith("Generated 412.5 kWh today")
    assert protect.canonicalize("text # 3 more", "hash")[0] == "text [3] more"


def test_retry_uses_the_second_style_when_a_marker_is_lost():
    class ZZBackend(FakeBackend):
        marker_styles = ("zz", "hash")
    b = ZZBackend(lambda text, call: "lost it" if "ZZ" in text else text)
    out = pipeline.localize_batch(["Generated 412.5 kWh today."], "en", "hi", mode="no_glossary", backend=b)
    assert out[0]["rung"] == "zz_retry" and "#0" in b.inputs[1][0] and "412.5 kWh" in out[0]["text"]


# ---- memory=False -------------------------------------------------------------------------------------------------
def test_memory_false_never_reads_or_writes_the_tm(tm):
    tm.put_human("en", "hi", "Hello there.", "HUMAN")
    b = FakeBackend()
    out = pipeline.localize_batch(["Hello there."], "en", "hi", mode="full", backend=b, tm=tm, memory=False)
    assert out[0]["text"] != "HUMAN" and not out[0]["from_memory"] and b.calls == 1
    pipeline.localize_batch(["Hello there."], "en", "hi", mode="full", backend=b, tm=tm, memory=False)
    assert b.calls == 2  # nothing was stored, so the model was asked again


# ---- packs --------------------------------------------------------------------------------------------------------
def test_default_packs_install_and_activate(packs):
    assert packs.active_locales() == ["hi", "ml", "ta"]
    info = {p["locale"]: p for p in packs.list_packs()}
    assert info["ml"]["directions"] == ["en-ml", "ml-en"] and info["ml"]["missingAssets"] == []
    assert info["ml"]["resources"]["glossary.json"]["sha256"]


def test_removing_ml_keeps_hi_and_shared_models_and_saved_content(packs, tmp_path):
    saved = tmp_path / "proposals" / "annual_maintenance.ml.variant.json"
    saved.parent.mkdir()
    saved.write_text("{}", encoding="utf-8")
    result = packs.remove("ml", remove_unused_assets=True)
    assert result["assetsKept"] == ["en-indic", "indic-en"] and result["assetsRemoved"] == []
    assert "ml" not in packs.installed() and packs.require("hi")
    assert packs.asset_installed("en-indic") and saved.exists()
    with pytest.raises(PackError, match="not installed"):
        packs.require("ml")


def test_model_asset_is_removed_only_when_no_pack_needs_it(packs):
    packs.remove("ml", remove_unused_assets=True)
    packs.remove("ta", remove_unused_assets=True)
    last = packs.remove("hi", remove_unused_assets=True)
    assert sorted(last["assetsRemoved"]) == ["en-indic", "indic-en"]
    assert not packs.asset_installed("en-indic")


def test_reimport_after_remove_and_defaults_are_not_reinstalled(packs):
    packs.remove("ml")
    assert packs.ensure_defaults() == []  # a removed pack is never put back by itself
    packs.import_pack(packs.source_dir / "ml")
    assert packs.is_active("ml")


def test_import_from_zip_checks_sha256(packs, tmp_path):
    z = tmp_path / "ml.zip"
    with zipfile.ZipFile(z, "w") as f:
        for name in ("pack.json", "glossary.json", "categories.json", "domains.json"):
            f.write(packs.source_dir / "ml" / name, f"ml/{name}")
    packs.remove("ml")
    assert packs.import_pack(z)["locale"] == "ml"
    bad = tmp_path / "bad"
    bad.mkdir()
    for name in ("pack.json", "categories.json", "domains.json"):
        (bad / name).write_bytes((packs.source_dir / "ml" / name).read_bytes())
    (bad / "glossary.json").write_text("{}", encoding="utf-8")
    with pytest.raises(PackError, match="SHA-256"):
        packs.import_pack(bad)


def test_inactive_pack_and_missing_model_give_explicit_errors(packs):
    packs.activate("hi", False)
    with pytest.raises(PackError, match="not active"):
        packs.require("hi")
    packs.activate("hi", True)
    for f in (packs.models_dir).rglob("model.bin"):
        f.unlink()
    with pytest.raises(PackError, match="setup_models"):
        packs.require("hi")


def test_pack_manifest_has_what_the_brief_asks_for():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    man = json.loads((root / "packs" / "ml" / "pack.json").read_text(encoding="utf-8"))
    for key in ("locale", "directions", "version", "dependencies", "models", "sizes", "resources", "licences"):
        assert key in man
    assert man["models"]["ml-en"]["tokenizer"]["source"].endswith("model.SRC")
    assets = json.loads((root / "packs" / "assets.json").read_text(encoding="utf-8"))["assets"]
    assert [a["id"] for a in assets] == ["en-indic", "indic-en"]  # listed once, shared
    assert all(re.fullmatch(r"[0-9a-f]{64}", f["sha256"]) for a in assets for f in a["files"])


# ---- translate() module API ----------------------------------------------------------------------------------------
def test_translate_api_shape_and_uncached_metrics(packs):
    b = FakeBackend(lambda t, c: t.upper())
    req = {"text": "First line. Second line.\nThird line.", "sourceLanguage": "en", "targetLanguage": "ml",
           "context": {"domain": "general"}}
    r1 = api.translate(req, backend=b, packs=packs)
    r2 = api.translate(req, backend=b, packs=packs)
    assert r1["text"] == "FIRST LINE. SECOND LINE.\nTHIRD LINE."
    assert set(r1) >= {"text", "warnings", "metrics"} and r1["metrics"]["cached"] is False
    assert r1["metrics"]["segments"] == 3 and b.calls == 2  # second call hit the model again: no cache
    m = r1["metrics"]
    assert m["latencyMs"] >= m["inferenceMs"] >= 0 and {"preprocessMs", "postprocessMs", "retries"} <= set(m)
    assert r2["text"] == r1["text"]


def test_translate_api_protected_terms_from_context(packs):
    b = FakeBackend(lambda t, c: t)
    r = api.translate({"text": "Check site Kochi-North now.", "sourceLanguage": "en", "targetLanguage": "hi",
                       "context": {"domain": "general", "protectedTerms": ["Kochi-North"]}}, backend=b, packs=packs)
    assert "Kochi-North" not in b.inputs[0][0] and "Kochi-North" in r["text"]


def test_translate_api_missing_pack_is_an_explicit_warning_not_a_call(packs):
    packs.remove("ml")
    b = FakeBackend()
    r = api.translate({"text": "Hello.", "sourceLanguage": "en", "targetLanguage": "ml"}, backend=b, packs=packs)
    assert r["text"] == "" and r["warnings"][0]["type"] == "pack_missing" and b.calls == 0
    assert api.translate({"text": "Hello.", "sourceLanguage": "hi", "targetLanguage": "en"}, backend=b,
                         packs=packs)["warnings"] == []


def test_translate_api_baseline_is_the_bare_model(packs):
    b = FakeBackend(lambda t, c: t)
    r = api.translate({"text": "Hello {{customer}}.", "sourceLanguage": "en", "targetLanguage": "hi",
                       "baseline": True}, backend=b, packs=packs)
    assert b.inputs[0] == ["Hello {{customer}}."] and r["baseline"] is True


def test_translate_api_rejects_non_english_pairs(packs):
    with pytest.raises(ValueError):
        api.translate({"text": "x", "sourceLanguage": "ml", "targetLanguage": "hi"}, backend=FakeBackend(),
                      packs=packs)


# ---- routes (called in memory by the desktop bridge) ------------------------------------------------------------
def test_v2_routes_translate_packs_and_model(packs, tmp_path):
    from fastapi.testclient import TestClient

    from server.app import create_app
    b = FakeBackend(lambda t, c: t)
    with TestClient(create_app(backend=b, db_path=tmp_path / "t.db", packs=packs)) as c:
        r = c.post("/api/v2/translate", json={"text": "Grid export was 125.4 kWh.", "sourceLanguage": "en",
                                              "targetLanguage": "hi", "context": {"domain": "solar"}})
        assert r.status_code == 200 and "125.4 kWh" in r.json()["text"] and r.json()["metrics"]["cached"] is False
        assert {p["locale"] for p in c.get("/api/packs").json()["packs"]} == {"ml", "hi", "ta"}
        assert c.delete("/api/packs/ml").json()["assetsKept"] == ["en-indic", "indic-en"]
        r = c.post("/api/v2/translate", json={"text": "Hi.", "sourceLanguage": "en", "targetLanguage": "ml"})
        assert r.json()["warnings"][0]["type"] == "pack_missing"
        assert c.post("/api/packs/import", json={"path": str(packs.source_dir / "ml")}).json()["locale"] == "ml"
        assert c.post("/api/model/unload").status_code == 200
