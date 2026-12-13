"""Glossary, seed TM and confidence: fast tests, no model. Each glossary test uses its own small CSV, so editing
data/glossary.csv never breaks them (except the last few, which check the real file's promises)."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from engine import protect, quality
from engine.glossary import Glossary, get_glossary
from engine.paths import data_file
from engine.pipeline import localize_batch
from tests.conftest import FakeBackend

HEADER = "rule,source_term,replacement,languages,match,condition,note\n"
RULES = HEADER + "\n".join([
    "dnt,SolYield,,all,word_cs,,brand",
    "dnt,SMA,,all,word_cs,,acronym",
    r"dnt,\bINV-\d+\b,,all,regex,,inverter id",
    "dnt,Fronius,,hi,word_cs,,only protected for Hindi (test)",
    "rewrite,plant yield,solar site energy output,all,word,,",
    "rewrite,soiling loss,energy lost to dust on the panels,all,word,,",
    "rewrite,soiling,dust on the panels,all,word,,",
    "rewrite,AMC,annual maintenance contract,all,word_cs,,",
    "rewrite,lost generation,lost electricity production,ml,word,,only for Malayalam (test)",
    "replace,مت?حوّ?ل,عاكس,ar,regex,inverter !transformer,stem",
    "replace,ABC,XYZ,hi,word,,unconditional (test)",
]) + "\n"


@pytest.fixture
def glossary(tmp_path) -> Glossary:
    path = tmp_path / "glossary.csv"
    path.write_text(RULES, encoding="utf-8")
    return Glossary.from_csv(path)


# ---- loading -------------------------------------------------------------------------------------------------
def test_loads_every_rule_type(glossary):
    assert [len(glossary.dnts), len(glossary.rewrites), len(glossary.replaces)] == [4, 5, 2]
    assert len(glossary.version) == 10


def test_version_changes_when_the_file_changes(tmp_path, glossary):
    path = tmp_path / "glossary.csv"
    path.write_text(RULES + "dnt,Growatt,,all,word_cs,,\n", encoding="utf-8")
    assert Glossary.from_csv(path).version != glossary.version


def test_bad_rows_give_clear_errors(tmp_path):
    path = tmp_path / "g.csv"
    path.write_text(HEADER + "translate,x,y,all,word,,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown rule"):
        Glossary.from_csv(path)
    path.write_text(HEADER + "dnt,x,,all,fuzzy,,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown match"):
        Glossary.from_csv(path)


# ---- rewrite (step 2) ----------------------------------------------------------------------------------------
def test_rewrite_longest_term_first_and_only_once(glossary):
    assert glossary.rewrite("The soiling loss is high.", "en", "hi") == \
        "The energy lost to dust on the panels is high."  # not "dust on the panels loss"
    assert glossary.rewrite("Plant yield fell; soiling on string 3.", "en", "hi") == \
        "Solar site energy output fell; dust on the panels on string 3."


def test_rewrite_word_is_case_insensitive_and_whole_word(glossary):
    assert glossary.rewrite("SOILING and Soiling.", "en", "ta") == "Dust on the panels and Dust on the panels."
    assert glossary.rewrite("Desoilingx is not a word.", "en", "ta") == "Desoilingx is not a word."


def test_rewrite_word_cs_matches_exact_case_only(glossary):
    assert glossary.rewrite("Renew your AMC today.", "en", "ar") == \
        "Renew your annual maintenance contract today."  # mid-sentence: stays lower case
    assert glossary.rewrite("AMC renewal is due.", "en", "ar") == "Annual maintenance contract renewal is due."
    assert glossary.rewrite("The amc file.", "en", "ar") == "The amc file."


def test_rewrite_respects_languages(glossary):
    assert glossary.rewrite("Recover lost generation.", "en", "ml") == "Recover lost electricity production."
    assert glossary.rewrite("Recover lost generation.", "en", "hi") == "Recover lost generation."


def test_rewrite_never_touches_protected_tokens(glossary):
    text = "Open {{soiling}} at https://x.example/soiling-report for soiling."
    assert glossary.rewrite(text, "en", "hi") == \
        "Open {{soiling}} at https://x.example/soiling-report for dust on the panels."


def test_rewrite_only_for_english_sources(glossary):
    assert glossary.rewrite("soiling", "sw", "en") == "soiling"


# ---- dnt (step 3) --------------------------------------------------------------------------------------------
def test_dnt_word_cs_and_regex(glossary):
    import engine.protect as protect
    m = protect.mask("SolYield saw SMA and INV-07 fail; small sma text.", glossary.dnt_patterns("ta"))
    assert m.tokens == ["SolYield", "SMA", "INV-07"]


def test_dnt_respects_languages(glossary):
    import engine.protect as protect
    assert protect.mask("Fronius is fine.", glossary.dnt_patterns("hi")).tokens == ["Fronius"]
    assert protect.mask("Fronius is fine.", glossary.dnt_patterns("ml")).tokens == []


# ---- replace (step 5) ----------------------------------------------------------------------------------------
def test_replace_stem_in_every_arabic_form(glossary):
    src = "Restart the inverter."
    for model_word, fixed in [("محول", "عاكس"), ("المحول", "العاكس"), ("محولك", "عاكسك"), ("المتحول", "العاكس"),
                              ("محولات", "عاكسات")]:
        assert glossary.replace(f"أعد تشغيل {model_word}", src, "en", "ar") == f"أعد تشغيل {fixed}"


def test_replace_condition_and_negative_condition(glossary):
    out = "أعد تشغيل المحول"
    assert glossary.replace(out, "Check the transformer.", "en", "ar") == out          # no 'inverter'
    assert glossary.replace(out, "Restart the inverter and the transformer.", "en", "ar") == out  # '!transformer'
    assert glossary.replace(out, "Restart the Inverter.", "en", "ar") == "أعد تشغيل العاكس"


def test_replace_only_for_its_languages_and_english_sources(glossary):
    assert glossary.replace("محول ABC", "inverter", "en", "hi") == "محول XYZ"   # ar rule not for hi
    assert glossary.replace("ABC", "x", "en", "ml") == "ABC"
    assert glossary.replace("المحول", "inverter", "sw", "ar") == "المحول"        # condition is English


def test_whole_word_works_inside_indic_scripts(tmp_path):
    path = tmp_path / "g.csv"
    path.write_text(HEADER + "replace,कम,X,hi,word,,\n", encoding="utf-8")
    g = Glossary.from_csv(path)
    assert g.replace("बिजली कम है", "x", "en", "hi") == "बिजली X है"
    # Python's plain \b would match "कम" inside "कमी", because it treats the vowel sign ी as a non-word character
    assert g.replace("बिजली कमी है", "x", "en", "hi") == "बिजली कमी है"


# ---- the pipeline uses all three steps -----------------------------------------------------------------------
def test_pipeline_full_mode_uses_the_glossary(tm, glossary):
    fb = FakeBackend(lambda t, call: t.replace("inverter", "محول"))
    r = localize_batch(["SolYield: soiling on your inverter."], "en", "ar", backend=fb, tm=tm,
                       glossary=glossary)[0]
    # rewritten + brand masked; the model sees a space between a marker and ":" (protect.with_style)
    assert fb.inputs[0] == ["[0] : dust on the panels on your inverter."]
    assert r["text"] == "SolYield: dust on the panels on your عاكس." and r["protected_tokens"] == ["SolYield"]


def test_pipeline_no_glossary_mode_ignores_it(tm, glossary):
    fb = FakeBackend(lambda t, call: t.replace("inverter", "محول"))
    r = localize_batch(["SolYield: soiling on your inverter."], "en", "ar", "no_glossary", backend=fb, tm=tm,
                       glossary=glossary)[0]
    # no glossary rewrite; the CamelCase brand is still hidden by the built-in "brand" pattern (13 Dec, round 2)
    assert fb.inputs[0] == ["[0] : soiling on your inverter."]
    assert r["text"] == "SolYield: soiling on your محول."


def test_editing_the_glossary_makes_machine_memory_stale(tm, tmp_path, glossary):
    fb = FakeBackend()
    localize_batch(["Hello."], "en", "hi", backend=fb, tm=tm, glossary=glossary)
    localize_batch(["Hello."], "en", "hi", backend=fb, tm=tm, glossary=glossary)
    assert fb.calls == 1  # second call came from memory
    path = tmp_path / "glossary.csv"
    path.write_text(RULES + "dnt,Growatt,,all,word_cs,,\n", encoding="utf-8")
    localize_batch(["Hello."], "en", "hi", backend=fb, tm=tm, glossary=Glossary.from_csv(path))
    assert fb.calls == 2  # new glossary version: the old machine answer is not reused
    tm.put_human("en", "hi", "Hello.", "नमस्ते।")
    r = localize_batch(["Hello."], "en", "hi", backend=fb, tm=tm, glossary=glossary)[0]
    assert r["text"] == "नमस्ते।" and r["memory_origin"] == "human" and fb.calls == 2


# ---- seed TM -------------------------------------------------------------------------------------------------
def test_seed_csv_loads_as_human_entries(tm, tmp_path):
    seed = tmp_path / "seed.csv"
    seed.write_text("src,tgt,source_text,target_text\nen,ml,Site online.,സൈറ്റ് ഓൺലൈനാണ്.\nen,hi,,\n",
                    encoding="utf-8")
    assert tm.import_csv(seed) == 1
    assert tm.lookup_exact("Site online.", "en", "ml", "any-version").origin == "human"


def test_every_live_seed_row_keeps_its_protected_tokens():
    """data/seed_tm.csv is typed by people: every placeholder/tag/unit/DNT term of the English must appear in the
    translation as often as in the English, tags must still nest, and Malayalam "offline" must carry its ZWNJ."""
    from engine import postfix
    from engine.validate import tags_well_formed
    gloss = get_glossary()
    with data_file("seed_tm.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows
    for r in rows:
        source, target = r["source_text"], r["target_text"]
        english = gloss.rewrite(source, r["src"], r["tgt"])
        tokens = set(protect.mask(english, gloss.dnt_patterns(r["tgt"])).tokens)
        assert all(target.count(t) == english.count(t) for t in tokens), (r["tgt"], source)  # "</b>" may repeat
        assert tags_well_formed(target) or not tags_well_formed(source), (r["tgt"], source)
        if r["tgt"] == "ml":
            assert postfix.fix_malayalam_offline(target) == target, source


# ---- confidence ----------------------------------------------------------------------------------------------
def test_confidence_rules(tm, glossary):
    tm.put_human("en", "hi", "Approved.", "स्वीकृत।")
    echo = FakeBackend(lambda t, call: t)  # a "model" whose back-translation is perfect
    rs = localize_batch(["Approved.", "Site {{name}} is online.", "412.5 kWh"], "en", "hi", backend=echo, tm=tm,
                        glossary=glossary, confidence=True)
    assert [r["confidence"] for r in rs] == [100, 100, 100]  # human entry, perfect round trip, nothing to translate
    assert localize_batch(["Hi."], "en", "hi", backend=echo, tm=tm, glossary=glossary)[0]["confidence"] is None
    broken = FakeBackend(lambda t, call: "garbage [9]")
    r = localize_batch(["Call {{phone}} now."], "en", "hi", backend=broken, tm=tm, glossary=glossary,
                       confidence=True)[0]
    assert r["needs_review"] and r["confidence"] == 0


def test_confidence_drops_when_meaning_is_lost():
    assert quality.chrf("Clean the panels to recover lost output.", "Clean the panels to recover lost output.") == 100
    assert quality.chrf("Clean the panels to lose output.", "Clean the panels to recover lost output.") < 80


# ---- promises of the real data/glossary.csv ------------------------------------------------------------------
def test_real_glossary_never_rewrites_bare_generation_plant_or_yield():
    g = get_glossary()
    for text in ["Weekly report generation is scheduled for Monday.", "The plant manager called.",
                 "Expected yield for March."]:
        assert g.rewrite(text, "en", "hi") == text
    assert g.rewrite("Recover lost generation.", "en", "hi") == "Recover lost electricity production."


def test_real_glossary_keeps_solar_string_ids():
    import engine.protect as protect
    g = get_glossary()
    sentence = "Your plant yield dropped because of soiling on String 12."
    for lang in ["ar", "sw"]:  # they translated "string" as rope / wire: keep the ID as it is
        assert protect.mask(g.rewrite(sentence, "en", lang), g.dnt_patterns(lang)).tokens == ["String 12"], lang
    for lang in ["hi", "ml", "ta"]:  # fine without it (and ml moved a masked ID after the verb)
        assert protect.mask(g.rewrite(sentence, "en", lang), g.dnt_patterns(lang)).tokens == [], lang
    assert protect.mask("A stringent check on 3 sites.", g.dnt_patterns("ar")).tokens == []


def test_real_glossary_tamil_string_replace_needs_string_in_the_source():
    g = get_glossary()
    out = "3 வது கம்பி மீது பேனல்கள் மீது தூசி"  # measured ta output for "... soiling on string 3."
    assert g.replace(out, "Dust on the panels on string 3.", "en", "ta") == "3 வது ஸ்ட்ரிங் மீது பேனல்கள் மீது தூசி"
    assert g.replace(out, "Check the wire on panel 3.", "en", "ta") == out       # no "string": a real wire
    assert g.replace(out, "Dust on the panels on string 3.", "en", "hi") == out  # Tamil rule only
    assert g.replace("கம்பியில்", "string 3", "en", "ta") == "கம்பியில்"            # whole word only


def test_real_glossary_files_exist_in_data():
    root = Path(__file__).resolve().parent.parent
    assert (root / "data" / "glossary.csv").exists() and (root / "data" / "seed_tm.csv").exists()


def test_live_glossary_reads_quote_as_a_price_quotation_but_never_touches_the_verb():
    """Native review P4: ml (and hi/ta/sw) read "quote" as a citation. Only noun phrases are rewritten."""
    gloss = get_glossary()
    assert gloss.rewrite("This quote is valid until {{valid_until}}.", "en", "ta") ==         "This price quotation is valid until {{valid_until}}."
    assert gloss.rewrite("Maintenance Quote", "en", "sw") == "Maintenance price quotation"
    assert gloss.rewrite("Below is the quote for X. Get a quote.", "en", "ml") ==         "Below is the price quotation for X. Get a price quotation."
    for verb in ["please quote your site ID", "Please quote the error code.", "Quote your site ID when you call."]:
        assert gloss.rewrite(verb, "en", "hi") == verb
    assert gloss.rewrite("Open {{quote_link}} or quoted text.", "en", "hi") == "Open {{quote_link}} or quoted text."


def test_live_glossary_solar_system_is_a_power_system():
    """Native review P4: ml read "solar system" as the planets (സൌരയൂഥം)."""
    assert get_glossary().rewrite("Report a problem with your solar system", "en", "ml") ==         "Report a problem with your solar power system"
