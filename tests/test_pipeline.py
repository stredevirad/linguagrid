"""P1 tests against the real MADLAD model ("slow") plus language detection on the chat sample.

Each test maps to a line in CLAUDE.md "Known model behaviour" or the P1 prompt. Tests named test_raw_* prove the
bare model really has the problem (they document the model, they are not goals). The full-mode tests prove the
glossary (P2: jargon rewrites, brand names, the Arabic inverter word) fixes them.
Run all:  .venv\\Scripts\\python -m pytest        fast only:  .venv\\Scripts\\python -m pytest -m "not slow"
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine import segment
from engine.detect import detect
from engine.pipeline import localize_batch
from tests.conftest import CountingBackend

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ["hi", "ml", "ta", "ar", "sw"]
CUSTOMER = ("Hello {{customer}}, SolYield detected a fault on your Sungrow inverter. "
            "A technician will visit on %s.")
SITE = "Your site {site_name} generated 412.5 kWh today, 8% below the expected output."
WARNING = "<b>Warning:</b> Clean the solar panels to recover lost output."
# The three segments where [N] markers failed in evidence/retry_ladder_output.txt (hi, ml, ta). Each {{...}}
# masks to one marker, so the masked text equals the probe sentence exactly.
LADDER_CASES = [
    ("hi", "You saved {{amount}} on electricity this week.", ["{{amount}}"]),
    ("ml", "Call {{support_phone}} if the inverter shows error {{error_code}}.", ["{{support_phone}}",
                                                                                 "{{error_code}}"]),
    ("ta", "You saved {{amount}} on electricity this week.", ["{{amount}}"]),
]
JARGON = ["Your plant yield dropped because of soiling on string 3.",
          "Raise a ticket under your AMC.",
          "Clean the solar panels to recover lost generation.",
          "SolYield detected a fault on your inverter."]


def localize_text(text: str, src: str, tgt: str, mode: str, backend, tm=None) -> str:
    """Split into sentences, localize them in one batch, re-join with the original spacing (P3's text adapter)."""
    chunks = segment.split(text, src)
    sentences = [c.text for c in chunks if c.is_sentence]
    results = localize_batch(sentences, src, tgt, mode, backend=backend, tm=tm)
    return segment.join(chunks, [r["text"] for r in results])


# ---- language detection on the chat sample (no model needed) -------------------------------------------------
def test_detect_chat_sample():
    chat = json.loads((ROOT / "sample_content" / "chat_session.json").read_text(encoding="utf-8"))
    owners = [m["text"] for m in chat["messages"] if m["role"] == "owner"]
    techs = [m["text"] for m in chat["messages"] if m["role"] == "technician"]
    assert [detect(t) for t in owners] == ["ml", "ml", "hi", "sw"]
    assert [detect(t) for t in techs] == ["en"] * len(techs)


def test_detect_other_scripts_and_short_swahili():
    assert detect("உங்கள் இன்வெர்ட்டர் இயங்குகிறது") == "ta"
    assert detect("تم إصلاح العاكس INV-02 اليوم") == "ar"
    assert detect("Asante sana, fundi atakuja kesho?") == "sw"  # fastText alone said 'en' (P0)
    assert detect("Inverter INV-02 is offline.") == "en"


@pytest.mark.parametrize("text,lang", [
    ("Asante", "sw"), ("Habari", "sw"), ("Habari yako?", "sw"), ("Mambo vipi", "sw"),
    ("Paneli imeharibika", "sw"),                      # no list word: decided by word shape (vowel endings)
    ("Fundi atakuja lini?", "sw"),
    ("Hello", "en"), ("Thanks!", "en"), ("Inverter offline", "en"),
    ("Ya, the panel is fine now.", "en"),              # English with a "ya"-like token
    ("Check string 3 na INV-02", "en"),                # a stray "na" does not make it Swahili
])
def test_detect_short_latin_messages_without_a_model(text, lang):
    assert detect(text) == lang


# ---- placeholders --------------------------------------------------------------------------------------------
@pytest.mark.slow
def test_raw_model_translates_placeholder_names(model):
    for lang in TARGETS:
        raw = localize_batch([CUSTOMER], "en", lang, "raw", backend=model)[0]["text"]
        assert "{{customer}}" not in raw, f"{lang}: raw model kept the placeholder this time: {raw}"


@pytest.mark.slow
@pytest.mark.parametrize("lang", TARGETS)
def test_full_keeps_every_token(model, tm, lang):
    results = localize_batch([CUSTOMER, SITE, WARNING], "en", lang, "full", backend=model, tm=tm)
    for r, tokens in zip(results, [["{{customer}}", "%s"], ["{site_name}", "412.5 kWh", "8%"], ["<b>", "</b>"]]):
        for tok in tokens:
            assert r["text"].count(tok) == 1, f"{lang}: {tok} lost in {r['text']} ({r['issues']})"
        assert not r["needs_review"], r


@pytest.mark.slow
def test_site_name_and_kwh_survive_in_full_mode(model, tm):
    """NLLB (the P1-P8 model) dropped {site_name} / 412.5 kWh in raw ml and ar. MADLAD's raw output keeps them on
    this sentence (measured 13 Dec), so the test now checks the behaviour that matters: full mode keeps both."""
    for lang in ["ml", "ar"]:
        out = localize_batch([SITE], "en", lang, "full", backend=model, tm=tm)[0]
        assert out["text"].count("{site_name}") == 1 and out["text"].count("412.5 kWh") == 1, out


# ---- HTML tags and the colon quirk ----------------------------------------------------------------------------
@pytest.mark.slow
@pytest.mark.parametrize("lang", TARGETS)
def test_tags_kept_and_colon_not_turned_into_visarga(model, tm, lang):
    r = localize_batch([WARNING], "en", lang, "no_glossary", backend=model, tm=tm)[0]
    assert r["text"].startswith("<b>") and r["text"].count("</b>") == 1, r
    for sign in "ःഃஃ":
        assert sign + "</b>" not in r["text"], r["text"]
    assert ":</b>" in r["text"], r["text"]


# ---- the retry ladder on the evidence sentences ---------------------------------------------------------------
@pytest.mark.slow
@pytest.mark.parametrize("lang,sentence,tokens", LADDER_CASES)
def test_evidence_failures_come_back_with_all_tokens(model, tm, lang, sentence, tokens):
    r = localize_batch([sentence], "en", lang, "full", backend=model, tm=tm)[0]
    print(f"{lang} rung={r['rung']}: {r['text']}")
    for tok in tokens:
        assert r["text"].count(tok) == 1, r
    assert not r["needs_review"], r


# ---- translation memory --------------------------------------------------------------------------------------
@pytest.mark.slow
def test_pattern_tier_serves_second_number_without_model(model, tm):
    counting = CountingBackend(model)
    first = localize_batch(["Generated 412.5 kWh today"], "en", "hi", "full", backend=counting, tm=tm)[0]
    assert first["rung"] in ("primary", "zz_retry"), first
    calls = counting.calls
    second = localize_batch(["Generated 518.2 kWh today"], "en", "hi", "full", backend=counting, tm=tm)[0]
    assert counting.calls == calls, "the pattern tier must answer without a model call"
    assert second["from_memory"] and second["rung"] == "memory_pattern"
    assert "518.2 kWh" in second["text"] and "412.5" not in second["text"]


@pytest.mark.slow
def test_raw_mode_is_the_untouched_model_output(model, tm):
    direct = model.translate_batch([CUSTOMER], "en", "hi")[0]
    assert localize_batch([CUSTOMER], "en", "hi", "raw", backend=model, tm=tm)[0]["text"] == direct
    assert tm.count() == 0


# ---- solar jargon: the problems exist (P1) and the glossary fixes them (P2) -----------------------------------
# Crop / botanical / "human generation" words the bare model used for plant, yield and generation
# (evidence/jargon_output.txt and the raw runs in P1). None of them may appear in full mode.
WRONG_SENSE_WORDS = {
    "hi": ["पौधे", "पौधों", "उपज", "पीढ़ी"],
    "ml": ["സസ്യ", "വിളവ്", "തലമുറ"],
    "ta": ["தலைமுறை"],
    "ar": ["النبات", "الجيل"],
    "sw": ["Mazao", "mazao", "mimea", "mmea", "kizazi"],
}
PROBE_JARGON = [  # evidence/probe_jargon.py
    "Your plant yield dropped because of soiling on string 3.",
    "Your plant energy output dropped because of dust on the panels of panel string 3.",
    "Raise a ticket under your AMC.",
    "Raise a service request under your annual maintenance contract.",
]
RAW_JARGON_PROBLEMS = [  # (lang, sentence index, wrong word the bare MADLAD model uses, meaning) - measured 13 Dec
    ("hi", 0, "उपज", "crop yield"),
    ("ar", 0, "نبات", "botanical plant"),
    ("sw", 0, "mazao", "crops"),
    ("ta", 0, "மலம்", "faeces (for 'soiling')"),
    ("hi", 2, "पीढ़ी", "a human generation"),
    ("ml", 2, "തലമുറ", "a human generation"),
    ("ta", 2, "தலைமுறை", "a human generation"),
    ("sw", 2, "kizazi", "a human generation"),
]


@pytest.mark.slow
def test_raw_model_gets_solar_jargon_wrong(model):
    raw = {lang: model.translate_batch(JARGON, "en", lang) for lang in TARGETS}
    for lang, i, wrong, meaning in RAW_JARGON_PROBLEMS:
        assert wrong in raw[lang][i], f"{lang}: expected the known mistake ({meaning}) in {raw[lang][i]}"
    assert "தூசி" not in raw["ta"][0], "ta: 'soiling' should NOT come out as dust without the glossary"
    assert "صيانة" not in raw["ar"][1], "ar: AMC is not understood as a maintenance contract"
    assert "محول" in raw["ar"][3], "ar: inverter comes out as transformer"
    assert "SolYield" not in raw["ml"][3], "ml: the brand name is transliterated"


@pytest.mark.slow
def test_full_fixes_solar_jargon(model, tm):
    full = {lang: [r["text"] for r in localize_batch(JARGON, "en", lang, "full", backend=model, tm=tm)]
            for lang in TARGETS}
    for lang, i, wrong, _ in RAW_JARGON_PROBLEMS:
        assert wrong not in full[lang][i], f"{lang}: {full[lang][i]}"
    assert "محول" not in full["ar"][3] and "عاكس" in full["ar"][3], full["ar"][3]
    for lang in TARGETS:
        assert "SolYield" in full[lang][3], f"{lang}: brand name lost in {full[lang][3]}"


@pytest.mark.slow
@pytest.mark.parametrize("lang", TARGETS)
def test_full_mode_has_no_crop_or_botanical_words(model, tm, lang):
    outputs = [r["text"] for r in localize_batch(PROBE_JARGON + JARGON, "en", lang, "full", backend=model, tm=tm)]
    for out in outputs:
        for wrong in WRONG_SENSE_WORDS[lang]:
            assert wrong not in out, f"{lang}: {wrong!r} (wrong sense) in {out}"


@pytest.mark.slow
def test_report_generation_is_not_rewritten(model, tm):
    counting = CountingBackend(model)
    localize_batch(["Weekly report generation is scheduled for Monday."], "en", "hi", "full", backend=counting, tm=tm)
    assert counting.inputs == [["Weekly report generation is scheduled for Monday."]]  # what the model was given


# ---- reverse direction ---------------------------------------------------------------------------------------
@pytest.mark.slow
def test_reverse_direction_on_chat_sample(model, tm):
    chat = json.loads((ROOT / "sample_content" / "chat_session.json").read_text(encoding="utf-8"))
    owners = [m["text"] for m in chat["messages"] if m["role"] == "owner"]
    # "?" checks that the second sentence of a message was not lost
    expected_words = [["solar", "today.", "?"], ["E-21"], ["pay", "?"], ["panels", "clean", "?"]]
    for text, words in zip(owners, expected_words):
        out = localize_text(text, detect(text), "en", "full", model, tm)
        print(f"{detect(text)} -> en: {out}")
        assert out.isascii(), out
        for w in words:
            assert w.lower() in out.lower(), f"{w!r} missing in {out!r}"
