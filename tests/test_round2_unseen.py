"""Unseen-text round 2 (13 Dec 2026, eval/hidden_like_2.jsonl): the systematic causes found and fixed.

Fast tests check each fix without the model; the slow test runs the whole set on the real model and requires no
safeguard error, no general-text leak, and the specific values that were lost before the fixes.
"""
import json
from pathlib import Path

import pytest

from engine import normalize, protect, safeguards, segment

ROOT = Path(__file__).resolve().parent.parent


def parts(text, lang):
    chunks = segment.split(text, lang)
    assert "".join(c.text for c in chunks) == text  # nothing is ever lost
    return [(c.text, c.is_sentence) for c in chunks]


def test_native_digits_become_ascii():
    assert normalize.prepare("बैटरी का SOC ६४% है", "hi") == "बैटरी का SOC 64% है"
    assert normalize.prepare("താപനില ൫൫°C", "ml") == "താപനില 55°C"
    assert normalize.prepare("SOC ६४%", "en") == "SOC ६४%"  # English sources are not touched this way


@pytest.mark.parametrize("src, want", [
    ("DO NOT TOUCH THE INVERTER WHILE IT IS RUNNING.", "Do not touch the inverter while it is running."),
    ("URGENT: BATTERY TEMPERATURE ABOVE 55°C, SHUT DOWN THE SYSTEM NOW.",
     "Urgent: battery temperature above 55°C, shut down the system now."),
    ("PAYMENT RECEIVED. THANK YOU FOR CHOOSING SOLYIELD.", "Payment received. Thank you for choosing SolYield."),
    ("BATTERY SOC 64 KWH AT INV-03 TODAY", "Battery SOC 64 kWh at INV-03 today"),
    ("I AM AT THE SITE AT 10 AM", "I am at the site at 10 AM"),
])
def test_all_caps_english_is_sentence_cased(src, want):
    assert normalize.prepare(src, "en", ["SolYield"]) == want


@pytest.mark.parametrize("text", ["Check the SOC now.", "INV-03 OK", "The DC isolator is OFF.", "Call NOW"])
def test_normal_english_is_not_recased(text):
    assert normalize.prepare(text, "en") == text


def test_list_markers_are_kept_out_of_the_sentence():
    assert parts("1. एसी ब्रेकर बंद करें।\n2. 5 मिनट रुकें।", "hi") == [
        ("1. ", False), ("एसी ब्रेकर बंद करें।", True), ("\n", False), ("2. ", False), ("5 मिनट रुकें।", True)]
    assert parts("- Check it\n• SOC: 64%", "en") == [("- ", False), ("Check it", True), ("\n", False), ("• ", False),
                                                     ("SOC: 64%", True)]


def test_emoji_runs_are_separators():
    assert parts("Thanks for the quick fix 🙏 everything works now", "en") == [
        ("Thanks for the quick fix", True), (" 🙏 ", False), ("everything works now", True)]
    assert parts("⚠️ ബാറ്ററി കുറവാണ് 🔋", "ml") == [("⚠️ ", False), ("ബാറ്ററി കുറവാണ്", True), (" 🔋", False)]
    assert parts("🙏", "en") == [("🙏", False)]


def test_a_dot_in_an_email_url_or_decimal_is_not_a_sentence_end():
    text = "വാറന്റി ക്ലെയിമിന് support@solyield.in എന്ന വിലാസത്തിൽ എഴുതുക."
    assert parts(text, "ml") == [(text, True)]
    assert parts("Version 3.1.4 is out. Next one soon.", "en") == [
        ("Version 3.1.4 is out.", True), (" ", False), ("Next one soon.", True)]


def test_phone_degrees_ohms_and_brands_are_protected():
    m = protect.mask("Call +91 98470 12345 at SolYield; tilt 12°, insulation 2.4 MΩ.")
    assert {"+91 98470 12345", "SolYield", "12°", "2.4 MΩ"} <= set(m.tokens)
    assert protect.mask("Next service: 05-02-2027, 10:30 hrs.").tokens[0] == "05-02-2027"
    xx = protect.mask("+91 98470 12345 എന്ന നമ്പറിൽ വിളിക്കുക", kinds=protect.XX_EN_KINDS)
    assert xx.tokens == ["+91 98470 12345"]


def test_safeguards_flag_a_lost_address_and_a_lost_degree_sign():
    w = safeguards.check("Write to support@solyield.in.", "Support @ solyield.com", "en", "ml")
    assert any(x["type"] == "id_altered" and x["value"] == "support@solyield.in" for x in w)
    w = safeguards.check("tilt 12°.", "ചരിവ് 12′.", "en", "ml")
    assert any(x["type"] == "unit_missing" and x["value"] == "°" for x in w)


def test_rule15_bar_back_to_comma():
    from engine import postfix
    assert postfix.pipe_for_comma("[0], 2 inverters, 128 panels", "[0], 2 ഇൻവെർട്ടറുകൾ | 128 പാനലുകൾ") == \
        "[0], 2 ഇൻവെർട്ടറുകൾ, 128 പാനലുകൾ"
    assert postfix.pipe_for_comma("A | B, C", "A | B, C") == "A | B, C"  # a bar in the source stays
    assert postfix.pipe_for_comma("A or B", "A | B") == "A | B"  # no comma in the source: not this quirk


@pytest.mark.slow
def test_real_model_round2_set(model):
    from engine import api
    from engine.packs import manager
    rows = [json.loads(x) for x in (ROOT / "eval" / "hidden_like_2.jsonl").read_text(encoding="utf-8").splitlines()]
    errors, outs = [], {}
    for r in rows:
        res = api.translate({"text": r["text"], "sourceLanguage": r["src"], "targetLanguage": r["tgt"],
                             "context": r["context"]}, backend=model, packs=manager())
        errors += [(r["id"], w["type"]) for w in res["warnings"] if w["severity"] == "error"]
        outs[r["id"]] = res["text"]
    assert errors == []
    assert "support@solyield.in" in outs["r2-ml-en-11"] and "+91 98470 12345" in outs["r2-ml-en-12"]
    assert "64%" in outs["r2-hi-en-07"] and "+91 98470 12345" in outs["r2-hi-en-10"]
    assert "🙏" in outs["r2-ml-en-16"] and "☀️👍" in outs["r2-en-ml-20"]
    assert "SolYield" in outs["r2-en-hi-30"] and "12°" in outs["r2-en-hi-29"]
