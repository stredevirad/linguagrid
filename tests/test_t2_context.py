"""T2: domain context (engine/context.py) and critical-information safeguards (engine/safeguards.py).

Fast tests use a scripted fake model; the outputs given to the safeguards are real IndicTrans2 outputs copied from
evidence/context_contrast.md and the T01-T05 runs (so the cue lists are tested on real Malayalam/Hindi/Tamil).
The real-model contrast is in the slow test at the bottom.
"""
from __future__ import annotations

import pytest

from engine import api, context, safeguards
from tests.conftest import FakeBackend


def plan(packs, domain=None, tgt="ml", src="en", **ctx):
    c = {"domain": domain, **ctx} if domain else dict(ctx)
    return context.build(c, src, tgt, packs)


# ---- context: the chosen sense changes what the model is asked to translate -----------------------------------
def test_t04_string_solar_vs_sewing_vs_none(packs):
    s = "The string is damaged. Inspect it before continuing."
    assert plan(packs, "solar").prepare_source(s) == "The PV string is damaged. Inspect it before continuing."
    assert plan(packs, "general", hint="sewing instructions").prepare_source(s).startswith("The thread is damaged.")
    assert plan(packs).prepare_source(s) == s            # no context: untouched...
    notes = plan(packs).notes_for(s)                     # ...but flagged as ambiguous
    assert [n["type"] for n in notes] == ["ambiguous_term"] and notes[0]["value"] == "string"


@pytest.mark.parametrize("domain, expected", [
    ("battery_management", "The battery charge level is too high."),
    ("billing", "The fee is too high."),
    (None, "The charge is too high."),
])
def test_charge_battery_vs_billing(packs, domain, expected):
    assert plan(packs, domain).prepare_source("The charge is too high.") == expected


def test_solar_senses_measured_in_the_probe(packs):
    p = plan(packs, "solar")
    assert p.prepare_source("The plant stopped operating.") == "The solar power plant stopped operating."
    assert p.prepare_source("Grid export was 125.4 kWh.") == "Export of electricity to the grid was 125.4 kWh."
    assert p.prepare_source("Generation dropped today.") == "Electricity generation dropped today."
    # already specific: not doubled
    assert p.prepare_source("The solar power plant and PV string are fine.") == \
        "The solar power plant and PV string are fine."


@pytest.mark.parametrize("text", [
    "Plant the tomato seeds in spring and water them daily.",
    "Our family has lived here for three generations.",
    "Tie the parcel with a string.",
    "Please charge my phone.",
])
def test_general_text_gets_no_solar_terms(packs, text):
    p = plan(packs, "general")
    assert p.prepare_source(text) == text
    assert p.senses == []


def test_protected_term_is_never_rewritten(packs):
    p = plan(packs, "solar", protectedTerms=["String Box A"])
    assert p.prepare_source("String Box A is open, the string is fine.") == \
        "String Box A is open, the PV string is fine."


def test_tamil_target_fix_only_when_the_solar_sense_was_used(packs):
    p = plan(packs, "solar", tgt="ta")
    p.prepare_source("The string is damaged.")
    assert p.finish_target("சரம் சேதமடைந்தது.", "The string is damaged.") == "ஸ்ட்ரிங் சேதமடைந்தது."
    g = plan(packs, "general", tgt="ta")
    g.prepare_source("The string is damaged.")
    assert g.finish_target("சரம் சேதமடைந்தது.", "The string is damaged.") == "சரம் சேதமடைந்தது."


def test_indic_source_is_not_rewritten(packs):
    p = plan(packs, "solar", src="ml", tgt="en")
    s = "സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചു."
    assert p.prepare_source(s) == s


def test_unknown_domain_is_rejected(packs):
    with pytest.raises(ValueError):
        plan(packs, "astrology")


def test_api_sends_the_rewritten_sentence_and_reports_it(packs):
    fake = FakeBackend(lambda t, n: t)
    r = api.translate({"text": "The string is damaged.", "sourceLanguage": "en", "targetLanguage": "hi",
                       "context": {"domain": "solar"}}, backend=fake, packs=packs)
    assert fake.inputs[0] == ["The PV string is damaged."]
    assert r["segments"][0]["prepared"] == "The PV string is damaged."
    assert r["context"]["senses"] and r["metrics"]["cached"] is False
    off = api.translate({"text": "The string is damaged.", "sourceLanguage": "en", "targetLanguage": "hi"},
                        backend=FakeBackend(lambda t, n: t), packs=packs)
    assert "ambiguous_term" in [w["type"] for w in off["warnings"]]


# ---- safeguards on real model outputs -------------------------------------------------------------------------
def check(packs, source, output, src="en", tgt="ml", domain="solar", **ctx):
    return [w["type"] for w in safeguards.check(source, output, src, tgt, plan(packs, domain, tgt, src, **ctx))]


def test_good_outputs_raise_nothing(packs):
    assert check(packs, "Alarm 039 is still active.", "അലാറം 039 ഇപ്പോഴും സജീവമാണ്.") == []
    assert check(packs, "Do not restart the equipment until the insulation fault is resolved.",
                 "ഇൻസുലേഷൻ തകരാർ പരിഹരിക്കുന്നതുവരെ ഉപകരണങ്ങൾ പുനരാരംഭിക്കരുത്.") == []
    assert check(packs, "The meter showed -2.5 kW during grid export.",
                 "मीटर ने ग्रिड में बिजली के निर्यात के दौरान -2.5 kW दिखाया।", tgt="hi") == []
    assert check(packs, "Do not change the agreed service frequency.",
                 "ஒப்புக்கொள்ளப்பட்ட சேவை அதிர்வெண்ணை மாற்ற வேண்டாம்.", tgt="ta") == []
    assert check(packs, "Why did generation decrease?", "बिजली उत्पादन में कमी क्यों हुई?", tgt="hi") == []


def test_number_sign_unit_and_id_errors(packs):
    assert "sign_changed" in check(packs, "The meter showed -2.5 kW.", "മീറ്റർ 2.5 kW കാണിച്ചു.")
    assert "number_missing" in check(packs, "Grid export was 125.4 kWh.", "ഗ്രിഡ് കയറ്റുമതി 125 kWh ആയിരുന്നു.")
    # raw model output, measured: kWh became "kilowatt" (a different unit)
    assert "unit_missing" in check(packs, "Grid export was 125.4 kWh.", "ഗ്രിഡ് കയറ്റുമതി 125.4 കിലോവാട്ട് ആയിരുന്നു.")
    assert "id_altered" in check(packs, "Inverter INV-03 is offline.", "ഇൻവെർട്ടർ INV - 03 ഓഫ്‌ലൈനാണ്.")
    assert "id_altered" in check(packs, "Alarm 039 is active.", "അലാറം 39 സജീവമാണ്.") or \
        "number_missing" in check(packs, "Alarm 039 is active.", "അലാറം 39 സജീവമാണ്.")
    assert "protected_missing" in check(packs, "Site DEMO-PV-1001 is fine.", "സൈറ്റ് ശരിയാണ്.",
                                        protectedTerms=["DEMO-PV-1001"])


def test_negation_condition_direction_and_date(packs):
    assert "negation_lost" in check(packs, "Do not restart the inverter.", "ഇൻവെർട്ടർ പുനരാരംഭിക്കുക.")
    assert "negation_lost" in check(packs, "Do not open it.", "इसे खोलें।", tgt="hi")
    # Hindi न is a word; उत्पादन (which ends in न) is not a negation
    assert "negation_lost" in check(packs, "Do not stop production.", "उत्पादन रोकें।", tgt="hi")
    assert "conditional_lost" in check(packs, "Wait until the fault is resolved.", "തകരാർ പരിഹരിക്കുക.")
    assert "direction_flipped" in check(packs, "Generation increased today.", "ഇന്ന് ഉൽപ്പാദനം കുറഞ്ഞു.")
    assert "date_altered" in check(packs, "Valid until 31 January 2027.", "31 2027 വരെ സാധുതയുള്ളതാണ്.")


def test_reverse_direction_checks(packs):
    assert "negation_lost" in check(packs, "ഇൻവെർട്ടർ പുനരാരംഭിക്കരുത്.", "Restart the inverter.", src="ml", tgt="en")
    assert check(packs, "ഇൻവെർട്ടർ പുനരാരംഭിക്കരുത്.", "Do not restart the inverter.", src="ml", tgt="en") == []
    # അല്ലെങ്കിൽ means "or": not a condition, not a negation
    assert check(packs, "സ്ട്രിങ് തകരാറിലാണോ അല്ലെങ്കിൽ ഇൻവെർട്ടർ ഓഫ്‌ലൈനാണോ എന്ന് പരിശോധിക്കുക.",
                 "Check if the string is faulty or the inverter is offline.", src="ml", tgt="en") == []
    assert "number_missing" in check(packs, "बैटरी SOC 85% से गिरकर 20% हो गई।", "The battery SOC dropped to 20%.",
                                     src="hi", tgt="en")


def test_billing_charge_is_not_a_direction(packs):
    assert check(packs, "The charge is too high.", "ഫീസ് വളരെ കൂടുതലാണ്.", domain="billing") == []


# ---- real model --------------------------------------------------------------------------------------------------
@pytest.mark.slow
@pytest.mark.parametrize("tgt", ["ml", "hi", "ta"])
def test_real_t04_contrast(model, tgt):
    """Context really changes the translation: solar and sewing give different words for 'string'."""
    s = "The string is damaged. Inspect it before continuing."
    out = {}
    for name, ctx in (("solar", {"domain": "solar"}), ("sewing", {"domain": "general", "hint": "sewing"}),
                      ("none", {})):
        out[name] = api.translate({"text": s, "sourceLanguage": "en", "targetLanguage": tgt, "context": ctx},
                                  backend=model)["text"]
    assert out["solar"] != out["sewing"]
    thread = {"ml": ("നൂൽ", "നൂല"), "hi": ("धाग",), "ta": ("நூல்",)}[tgt]  # നൂലിന് = "to the thread"
    pv = {"ml": "സ്ട്രിങ", "hi": "स्ट्रिंग", "ta": "ஸ்ட்ரிங்"}[tgt]
    assert any(t in out["sewing"] for t in thread) and pv in out["solar"]
    assert not any(t in out["solar"] for t in thread)


def test_t2_routes_samples_pack_files_and_install(packs, tmp_path):
    from fastapi.testclient import TestClient

    from server.app import create_app
    with TestClient(create_app(backend=FakeBackend(lambda t, c: t), db_path=tmp_path / "t.db", packs=packs)) as c:
        samples = c.get("/api/v2/samples").json()
        assert [s["id"] for s in samples] == ["T01", "T02", "T03", "T04", "T05"]
        assert all("expectedChecks" not in s for s in samples) and samples[3]["texts"]["ml"]
        dom = c.get("/api/packs/ml/files/domains.json").json()
        dom["domains"]["solar"]["senses"].append({"term": "panel", "pattern": r"\bpanel\b", "rewrite": "solar panel"})
        assert c.put("/api/packs/ml/files/domains.json", json=dom).status_code == 200
        r = c.post("/api/v2/translate", json={"text": "The panel is dirty.", "sourceLanguage": "en",
                                              "targetLanguage": "ml", "context": {"domain": "solar"}}).json()
        assert r["segments"][0]["prepared"] == "The solar panel is dirty."  # the edit is used at once
        dom["domains"]["solar"]["senses"][-1]["pattern"] = "(unclosed"
        assert c.put("/api/packs/ml/files/domains.json", json=dom).status_code == 400
        assert c.get("/api/packs/ml/files/secrets.txt").status_code == 400
        c.delete("/api/packs/ta")
        assert c.post("/api/packs/ta/install").json()["locale"] == "ta"
        base = c.post("/api/v2/translate", json={"text": "The meter showed -2.5 kW.", "sourceLanguage": "en",
                                                 "targetLanguage": "hi", "baseline": True}).json()
        assert base["baseline"] is True and base["separators"] == ["", ""]


def test_postfix_hyphen_and_question_mark():
    from engine import postfix
    assert postfix.fix_hyphens("Subtotal", "उप - कुल") == "उप-कुल"
    assert postfix.fix_hyphens("Prepared for [0].", "[0] - നായി തയ്യാറാക്കി.") == "[0]-നായി തയ്യാറാക്കി."
    assert postfix.fix_hyphens("Phase 1 - proposals", "चरण 1 - प्रस्ताव") == "चरण 1 - प्रस्ताव"
    assert postfix.fix_question_mark("Why did it stop?", "അത് എന്തുകൊണ്ട് നിന്നു.") == "അത് എന്തുകൊണ്ട് നിന്നു?"
    assert postfix.fix_question_mark("It stopped.", "അത് നിന്നു.") == "അത് നിന്നു."


def test_month_dates_localized_unless_protected():
    assert api.localize_dates("ഈ ഓഫർ 31 January 2027 വരെ", "ml") == "ഈ ഓഫർ 2027 ജനുവരി 31 വരെ"
    assert api.localize_dates("उद्धरण 31 January 2027 तक", "hi", ["31 January 2027"]) == "उद्धरण 31 January 2027 तक"
    assert api.localize_dates("valid 2027-01-31", "ml") == "valid 2027-01-31"
