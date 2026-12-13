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


def test_all_caps_never_touches_placeholders_tags_or_addresses():
    assert normalize.prepare("VISIT {{SITE_ID}} TODAY AND EMAIL SUPPORT@SOLYIELD.IN", "en") == \
        "Visit {{SITE_ID}} today and email SUPPORT@SOLYIELD.IN"
    assert normalize.prepare("<B>PAY {AMOUNT} NOW</B> PLEASE", "en") == "<B>Pay {AMOUNT} now</B> please"
    assert normalize.prepare("pls pay {{amt}} at https://x.in/pls", "en") == "please pay {{amt}} at https://x.in/pls"


@pytest.mark.parametrize("text", ["Check the SOC now.", "INV-03 OK", "The DC isolator is OFF.", "Call NOW"])
def test_normal_english_is_not_recased(text):
    assert normalize.prepare(text, "en") == text


def test_sms_shorthand_is_expanded_and_dont_counts_as_a_negation(packs):
    from engine import context
    assert normalize.prepare("dont restart the inverter pls", "en") == "don't restart the inverter please"
    assert normalize.prepare("bill amt 2450 paid", "en") == "bill amount 2450 paid"
    assert normalize.prepare("Check the U-bolt and ur cable", "en") == "Check the U-bolt and ur cable"
    plan = context.build({"domain": "solar"}, "en", "ml", packs)
    w = safeguards.check("dont restart the inverter till i come", "ഞാൻ വരുന്നതുവരെ ഇൻവെർട്ടർ ആരംഭിക്കുക", "en", "ml", plan)
    assert any(x["type"] == "negation_lost" for x in w)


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


def test_round2b_abbreviations_money_times_primes_and_number_abbreviation(packs):
    from engine import context, postfix
    assert parts("Mr. Kumar will visit at approx. 10.30 am today.", "en") == [
        ("Mr. Kumar will visit at approx. 10.30 am today.", True)]
    assert parts("ബിൽ തുക Rs. 1,250 ആണ്.", "ml") == [("ബിൽ തുക Rs. 1,250 ആണ്.", True)]
    assert protect.mask("Pay ₹ 2,450/- at 10.30 am.").tokens == ["₹ 2,450/-", "10.30 am"]
    assert postfix.prime_for_punctuation("by [0]; late fee", "[0]′ देरी शुल्क") == "[0], देरी शुल्क"
    assert postfix.prime_for_punctuation("a 12′ pole", "12′ खंभा") == "12′ खंभा"
    plan = context.build({"domain": "solar"}, "en", "hi", packs)
    w = safeguards.check("Plant No. 5 generated 1,00,000 kWh.", "संयंत्र संख्या 5 ने 1,00,000 kWh बनाया।", "en", "hi", plan)
    assert not any(x["type"] == "negation_lost" for x in w)
    w = safeguards.check("There are no 5 kW inverters in stock.", "स्टॉक में 5 kW इन्वर्टर हैं।", "en", "hi", plan)
    assert any(x["type"] == "negation_lost" for x in w)  # "no 5 kW" without a dot is a real negation
    assert normalize.prepare("Set the panel cant angle to 12 degrees", "en") == "Set the panel cant angle to 12 degrees"


def test_tamil_negation_suffix_and_inflected_month(packs):
    from engine import context
    plan = context.build({"domain": "solar"}, "en", "ta", packs)
    w = safeguards.check("The inverter is not working.", "இன்வெர்ட்டர் வேலை செய்யவில்லை.", "en", "ta", plan)
    assert not any(x["type"] == "negation_lost" for x in w)
    w = safeguards.check("Generation in December was low.", "டிசம்பரில் உற்பத்தி குறைவாக இருந்தது.", "en", "ta", plan)
    assert not any(x["type"] == "date_altered" for x in w)
    w = safeguards.check("Generation in December was low.", "நவம்பரில் உற்பத்தி குறைவாக இருந்தது.", "en", "ta", plan)
    assert any(x["type"] == "date_altered" for x in w)


def test_rule11_keeps_the_source_colons_and_swaps_only_extra_ones():
    from engine import postfix
    assert postfix.fix_comma_read_as_colon("സൈറ്റ് [0]: [1], 2 ഇൻവെർട്ടറുകൾ", "Site [0]: [1]: 2 inverters") == \
        "Site [0]: [1], 2 inverters"
    assert postfix.fix_comma_read_as_colon("ഇത്: ഒന്ന്, രണ്ട്", "This: one, two") == "This: one, two"
    assert postfix.fix_comma_read_as_colon("at 7:45, check", "At 7:45, check") == "At 7:45, check"


def test_dash_probe_fixes():
    from engine import postfix
    assert protect.mask("ആകെ തുക ₹1,23,456.50 — 7 ദിവസത്തിനകം", kinds=protect.XX_EN_KINDS).tokens == ["₹1,23,456.50", "—"]
    assert protect.mask("10–20%", kinds=protect.XX_EN_KINDS).tokens == []  # an unspaced range dash stays visible
    assert postfix.glue_signs("करंट −5 A से +5 A", "Current − 5 A to + 5 A") == "Current −5 A to +5 A"
    assert postfix.glue_signs("5 - 3 = 2", "5 - 3 = 2") == "5 - 3 = 2"  # the source spaces it: left alone
    assert postfix.space_after_sentence_end("", "at 25-[1].The production") == "at 25-[1]. The production"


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


DASH_PROBE = [  # (src, tgt, domain, text) - "hidden test data will contain ₹ and dashes" (Kirito, 13 Dec)
    ("en", "ml", "billing", "Total due: ₹1,23,456.50 — pay within 7 days."),
    ("en", "hi", "solar", "Keep the module temperature at 25–45°C; above that, output drops 10–20%."),
    ("en", "hi", "billing", "Refund of ₹ 640 – minus the ₹50 fee – will be credited."),
    ("ml", "en", "billing", "ആകെ തുക ₹1,23,456.50 — 7 ദിവസത്തിനകം അടയ്ക്കുക."),
    ("ml", "en", "solar", "താപനില 25–45°C ആയി നിലനിർത്തുക; ഉൽപ്പാദനം 10–20% കുറയും."),
    ("hi", "en", "billing", "कुल राशि ₹1,23,456.50 — 7 दिनों के भीतर भुगतान करें।"),
    ("hi", "en", "service", "विज़िट — जो सोमवार को है — पक्की हो गई है।"),
    ("hi", "en", "solar", "रेंज: 200-800 V (MPPT), करंट −5 A से +5 A।"),
]


@pytest.mark.slow
def test_real_model_rupees_and_dashes(model):
    from engine import api
    from engine.packs import manager
    for src, tgt, dom, text in DASH_PROBE:
        r = api.translate({"text": text, "sourceLanguage": src, "targetLanguage": tgt, "context": {"domain": dom}},
                          backend=model, packs=manager())
        assert [w["type"] for w in r["warnings"] if w["severity"] == "error"] == [], (text, r["text"])
        if " — " in text:
            assert " — " in r["text"], (text, r["text"])
        assert "− 5" not in r["text"] and "+ 5" not in r["text"]
