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
    for src, tgt in (("en", "ml"), ("en", "hi"), ("ml", "en"), ("hi", "en")):
        assert terms <= {c["term"] for c in CASES if c["src"] == src and c["tgt"] == tgt}, (src, tgt)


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
