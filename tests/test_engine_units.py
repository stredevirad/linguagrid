"""Fast unit tests for the engine (no model). Run: .venv\\Scripts\\python -m pytest -m "not slow" """
from __future__ import annotations

from collections import Counter

import pytest

from engine import langs, postfix, protect, segment, validate
from engine.pipeline import localize_batch
from tests.conftest import FakeBackend


# ---- langs ---------------------------------------------------------------------------------------------------
def test_langs():
    assert langs.to_flores("ml") == "mal_Mlym" and langs.to_flores("sw") == "swh_Latn"
    assert langs.is_rtl("ar") and not langs.is_rtl("hi")
    with pytest.raises(ValueError):
        langs.get("fr")


# ---- segment -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lang,text", [
    ("en", "Your site generated 412.5 kWh today. Visit https://solyield.com/x.y now!\n\n  - Is it Dr. Rao?  Yes.\n"),
    ("ml", "എന്റെ സോളാർ പാനലിൽ നിന്ന് ഇന്ന് വൈദ്യുതി കുറവാണ്. എന്താണ് പ്രശ്നം?\nഡിസ്പ്ലേയിൽ E-21 എന്ന് കാണിക്കുന്നു."),
    ("hi", "शुक्रिया, क्या मुझे कुछ भुगतान करना होगा? हाँ।   ठीक है"),
    ("ar", "مرحبا. كيف حالك؟\r\n\tأنا بخير."),
    ("sw", "Asante sana. Je, paneli zinahitaji kusafishwa pia?"),
    ("en", ""),
    ("en", "   \n  "),
])
def test_segment_is_lossless(lang, text):
    chunks = segment.split(text, lang)
    assert "".join(c.text for c in chunks) == text
    assert segment.join(chunks, [c.text for c in chunks if c.is_sentence]) == text


def test_segment_splits_sentences():
    chunks = segment.split("Hello there. A technician will visit.\nThanks!", "en")
    assert [c.text for c in chunks if c.is_sentence] == ["Hello there.", "A technician will visit.", "Thanks!"]
    ml = segment.split("ഇന്ന് വൈദ്യുതി കുറവാണ്. എന്താണ് പ്രശ്നം?", "ml")
    assert sum(c.is_sentence for c in ml) == 2


# ---- protect -------------------------------------------------------------------------------------------------
def test_mask_finds_every_kind_of_token():
    text = ("Hello {{customer}}, site {site_name} made 412.5 kWh (8% low) at 11:40 AM. Error E-21 on INV-02. "
            "Pay ₹1,250 via https://solyield.com/pay or ops@solyield.com. Ref [3], %s.")
    m = protect.mask(text)
    assert m.tokens == ["{{customer}}", "{site_name}", "412.5 kWh", "8%", "11:40 AM", "E-21", "INV-02", "₹1,250",
                        "https://solyield.com/pay", "ops@solyield.com", "[3]", "%s"]
    assert m.text.startswith("Hello [0], site [1] made [2] ([3] low) at [4]. Error [5] on [6].")
    assert protect.restore(m.text, m.tokens) == text


def test_mask_merges_touching_tokens_and_keeps_tags():
    m = protect.mask("<b>{{name}}</b> is <i>offline</i>.")
    assert m.tokens == ["<b>{{name}}</b>", "<i>", "</i>"]
    assert m.text == "[0] is [1]offline[2]."


def test_mask_accepts_extra_dnt_patterns():
    import re
    m = protect.mask("SolYield found a fault.", [re.compile(r"\bSolYield\b")])
    assert m.text == "[0] found a fault." and m.tokens == ["SolYield"]


def test_canonicalize_is_forgiving():
    text, counts = protect.canonicalize("A [ 0 ] B [൧] C [٢] D", "bracket")
    assert text == "A [0] B [1] C [2] D" and counts == Counter({0: 1, 1: 1, 2: 1})
    text, counts = protect.canonicalize("x zz0zz y ZZ 1 ZZ", "zz")
    assert text == "x [0] y [1]" and counts == Counter({0: 1, 1: 1})
    assert protect.with_style("a [0] b [1]", "zz") == "a ZZ0ZZ b ZZ1ZZ"


def test_restore_drops_duplicates_and_keeps_unknown_markers():
    assert protect.restore("[0] and [0] and [7]", ["{{x}}"]) == "{{x}} and  and [7]"


# ---- postfix -------------------------------------------------------------------------------------------------
def test_colon_lookalikes_become_colons():
    assert postfix.fix_colons("[0]Warning:[1] Clean.", "[0]चेतावनीः[1] साफ करें।") == "[0]चेतावनी:[1] साफ करें।"
    assert postfix.fix_colons("Warning: clean", "മുന്നറിയിപ്പ്ഃ വൃത്തിയാക്കുക") == "മുന്നറിയിപ്പ്: വൃത്തിയാക്കുക"
    assert postfix.fix_colons("Warning: clean", "எச்சரிக்கைஃ") == "எச்சரிக்கை:"


def test_real_words_with_visarga_or_aytham_survive():
    assert postfix.fix_colons("Note: sorrow", "नोटः दुःख") == "नोट: दुःख"       # mid-word visarga kept
    assert postfix.fix_colons("Note: steel", "குறிப்புஃ எஃகு") == "குறிப்பு: எஃகு"  # mid-word aytham kept
    assert postfix.fix_colons("No colon here", "अतः ठीक") == "अतः ठीक"           # no colon in source: no change


def test_tag_spacing():
    src = "[0]Warning:[1] Clean the panels."
    assert postfix.fix_tag_spacing(src, "[0] മുന്നറിയിപ്പ്: [1] വൃത്തിയാക്കുക.", ["<b>", "</b>"]) == \
        "[0]മുന്നറിയിപ്പ്:[1] വൃത്തിയാക്കുക."
    # non-tag tokens are left alone
    assert postfix.fix_tag_spacing("([0])", "( [0] )", ["8%"]) == "( [0] )"


# ---- validate ------------------------------------------------------------------------------------------------
def test_validate_reports_each_problem():
    tokens = ["{{a}}", "{{b}}"]
    kinds = lambda issues: sorted(i["type"] for i in issues)  # noqa: E731
    assert validate.validate("x", "y", Counter({0: 1, 1: 1}), tokens) == []
    assert kinds(validate.validate("x", "y", Counter({0: 1}), tokens)) == ["missing_token"]
    assert kinds(validate.validate("x", "y", Counter({0: 2, 1: 1, 5: 1}), tokens)) == ["duplicate_token",
                                                                                       "unknown_marker"]
    assert kinds(validate.validate("<b>x</b>", "</b>x<b>", Counter(), [])) == ["tags_out_of_order"]
    assert kinds(validate.validate("x", " ", Counter(), [])) == ["empty_output"]


# ---- translation memory --------------------------------------------------------------------------------------
def test_tm_human_entry_wins_and_glossary_version_matters(tm):
    tm.store("exact", "Site online", "machine-v1", "en", "hi", glossary_version="v1")
    assert tm.lookup_exact("Site online", "en", "hi", "v1").target_text == "machine-v1"
    assert tm.lookup_exact("Site online", "en", "hi", "v2") is None  # glossary changed -> stale
    tm.put_human("en", "hi", "  Site   online ", "human")
    assert tm.lookup_exact("Site online", "en", "hi", "v2").target_text == "human"
    assert tm.lookup_exact("Site online", "en", "hi", "v1").origin == "human"


# ---- pipeline with a scripted fake model ---------------------------------------------------------------------
def _drop(*markers):
    """A fake 'translation' that upper-cases the text and loses the given markers."""
    def rule(text, call):
        for m in markers:
            text = text.replace(m, "")
        return text.upper()
    return rule


def test_ladder_primary_ok(tm):
    r = localize_batch(["Call {{phone}} now."], "en", "hi", backend=FakeBackend(_drop()), tm=tm)[0]
    assert r["rung"] == "primary" and r["text"] == "CALL {{phone}} NOW." and not r["issues"]


def test_ladder_zz_retry_rescues_a_dropped_marker(tm):
    fb = FakeBackend(_drop("[0]"))  # drops [0] but keeps ZZ0ZZ
    r = localize_batch(["Call {{phone}} now."], "en", "hi", backend=fb, tm=tm)[0]
    assert r["rung"] == "zz_retry" and r["text"].count("{{phone}}") == 1 and not r["fallback_split"]
    assert fb.calls == 2


def test_ladder_split_is_last_resort_and_flagged(tm):
    fb = FakeBackend(_drop("[0]", "ZZ0ZZ"))
    r = localize_batch(["Call {{phone}} now."], "en", "hi", backend=fb, tm=tm)[0]
    assert r["rung"] == "split" and r["fallback_split"] and not r["needs_review"]
    assert r["text"] == "CALL {{phone}} NOW."
    assert [i["type"] for i in r["issues"]] == ["fallback_split"]
    assert tm.count() == 0  # split results are not remembered


def test_ladder_needs_review_never_drops_a_token(tm):
    fb = FakeBackend(lambda t, call: "garbage [9]")  # every rung is broken
    r = localize_batch(["Call {{phone}} at 11:40 now."], "en", "hi", backend=fb, tm=tm)[0]
    assert r["needs_review"] and r["rung"] == "needs_review"
    assert "{{phone}}" in r["text"] and "11:40" in r["text"]
    assert r["issues"]
    assert tm.count() == 0


def test_pattern_tier_reuses_translation_without_model_call(tm):
    fb = FakeBackend(lambda t, call: f"आज {t}")
    first = localize_batch(["Generated 412.5 kWh today"], "en", "hi", backend=fb, tm=tm)[0]
    assert first["rung"] == "primary" and fb.calls == 1
    second = localize_batch(["Generated 518.2 kWh today"], "en", "hi", backend=fb, tm=tm)[0]
    assert fb.calls == 1, "pattern tier must answer without the model"
    assert second["from_memory"] and second["rung"] == "memory_pattern"
    assert second["text"] == "आज Generated 518.2 kWh today"


def test_exact_tier_and_human_entries(tm):
    fb = FakeBackend()
    localize_batch(["Site online."], "en", "ml", backend=fb, tm=tm)
    r = localize_batch(["Site online."], "en", "ml", backend=fb, tm=tm)[0]
    assert fb.calls == 1 and r["from_memory"] and r["rung"] == "memory_exact"
    tm.put_human("en", "ml", "Site online.", "സൈറ്റ് ഓൺലൈനാണ്.")
    assert localize_batch(["Site online."], "en", "ml", backend=fb, tm=tm)[0]["text"] == "സൈറ്റ് ഓൺലൈനാണ്."


def test_raw_and_no_glossary_never_touch_the_tm(tm):
    tm.put_human("en", "hi", "Hello {{customer}}", "HUMAN")
    fb = FakeBackend(lambda t, call: "हैलो {{ग्राहक}}")
    raw = localize_batch(["Hello {{customer}}"], "en", "hi", mode="raw", backend=fb, tm=tm)[0]
    assert raw["text"] == "हैलो {{ग्राहक}}" and fb.inputs[-1] == ["Hello {{customer}}"]  # untouched, unmasked
    fb2 = FakeBackend(lambda t, call: t)
    ng = localize_batch(["Hello {{customer}}"], "en", "hi", mode="no_glossary", backend=fb2, tm=tm)[0]
    assert ng["text"] == "Hello {{customer}}" and not ng["from_memory"] and fb2.calls == 1
    assert tm.count() == 1  # only the human entry


def test_batching_dedup_and_untranslatable_segments(tm):
    fb = FakeBackend()
    out = localize_batch(["A.", "412.5 kWh", "A.", "", "B."], "en", "ta", backend=fb, tm=tm)
    assert [r["text"] for r in out] == ["T(A.)", "412.5 kWh", "T(A.)", "", "T(B.)"]
    assert fb.calls == 1 and fb.inputs[0] == ["A.", "B."]


def test_same_language_is_unchanged(tm):
    fb = FakeBackend()
    assert localize_batch(["Hi."], "en", "en", backend=fb, tm=tm)[0]["text"] == "Hi." and fb.calls == 0


def test_punctuation_glued_to_a_token_stays_glued():
    assert postfix.fix_tag_spacing("Hello [0], hi", "مرحبا [0] ، أهلا", ["{{customer}}"]) == "مرحبا [0]، أهلا"
    assert postfix.fix_tag_spacing("Hello [0] , hi", "मरहबा [0] , हाय", ["{{c}}"]) == "मरहबा [0] , हाय"


def test_space_between_a_token_and_the_full_stop_is_removed():
    src = "Hello [0], [1] detected a fault on your [2] inverter."
    assert postfix.fix_tag_spacing(src, "مرحبا [0]، [1] اكتشفت خطأ في عاكسك [2] .", ["{{c}}", "SolYield", "Sungrow"]) \
        == "مرحبا [0]، [1] اكتشفت خطأ في عاكسك [2]."
    # the source itself spaces its punctuation: leave the output alone
    assert postfix.fix_tag_spacing("See [0] .", "देखें [0] .", ["{{x}}"]) == "देखें [0] ."


# ---- Hindi full stop (native review, P2) ---------------------------------------------------------------------
@pytest.mark.parametrize("source,output,expected", [
    ("Raise a ticket under your AMC.", "अपने एएमसी के तहत एक टिकट उठाओ.", "अपने एएमसी के तहत एक टिकट उठाओ।"),
    # protected token right before the full stop ({{visit_date}}. / E-21.)
    ("Hello [0], a technician will visit on [1].", "नमस्ते [0], एक तकनीशियन पर दौरा करेगा [1].",
     "नमस्ते [0], एक तकनीशियन पर दौरा करेगा [1]।"),
    ("Call [0] if the inverter shows error [1].", "यदि इन्वर्टर त्रुटि दिखाता है तो [0] को कॉल करें [1]. ",
     "यदि इन्वर्टर त्रुटि दिखाता है तो [0] को कॉल करें [1]। "),
    ("Output was 412.5 today.", "आज उत्पादन 412.5 था।", "आज उत्पादन 412.5 था।"),  # decimal untouched
    ("Output was 412.5 today.", "आज उत्पादन 412.5", "आज उत्पादन 412.5"),            # no final dot: no change
    ("Contact Acme Pvt. Ltd.", "संपर्क करें Acme Pvt. Ltd.", "संपर्क करें Acme Pvt. Ltd."),  # abbreviation stays
    ("Is it online?", "क्या यह ऑनलाइन है.", "क्या यह ऑनलाइन है."),  # source did not end in '.'
    ("Wait...", "रुको...", "रुको..."),                                # ellipsis stays
])
def test_hindi_final_dot_becomes_danda(source, output, expected):
    assert postfix.fix_hindi_full_stop(source, output) == expected


def test_hindi_dot_fix_runs_only_for_hindi(tm):
    fb = FakeBackend(lambda t, call: "दौरा करेगा [0].")
    hi = localize_batch(["A technician will visit on {{visit_date}}."], "en", "hi", backend=fb, tm=tm)[0]
    assert hi["text"] == "दौरा करेगा {{visit_date}}।"
    fb = FakeBackend(lambda t, call: "ziara [0].")
    sw = localize_batch(["A technician will visit on {{visit_date}}."], "en", "sw", backend=fb, tm=tm)[0]
    assert sw["text"] == "ziara {{visit_date}}."
    raw = localize_batch(["Visit."], "en", "hi", "raw", backend=FakeBackend(lambda t, c: "दौरा."), tm=tm)[0]
    assert raw["text"] == "दौरा."  # raw mode shows the bare model, untouched


# ---- Malayalam broken chillu (native review, P2) -------------------------------------------------------------
@pytest.mark.parametrize("broken,fixed", [
    ("ഉയര് ത്തുക", "ഉയർത്തുക"),
    ("കീഴില് ഒരു", "കീഴിൽ ഒരു"),
    ("ഇൻവെര് റ്ററിലെ", "ഇൻവെർറ്ററിലെ"),
    ("അവള്", "അവൾ"),                                   # ള് at the end of the text
    ("നിങ്ങളുടെ എ. എം. സി. യുടെ കീഴില് ഒരു ടിക്കറ്റ് ഉയര് ത്തുക.",
     "നിങ്ങളുടെ എ. എം. സി. യുടെ കീഴിൽ ഒരു ടിക്കറ്റ് ഉയർത്തുക."),
])
def test_malayalam_chillu_is_repaired(broken, fixed):
    assert postfix.fix_malayalam_chillu(broken) == fixed


@pytest.mark.parametrize("correct", ["ആണ്", "കരാറിന്", "ജനറേഷന്", "എന്ന്", "കല്ല്",
                                     "പ്രതിവാര റിപ്പോർട്ട് ജനറേഷന് തിങ്കളാഴ്ചയാണു ഷെഡ്യൂൾ ചെയ്തിരിക്കുന്നത്."])
def test_malayalam_correct_words_are_left_alone(correct):
    assert postfix.fix_malayalam_chillu(correct) == correct


def test_malayalam_fix_runs_only_for_malayalam(tm):
    out = "കീഴില് ഒരു"
    ml = localize_batch(["Under one."], "en", "ml", backend=FakeBackend(lambda t, c: out), tm=tm)[0]
    assert ml["text"] == "കീഴിൽ ഒരു"
    ta = localize_batch(["Under one."], "en", "ta", backend=FakeBackend(lambda t, c: out), tm=tm)[0]
    assert ta["text"] == out


ZWNJ = "‌"


@pytest.mark.parametrize("raw,fixed", [
    ("ഓഫ്ലൈൻ", f"ഓഫ്{ZWNJ}ലൈൻ"),
    ("നിങ്ങൾ ഓഫ്ലൈനിലാണ്.", f"നിങ്ങൾ ഓഫ്{ZWNJ}ലൈനിലാണ്."),
    ("[0] ഓഫ് ലൈനിൽ ആണ്", f"[0] ഓഫ്{ZWNJ}ലൈനിൽ ആണ്"),          # the model's split spelling is joined too
    (f"ഓഫ്{ZWNJ}ലൈനാണ്", f"ഓഫ്{ZWNJ}ലൈനാണ്"),                 # already right: unchanged, no double ZWNJ
    ("ഓഫീസ് ലൈറ്റ്", "ഓഫീസ് ലൈറ്റ്"),                        # other words are left alone
])
def test_malayalam_offline_gets_zwnj(raw, fixed):
    assert postfix.fix_malayalam_offline(raw) == fixed


def test_malayalam_offline_fix_runs_in_the_pipeline_for_ml_only(tm):
    out = "[0] ഓഫ്ലൈൻ"
    ml = localize_batch(["{{id}} offline"], "en", "ml", backend=FakeBackend(lambda t, c: out), tm=tm)[0]
    assert ml["text"] == f"{{{{id}}}} ഓഫ്{ZWNJ}ലൈൻ" and not ml["issues"]
    ta = localize_batch(["{{id}} offline"], "en", "ta", backend=FakeBackend(lambda t, c: out), tm=tm)[0]
    assert ZWNJ not in ta["text"]


def test_new_postfix_rules_invalidate_cached_machine_translations(tm, monkeypatch):
    fb = FakeBackend()
    localize_batch(["Site online."], "en", "ml", backend=fb, tm=tm)
    localize_batch(["Site online."], "en", "ml", backend=fb, tm=tm)
    assert fb.calls == 1  # cached
    monkeypatch.setattr(postfix, "RULES_VERSION", postfix.RULES_VERSION + "-next")
    localize_batch(["Site online."], "en", "ml", backend=fb, tm=tm)
    assert fb.calls == 2  # cached with the old rules: translated again


def test_memory_hits_still_report_protected_tokens(tm):
    fb = FakeBackend()
    localize_batch(["Hello {{customer}}"], "en", "hi", backend=fb, tm=tm)
    r = localize_batch(["Hello {{customer}}"], "en", "hi", backend=fb, tm=tm)[0]
    assert r["rung"] == "memory_exact" and r["protected_tokens"] == ["{{customer}}"]


# ---- P3: things found while testing the format adapters --------------------------------------------------------
def test_placeholder_and_its_unit_or_currency_are_one_token():
    # ml wrote the word "percent" when only {{percent}} was hidden (P3)
    for text, token in [("{{percent}}% below expected", "{{percent}}%"), ("pack ({{size}} MB) now", "{{size}} MB"),
                        ("You saved ₹{{amount}} this week", "₹{{amount}}"), ("Output: {{kwh}} kWh", "{{kwh}} kWh")]:
        assert protect.mask(text).tokens == [token], text


def test_symbols_the_model_cannot_write_are_protected():
    # NLLB (the P1-P8 model) wrote " ⁇ " for — – ⚠ and turns CO₂ into CO2 (P3, scratch probe of the SentencePiece vocabulary)
    m = protect.mask("Report — {{site}}: 3 tonnes of CO₂ avoided ⚠ area of 20 m²")
    assert m.tokens == ["—", "{{site}}", "CO₂", "⚠", "m²"]
    assert protect.mask("well-known 10-12 items").tokens == []  # an ASCII hyphen is ordinary text


def test_validate_flags_unknown_character():
    issues = validate.validate("Report — X", "रिपोर्ट ⁇ X", Counter(), [])
    assert [i["type"] for i in issues] == ["unknown_character"]
    assert validate.validate("a ⁇ b", "a ⁇ b", Counter(), []) == []  # it was in the source already


def test_curly_quotes_are_folded_for_the_model_only():
    from engine.backends.indictrans2_ct2 import QUOTE_FOLD
    assert "Today’s “normal” «x»".translate(QUOTE_FOLD) == "Today's \"normal\" \"x\""


def test_mask_like_turns_a_human_translation_into_a_pattern():
    tokens = ["412.5 kWh", "412.5"]  # longest first: "412.5" must not match inside "412.5 kWh"
    assert protect.mask_like("आज 412.5 kWh, कल 412.5", tokens) == "आज [0], कल [1]"
    assert protect.mask_like("आज 412.5 kWh", ["412.5 kWh", "{{x}}"]) is None      # a token is missing
    assert protect.mask_like("{{x}} {{x}}", ["{{x}}"]) is None                     # ... or repeated
    assert protect.mask_like("<b>a</b> <b>b</b>", ["<b>", "</b>", "<b>", "</b>"]) is None  # which <b> is which?
    assert protect.mask_like("no tokens", []) is None


# ---- Malayalam old-style ZWJ chillus (MADLAD writes them; Step 2 of the overnight plan) ---------------------
VIR, ZWJ = "\u0d4d", "\u200d"


@pytest.mark.parametrize("old,atomic", [
    (f"\u0d30{VIR}{ZWJ}", "\u0d7c"),                       # ര്‍ -> ർ
    (f"\u0d32{VIR}{ZWJ}", "\u0d7d"),                       # ല്‍ -> ൽ
    (f"\u0d33{VIR}{ZWJ}", "\u0d7e"),                       # ള്‍ -> ൾ
    (f"\u0d23{VIR}{ZWJ}", "\u0d7a"),                       # ണ്‍ -> ൺ
    (f"\u0d28{VIR}{ZWJ}", "\u0d7b"),                       # ന്‍ -> ൻ
    (f"\u0d15{VIR}{ZWJ}", "\u0d7f"),                       # ക്‍ -> ൿ
    (f"നിങ്ങള{VIR}{ZWJ} ഓഫ്{ZWNJ}ലൈനിലാണ്", f"നിങ്ങൾ ഓഫ്{ZWNJ}ലൈനിലാണ്"),
    (f"\u0d0e\u0d28{VIR}{ZWJ}\u0d31\u0d46", f"\u0d0e\u0d28{VIR}\u0d31\u0d46"),  # old nta എന്‍റെ -> എന്റെ
])
def test_malayalam_zwj_chillu_becomes_atomic(old, atomic):
    assert postfix.fix_malayalam_zwj_chillu(old) == atomic


@pytest.mark.parametrize("keep", [
    f"ഓഫ്{ZWNJ}ലൈൻ",            # virama + ZWNJ is a different, correct thing
    "ആണ്", "കല്ല്", "ഉയർത്തുക",   # plain virama and atomic chillus are untouched
    f"\u0d2e{VIR}{ZWJ}",          # മ് + ZWJ: no chillu exists for മ, leave it
])
def test_malayalam_zwj_fix_leaves_other_text_alone(keep):
    assert postfix.fix_malayalam_zwj_chillu(keep) == keep


def test_zwj_chillu_fix_runs_in_the_pipeline_for_ml(tm):
    out = f"[0] നിങ്ങള{VIR}{ZWJ} ഓഫ്ലൈനിലാണ്"
    ml = localize_batch(["{{id}} you are offline"], "en", "ml", backend=FakeBackend(lambda t, c: out), tm=tm)[0]
    assert ml["text"] == f"{{{{id}}}} നിങ്ങൾ ഓഫ്{ZWNJ}ലൈനിലാണ്"


def test_machine_tm_key_includes_the_model(tm):
    """A different model never reuses another model's machine translations; human entries still apply."""
    class OtherModel(FakeBackend):
        cache_id = "other-model@1"
    first = FakeBackend()
    localize_batch(["Site online."], "en", "ml", backend=first, tm=tm)
    second = OtherModel()
    localize_batch(["Site online."], "en", "ml", backend=second, tm=tm)
    assert second.calls == 1  # not served from the first model's cache
    tm.put_human("en", "ml", "Site online.", "സൈറ്റ് ഓൺലൈൻ.")
    third = OtherModel(lambda t, c: "x")
    third.cache_id = "third@1"
    r = localize_batch(["Site online."], "en", "ml", backend=third, tm=tm)[0]
    assert third.calls == 0 and r["text"] == "സൈറ്റ് ഓൺലൈൻ." and r["memory_origin"] == "human"


def test_marker_glued_to_comma_is_spaced_for_the_model_and_stray_symbol_dropped():
    # measured 13 Dec: "Dear ZZ0ZZ," made IndicTrans2 write "ZZ0ZZ®" and drop the comma (ml and hi)
    assert protect.with_style("Dear [0], we [1]; x [2]: y", "zz") == "Dear ZZ0ZZ , we ZZ1ZZ ; x ZZ2ZZ : y"
    assert postfix.drop_stray_marker_symbols("Dear [0], we", "प्रिय [0]® हम") == "प्रिय [0] हम"
    assert postfix.drop_stray_marker_symbols("Brand[0]® here", "x [0]® y") == "x [0]® y"  # in the source: kept


def test_safeguard_flags_a_symbol_the_source_does_not_have():
    from engine import safeguards
    w = safeguards.check("Dear Asha, welcome.", "प्रिय Asha® स्वागत है।", "en", "hi")
    assert [x["type"] for x in w] == ["symbol_added"]


def test_indic_comma_read_as_colon_is_restored():
    assert postfix.fix_comma_read_as_colon("ഇൻവെർട്ടർ [0] കാണിക്കുന്നു, grid export.",
                                           "Inverter [0] shows : Grid export.") == "Inverter [0] shows, grid export."
    assert postfix.fix_comma_read_as_colon("Battery SOC 35% ആണ്, grid import.", "SOC is 35%: Continues.") \
        == "SOC is 35%, continues."
    assert postfix.fix_comma_read_as_colon("സമയം: 7:45", "Time: 7:45") == "Time: 7:45"  # the source has a colon
    assert postfix.fix_comma_read_as_colon("at 7:45, ok", "at 7:45 ok") == "at 7:45 ok"  # times untouched


def test_month_check_ignores_the_verb_may_and_accepts_inflected_malayalam():
    from engine import safeguards
    cues = {"months": ["ജനുവരി", "ഫെബ്രുവരി", "മാർച്ച്", "ഏപ്രിൽ", "മെയ്", "ജൂൺ", "ജൂലൈ", "ഓഗസ്റ്റ്", "സെപ്റ്റംബർ",
                       "ഒക്ടോബർ", "നവംബർ", "ഡിസംബർ"]}
    assert not safeguards._check_en_to_xx("You may try 3 times.", "നിങ്ങൾക്ക് 3 തവണ ശ്രമിക്കാം.", cues)
    assert not safeguards._check_en_to_xx("Your bill for November.", "നവംബറിലെ ബിൽ.", cues)
    assert safeguards._check_en_to_xx("Your bill for November.", "ബിൽ.", cues)[0]["type"] == "date_altered"


def test_indic_to_english_hides_only_the_values_the_model_mangles():
    m = protect.mask("ബിൽ ₹2,450, തീയതി 15/01/2027, E-21, 45 °C, 20%", kinds=protect.XX_EN_KINDS)
    assert m.tokens == ["₹2,450", "15/01/2027", "E-21", "45 °C"]  # 20% stays visible (copied fine by the model)
    assert protect.mask("on 1 February and March 3").tokens == ["1 February", "March 3"]


def test_drop_marker_fragments():
    from engine import postfix
    assert postfix.drop_marker_fragments("[0] ന്റെ ക്രെഡിറ്റ്.", "Credit of [0] applied to your bill.zz") == \
        "Credit of [0] applied to your bill."
    assert postfix.drop_marker_fragments("[0] the band", "[0] jazz band zz") == "[0] jazz band"  # jazz kept
    assert postfix.drop_marker_fragments("Sleep zz now", "Sleep zz now") == "Sleep zz now"  # in the source: kept


def test_space_after_sentence_end():
    from engine import postfix
    assert postfix.space_after_sentence_end("", "The inverter displays the [0] error.Pay [1] on [2].") == \
        "The inverter displays the [0] error. Pay [1] on [2]."
    for keep in ("Made in the U.S. Today", "It is 2.5 kW", "See file.txt now", "e.g. Kochi"):
        assert postfix.space_after_sentence_end("", keep) == keep


def test_drop_stray_latin1():
    from engine import postfix
    assert postfix.drop_stray_latin1("[0] ചതുരശ്ര മീറ്റർ", "Panels on a roof of [0] square meters.Â") == \
        "Panels on a roof of [0] square meters."
    assert postfix.drop_stray_latin1("Ângela", "Ângela said hi") == "Ângela said hi"
    assert postfix.drop_stray_latin1("x", "Âme and Ãna stay") == "Âme and Ãna stay"  # only a lone Â at the end / NBSP
    assert postfix.drop_stray_latin1("x", "Cost: 5\u00a0kW Â\u00a0") == "Cost: 5\u00a0kW\u00a0"
