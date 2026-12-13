"""I3: broader domain context in BOTH directions - one contrast test per term (eval/context_terms.json).

English -> xx: the domain rewrites the ambiguous English word before translation (context.prepare_source).
xx -> English: the pack's toEnglish rules fix the English word after translation, only when the source has the cue.
General text is never changed. Fast tests replay the real model outputs recorded by scripts/context_terms.py
(evidence/context_terms.json); the slow test runs every case through the real model again.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine import api, context
from tests.conftest import FakeBackend

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "eval" / "context_terms.json").read_text(encoding="utf-8"))
RECORDED = {r["id"]: r for r in json.loads((ROOT / "evidence" / "context_terms.json").read_text(encoding="utf-8"))}


def prep(packs, text, domain, tgt="ml"):
    return context.build({"domain": domain}, "en", tgt, packs).prepare_source(text)


def test_every_term_has_a_case_in_both_directions_and_languages():
    terms = {"load", "trip", "fault", "panel", "array", "string", "meter", "net metering", "breaker", "earth", "cell",
             "discharge", "capacity", "charge", "bill", "service", "ticket"}
    no_rule = {"en": {"meter", "bill"}, "ml": {"meter"}, "hi": {"meter"}}  # dropped: the model is right without one
    for src, tgt in (("en", "ml"), ("en", "hi"), ("ml", "en"), ("hi", "en")):
        assert terms - no_rule[src] <= {c["term"] for c in CASES if c["src"] == src and c["tgt"] == tgt}, (src, tgt)


@pytest.mark.parametrize("case", [c for c in CASES if c["src"] == "en"], ids=lambda c: c["id"])
def test_en_to_xx_context_changes_what_the_model_is_asked(packs, case):
    domain = prep(packs, case["text"], case["domain"], case["tgt"])
    assert domain != case["text"]
    assert prep(packs, case["text"], "general", case["tgt"]) == case["text"]  # general: untouched


@pytest.mark.parametrize("case", [c for c in CASES if c["src"] != "en"], ids=lambda c: c["id"])
def test_xx_to_en_context_fixes_the_english_word(packs, case):
    """The fake model returns what the real model said without context; the domain's rules must turn it into the
    domain sense, and the general request must leave it alone."""
    bare = RECORDED[case["id"]]["generalOut"]
    run = {d: api.translate({"text": case["text"], "sourceLanguage": case["src"], "targetLanguage": "en",
                             "context": {"domain": d}}, backend=FakeBackend(lambda t, n: bare), packs=packs)
           for d in (case["domain"], "general")}
    assert any(e.lower() in run[case["domain"]]["text"].lower() for e in case["expect"])
    assert run["general"]["text"] == bare and not run["general"]["segments"][0]["contextApplied"]


# ---- guards: the rules must not fire on the other readings -----------------------------------------------------
@pytest.mark.parametrize("text", [
    "Load the panels onto the truck.",            # load as a verb
    "Lay a 10 meter cable.",                      # meter as a length
    "The control panel is locked.",               # control panel
    "The ground-mounted array is clean.",         # ground-mounted is not earthing ("array" is rewritten, not ground)
    "Plan a trip to Kochi.",                      # a journey
    "The fault code is E-21.",                    # fault code
])
def test_guards_keep_other_readings(packs, text):
    out = prep(packs, text, "solar")
    for wrong in ("electrical load the", "electricity meter cable", "control solar panel", "earthing-mounted",
                  "breaker trip to", "electrical fault code"):
        assert wrong not in out, out


def test_article_and_case_follow_the_new_word(packs):
    assert prep(packs, "A fault was found.", "solar") == "An electrical fault was found."
    assert prep(packs, "An array is offline.", "solar") == "A solar panel array is offline."
    assert prep(packs, "Close the ticket.", "service", "hi") == "Mark the service ticket as closed."
    plan = context.build({"domain": "solar"}, "hi", "en", packs)
    assert plan.finish_target("There is an error with the cable.", "केबल में त्रुटि है।") == \
        "There is a fault with the cable."


def test_to_english_needs_the_cue_in_the_source(packs):
    """'weight' becomes 'load' only when the Hindi source said भार - not in an unrelated sentence."""
    plan = context.build({"domain": "solar"}, "hi", "en", packs)
    assert plan.finish_target("The weight is too much.", "भार बहुत अधिक है।") == "The load is too much."
    assert plan.finish_target("The weight is too much.", "वज़न बहुत अधिक है।") == "The weight is too much."
    assert context.build({"domain": "general"}, "hi", "en", packs).to_english == []


@pytest.mark.slow
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_real_model_contrast_per_term(model, case):
    from engine.packs import manager
    from scripts.context_terms import run_case
    r = run_case(case, backend=model, packs=manager())
    assert r["pass"], (r["checks"], r["domainOut"], r["generalOut"])


# ---- guards found by the 13 Dec risk probe (real model outputs without context, replayed) -------------------------
@pytest.mark.parametrize("src, domain, source, bare, wrong", [
    ("hi", "solar", "पैनल श्रृंखला में जुड़े हैं।", "The panels are connected in the series.", "array"),        # wired in series
    ("ml", "solar", "വോൾട്ടേജ് ശ്രേണി 200–800 V ആണ്.", "The voltage range is 200-800 V.", "array"),             # a voltage range
    ("ml", "solar", "50 ചതുരശ്ര മീറ്റർ മേൽക്കൂരയിൽ പാനലുകൾ.", "Panels on a roof of 50 square meters.", "electricity"),  # area unit
    ("ml", "service", "ടിക്കറ്റ് തുക അടച്ചു, ടിക്കറ്റ് ഇപ്പോഴും തുറന്നിരിക്കുന്നു.",
     "The ticket price has been paid and the ticket is still open.", "closed"),                                # really paid
    ("ml", "solar", "വൈദ്യുതി തകരാർ കാരണം ഇൻവെർട്ടർ നിന്നു.", "The inverter stopped because of a power failure.", "fault"),
    ("hi", "solar", "बिजली गुल होने से इन्वर्टर बंद हो गया, कोई दोष नहीं मिला।",
     "The power failure caused the inverter to shut down, and no fault was found.", "power fault"),
    ("hi", "solar", "कंट्रोल पैनल पर त्रुटि संदेश दिखा।", "An error message appeared on the Control Panel.", "fault"),
    ("hi", "solar", "सेवा टीम कल आएगी।", "The service team will be arriving tomorrow.", "maintenance"),
    ("ml", "battery_management", "ബാറ്ററിയുടെ ഭാരം 60 കിലോ ആണ്.", "The weight of the battery is 60 kg.", "load"),  # real weight
    ("hi", "solar", "बैटरी का भार 60 किलो है।", "The weight of the battery is 60 kg.", "load"),
    ("hi", "solar", "पृथ्वी दिवस पर पैनल साफ करें।", "Clean up the solar panel on Earth Day.", "Earthing"),
    ("ml", "solar", "ഇൻവെർട്ടറിന് എർത്ത് ഫോൾട്ട് ഉണ്ട്.", "The inverter has an earth fault.", "earthing"),        # standard term
    ("hi", "battery_management", "सेल फोन से फोटो भेजें।", "Send a photo with your cell phone.", "battery"),
])
def test_to_english_leaves_other_readings_alone(packs, src, domain, source, bare, wrong):
    """The domain must not force its word onto another reading (other, correct rules may still fire)."""
    plan = context.build({"domain": domain}, src, "en", packs)
    assert wrong not in bare and wrong not in plan.finish_target(bare, source)


@pytest.mark.parametrize("text", ["Open the electrical panel.", "The main panel has a breaker.",
                                  "Check the junction box panel.", "Check the panel meter.", "Do not load more than 5 kW.",
                                  "The capacity of the cable is 32 A."])
def test_en_guards_from_the_risk_probe(packs, text):
    out = prep(packs, text, "solar")
    assert "solar panel" not in out and "electrical load" not in out and "installed capacity" not in out, out


# ---- precision: eval/context_false_positives.jsonl - no rule may fire (Kirito, 13 Dec: precision beats recall) ------
FP = [json.loads(x) for x in (ROOT / "eval" / "context_false_positives.jsonl").read_text(encoding="utf-8").splitlines()
      if x.strip()]
FP_RECORDED = {r["id"]: r for r in
               json.loads((ROOT / "evidence" / "context_false_positives.json").read_text(encoding="utf-8"))}


@pytest.mark.parametrize("case", FP, ids=lambda c: c["id"])
def test_no_false_fires(packs, case):
    plan = context.build({"domain": case["domain"]}, case["src"], case["tgt"], packs)
    if case["src"] == "en":
        assert plan.prepare_source(case["text"]) == case["text"] and plan.applied_for(case["text"]) == []
    else:  # the real model's output for this source (recorded), through the domain's English post-edits
        bare = FP_RECORDED[case["id"]]["generalOutput"]
        assert plan.finish_target(bare, case["text"]) == bare and plan.applied_for(case["text"]) == []


@pytest.mark.slow
def test_real_model_no_false_fires(model):
    from engine.packs import manager
    fired = []
    for c in FP:
        r = api.translate({"text": c["text"], "sourceLanguage": c["src"], "targetLanguage": c["tgt"],
                           "context": {"domain": c["domain"]}}, backend=model, packs=manager())
        fired += [(c["id"], a["from"]) for s in r["segments"] for a in s["contextApplied"]]
    assert fired == []
