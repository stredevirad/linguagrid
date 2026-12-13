"""Encoding: ₹, dashes, °, NBSP, curly quotes, Malayalam and Hindi survive every path that stores or moves text.

Root cause of the stray "Â"/"®" seen on 13 Dec: IndicTrans2's own target vocabulary has mojibake pieces (indic-en
model.TGT pieces 27959 "®", 28024 "Â", 28099 "Ã"), so the decoder can emit them. Our own I/O was audited (every
read/write names UTF-8; SQLite stores UTF-8; the bridge passes Python str). This test locks that in: the same text
goes through translate(), the TM, proposal export/import, the desktop bridge and the phone pack, and must come back
byte-identical with no mojibake.
"""
from __future__ import annotations

import json

import pytest

from engine import api, proposals
from engine.proposals import ProposalStore
from tests.conftest import FakeBackend

SPECIAL = "₹1,23,456.50 — 25°C, 10–20%,  , “quotes”, ’apostrophe’"
ML = "ബാറ്ററി ചാർജ് 45% ആണ്; ഇൻവെർട്ടർ ഓഫ്‌ലൈനാണ്."   # includes a ZWNJ (ഓഫ്‌ലൈൻ)
HI = "बैटरी 20% से कम है — फ़रवरी में ₹2,450 दें।"
ALL = f"{SPECIAL} {ML} {HI}"
MOJIBAKE = ("Â", "Ã", "â€", "à´", "à¤", "�")


def clean(text: str) -> bool:
    return not any(m in text for m in MOJIBAKE)


def identity(text, call):
    return text


@pytest.mark.parametrize("src, tgt, text", [("en", "ml", SPECIAL), ("en", "hi", SPECIAL), ("ml", "en", ML),
                                            ("hi", "en", HI)])
def test_translate_keeps_special_characters(packs, src, tgt, text):
    r = api.translate({"text": text, "sourceLanguage": src, "targetLanguage": tgt}, backend=FakeBackend(identity),
                      packs=packs)
    assert clean(r["text"]) and clean(json.dumps(r, ensure_ascii=False))
    for value in (["₹1,23,456.50", "25°C", "10–20%", "“quotes”", "’apostrophe’", "—"] if src == "en" else
                  ["ഓഫ്‌ലൈനാണ്", "45%"] if src == "ml" else ["फ़रवरी", "₹2,450", "—"]):
        assert value in r["text"], (value, r["text"])


def test_tm_save_and_reload(tmp_path):
    from engine.tm import TranslationMemory
    tm = TranslationMemory(tmp_path / "tm.db")
    tm.put_human("en", "ml", SPECIAL, ALL)
    again = TranslationMemory(tmp_path / "tm.db").lookup_human(SPECIAL, "en", "ml")
    assert again is not None and again.target_text == ALL


def test_proposal_exports_and_desktop_bridge(packs, tmp_path):
    """Customer name, an approved paragraph and a label with the special text: through the in-process bridge
    (app_desktop.DesktopApi), exported as JSON, re-imported, rendered - identical, no mojibake."""
    from app_desktop import DesktopApi
    store = ProposalStore(root=tmp_path / "proposals")
    bridge = DesktopApi(backend=FakeBackend(identity), db_path=tmp_path / "t.db", packs=packs, proposals=store)
    try:
        customer = {**store.customer("DEMO-C-006"), "customerId": "ENC-1", "customerName": f"{ML} {HI} {SPECIAL}"}
        assert bridge.request("POST", "/api/proposals/import/customers", customer)["status"] == 200
        for loc, text in (("ml", ML), ("hi", HI)):
            assert bridge.request("POST", "/api/proposals/localize",
                                  {"templateId": "annual_maintenance", "locale": loc})["status"] == 200
            para = f"{text} {SPECIAL} {{{{frequency}}}}."
            assert bridge.request("PUT", f"/api/proposals/variant/annual_maintenance/{loc}",
                                  {"key": "block:schedule", "text": para})["status"] == 200
            assert bridge.request("PUT", f"/api/proposals/dictionary/{loc}",
                                  {"dictionary": "serviceFrequency", "id": "monthly", "text": SPECIAL})["status"] == 200
            variant = bridge.request("GET", f"/api/proposals/variant/annual_maintenance/{loc}")["json"]
            dictionary = bridge.request("GET", f"/api/proposals/dictionary/{loc}")["json"]
            # the exported files, written and read back as UTF-8 bytes (what the Export button saves)
            for name, data in (("variant", variant), ("dictionary", dictionary)):
                f = tmp_path / f"{name}.{loc}.json"
                f.write_bytes(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
                back = json.loads(f.read_bytes().decode("utf-8"))
                assert back == data and clean(f.read_text(encoding="utf-8"))
                assert bridge.request("POST", f"/api/proposals/{name}/import", back)["status"] == 200
            assert variant["strings"]["block:schedule"]["text"] == para
            assert dictionary["translations"]["serviceFrequency"]["monthly"] == SPECIAL
            out = bridge.request("POST", "/api/proposals/render",
                                 {"templateId": "annual_maintenance", "locale": loc, "customerId": "ENC-1"})["json"]
            seen = json.dumps(out, ensure_ascii=False)
            assert customer["customerName"] in seen and text in seen and clean(seen)
            assert "₹1,57,394.30" in seen  # the money formatting itself
        # the bridge's JSON is what pywebview hands to JavaScript: it must survive a UTF-8 serialisation
        r = bridge.request("POST", "/api/v2/translate", {"text": SPECIAL, "sourceLanguage": "en",
                                                         "targetLanguage": "ml"})
        wire = json.dumps(r, ensure_ascii=False).encode("utf-8").decode("utf-8")
        assert json.loads(wire) == r and "₹1,23,456.50" in r["json"]["text"]
    finally:
        bridge.close()


def test_phone_pack_export(tmp_path):
    from engine.bundles import BundleStore
    from scripts.export_phone_pack import BUNDLE, export
    db = tmp_path / "t.db"
    BundleStore(db).save(BUNDLE, "ml", {"title": ML, "price": SPECIAL}, {}, "en")
    BundleStore(db).save(BUNDLE, "hi", {"title": HI, "price": SPECIAL}, {}, "en")
    out = export(db, tmp_path / "pack")
    raw = (tmp_path / "pack" / "pack.json").read_bytes().decode("utf-8")
    pack = json.loads(raw)
    assert pack["bundles"]["ml"] == {"title": ML, "price": SPECIAL} and pack["bundles"]["hi"]["title"] == HI
    assert clean(raw) and out["bundles"] == 2
    per_lang = json.loads((tmp_path / "pack" / "bundles" / "ml.json").read_bytes().decode("utf-8"))
    assert per_lang["price"] == SPECIAL


@pytest.mark.slow
@pytest.mark.parametrize("tgt", ["ml", "hi"])
def test_real_model_output_has_no_mojibake(model, tgt):
    from engine.packs import manager
    r = api.translate({"text": "The price is ₹1,23,456.50 — at 25°C the output drops by 10–20%.",
                       "sourceLanguage": "en", "targetLanguage": tgt, "context": {"domain": "billing"}},
                      backend=model, packs=manager())
    assert clean(r["text"]) and all(v in r["text"] for v in ("₹1,23,456.50", "25°C", "10–20%")), r["text"]
    back = api.translate({"text": r["text"], "sourceLanguage": tgt, "targetLanguage": "en"}, backend=model,
                         packs=manager())
    assert clean(back["text"]) and "₹1,23,456.50" in back["text"], back["text"]
