"""P3 format adapters: plain text, i18n JSON + bundles, chat, HTML, Markdown, DOCX.

Fast tests use a fake model that upper-cases text (markers like [0] survive, so anything NOT upper-cased in the
output was protected). Tests marked slow run the real MADLAD model on the sample_content files.
Every test uses a temporary TM / bundle database - never data/linguagrid.db - but the LIVE data/glossary.csv and
data/seed_tm.csv, which is what the app uses.
"""
from __future__ import annotations

import copy
import io
import json
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from docx import Document

from engine import bundles, pipeline
from engine.bundles import BundleStore, flatten_strings, key_of
from engine.formats import chat, html_md, i18n_json, text
from engine.formats.docx import localize_docx
from engine.glossary import default_path
from engine.paths import data_file
from engine.tm import TranslationMemory
from tests.conftest import FakeBackend

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "sample_content"
DOCX_FIXTURE = ROOT / "tests" / "fixtures" / "sample_report.docx"
TARGETS = ["hi", "ml", "ta", "ar", "sw"]
PLACEHOLDER = re.compile(r"\{\{\w+\}\}")


def upper() -> FakeBackend:
    return FakeBackend(lambda t, call: t.upper())


@pytest.fixture
def batch_calls(monkeypatch):
    """Records every pipeline.localize_batch call as (src, tgt, texts) - to check 'one call per language'."""
    calls = []
    real = pipeline.localize_batch

    def counting(texts, src, tgt, mode="full", **kw):
        calls.append((src, tgt, list(texts)))
        return real(texts, src, tgt, mode, **kw)

    monkeypatch.setattr(pipeline, "localize_batch", counting)
    return calls


@pytest.fixture
def seeded_tm(tm):
    tm.import_csv(data_file("seed_tm.csv"))  # the live human translations, in a temporary database
    return tm


@pytest.fixture
def store(tmp_path):
    return BundleStore(tmp_path / "bundles.db")


def load_json(name: str) -> dict:
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


# ---- live data files -------------------------------------------------------------------------------------------
def test_adapters_use_the_live_glossary_in_data(tm):
    assert default_path() == ROOT / "data" / "glossary.csv"
    fake = FakeBackend(lambda t, call: t)
    text.localize_texts(["Check string 3 now."], "en", "sw", backend=fake, tm=tm)
    # the "string N" rule for ar/sw exists only in data/glossary.csv (the repo-root starter copy lacks it)
    assert fake.inputs == [["Check [0] now."]]


def test_shared_tm_loads_the_live_seed_file(monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "_default_tm", None)
    monkeypatch.setattr(pipeline, "TranslationMemory", lambda: TranslationMemory(tmp_path / "shared.db"))
    seeds = data_file("seed_tm.csv")
    assert seeds == ROOT / "data" / "seed_tm.csv"
    rows = len(seeds.read_text(encoding="utf-8").strip().splitlines()) - 1
    assert rows > 0 and pipeline.get_tm().count() == rows


# ---- text: the shared core -------------------------------------------------------------------------------------
@pytest.mark.parametrize("source", [
    "<i>One sentence. Two sentences.</i>",
    "First.<br>Second one. <a href=\"http://x.y/a.b\">Link text. More</a> end.",
    "\n  <b>Safety alert:</b> fault detected. Do not touch.  \n",
    "<b>a</b> and <b>b</b>. Next one.",
    "",
])
def test_pieces_are_lossless_and_keep_tag_pairs_together(source):
    parts = text.pieces(source, "en")
    assert "".join(p for p, _ in parts) == source
    from engine.validate import tags_well_formed
    assert all(tags_well_formed(p) for p, translate in parts if translate)


def test_peel_wrapper_lets_wrapped_sentences_be_translated_one_by_one():
    assert [p for p, tr in text.pieces("<i>One. Two.</i>", "en") if tr] == ["One.", "Two."]


def test_text_that_never_balances_is_still_sent_sentence_by_sentence():
    source = "Contact <support@solyield.com> today. We reply within a day. Thanks."
    parts = text.pieces(source, "en")
    assert "".join(p for p, _ in parts) == source
    assert [p for p, tr in parts if tr] == ["Contact <support@solyield.com> today.", "We reply within a day.",
                                            "Thanks."]


def test_paragraphs_are_split_into_sentences_with_one_batch_per_language(tm, batch_calls):
    fake = upper()
    texts = ["Hello! Our system shows inverter INV-02 stopped.\n\nIs the display showing an error code?",
             "Thank you.  E-21 is a grid voltage fault."]
    for tgt in ("ml", "hi"):
        out = text.localize_texts(texts, "en", tgt, backend=fake, tm=tm)
        assert out[0]["text"] == ("HELLO! OUR SYSTEM SHOWS INVERTER INV-02 STOPPED.\n\n"
                                  "IS THE DISPLAY SHOWING AN ERROR CODE?")
        assert out[1]["text"] == "THANK YOU.  E-21 IS A GRID VOLTAGE FAULT."
    assert [(s, t) for s, t, _ in batch_calls] == [("en", "ml"), ("en", "hi")]
    assert batch_calls[0][2] == ["Hello!", "Our system shows inverter INV-02 stopped.",
                                 "Is the display showing an error code?", "Thank you.",
                                 "E-21 is a grid voltage fault."]


def test_a_person_s_translation_of_a_whole_paragraph_wins(tm):
    fake = upper()
    tm.put_human("en", "ml", "You are offline. Changes will sync later.", "HUMAN ML")
    out = text.localize_texts(["You are offline. Changes will sync later."], "en", "ml", backend=fake, tm=tm)
    assert out[0]["text"] == "HUMAN ML" and fake.calls == 0
    assert out[0]["segments"][0]["memory_origin"] == "human"
    # no_glossary never reads the TM
    out = text.localize_texts(["You are offline. Changes will sync later."], "en", "ml", "no_glossary",
                              backend=fake, tm=tm)
    assert out[0]["text"] == "YOU ARE OFFLINE. CHANGES WILL SYNC LATER."


def test_a_person_s_translation_of_a_wrapped_single_sentence_wins(tm):
    # "<b>Total</b>" is peeled to "Total" before the pipeline, so only the whole-text lookup can find the edit
    tm.put_human("en", "ml", "<b>Total</b>", "<b>ആകെ</b>")
    fake = upper()
    out = text.localize_texts(["<b>Total</b>"], "en", "ml", backend=fake, tm=tm)
    assert out[0]["text"] == "<b>ആകെ</b>" and fake.calls == 0


def test_localize_text_detects_the_source(tm):
    res = text.localize_text("ഡിസ്പ്ലേയിൽ E-21 എന്ന് കാണിക്കുന്നു.", "auto", ["en"], backend=upper(), tm=tm)
    assert res["source"] == "ml" and "E-21" in res["targets"]["en"]["text"]
    assert res["targets"]["en"]["summary"]["segments"] == 1


# ---- i18n JSON + bundles -----------------------------------------------------------------------------------------
def test_json_keeps_keys_plurals_placeholders_and_non_strings(tm, store, batch_calls):
    data = load_json("field_app.en.json")
    data["settings"]["max_photos"] = 5
    data["help"] = {"steps": ["Open the app.", "Tap {{button}}."]}
    res = i18n_json.localize_json(data, "en", ["ml", "ar"], store=store, backend=upper(), tm=tm)
    assert [t for _, t, _ in batch_calls] == ["ml", "ar"]  # one localize_batch call per language
    for lang in ("ml", "ar"):
        out = res[lang]["json"]
        assert [key_of(p) for p, _ in flatten_strings(out)] == [key_of(p) for p, _ in flatten_strings(data)]
        assert {"open_issues_one", "open_issues_other"} <= set(out["dashboard"])
        assert out["dashboard"]["open_issues_one"] == "{{count}} OPEN SERVICE REQUEST"
        assert out["dashboard"]["greeting"] == "GOOD MORNING, {{name}}"
        assert out["issues"]["insulation_fault"].startswith("<b>SAFETY ALERT:</b>")
        assert out["settings"]["max_photos"] == 5 and out["help"]["steps"][1] == "TAP {{button}}."
        assert res[lang]["reused_keys"] == [] and not res[lang]["issues"]
    assert store.get("field_app", "en").data == data
    assert store.get("field_app", "ml").data == res["ml"]["json"]


def test_json_incremental_sync_add_change_delete_and_keep_human_edit(tm, store):
    fake = upper()
    v1 = load_json("field_app.en.json")
    first = i18n_json.localize_json(v1, "en", ["ml"], store=store, backend=fake, tm=tm)["ml"]
    assert len(first["translated_keys"]) == len(flatten_strings(v1))

    edited = store.edit_key("field_app", "ml", "app.title", "സോളാർ ഫീൽഡ് സഹായി", tm=tm)
    assert edited.data["app"]["title"] == "സോളാർ ഫീൽഡ് സഹായി"
    assert tm.lookup_human("Solar Field Assistant", "en", "ml").target_text == "സോളാർ ഫീൽഡ് സഹായി"

    v2 = copy.deepcopy(v1)
    v2["issues"]["new_key"] = "Inverter restarted."                       # add
    v2["dashboard"]["greeting"] = "Good afternoon, {{name}}"               # change
    del v2["report"]["co2"]                                                # delete
    calls_before = fake.calls
    second = i18n_json.localize_json(v2, "en", ["ml"], store=store, backend=fake, tm=tm)["ml"]
    assert sorted(second["translated_keys"]) == ["dashboard.greeting", "issues.new_key"]
    assert len(second["reused_keys"]) == len(flatten_strings(v2)) - 2
    assert "co2" not in second["json"]["report"]
    assert second["json"]["app"]["title"] == "സോളാർ ഫീൽഡ് സഹായി"       # the human edit survived the sync
    assert second["json"]["dashboard"]["greeting"] == "GOOD AFTERNOON, {{name}}"
    assert fake.inputs[calls_before:] == [["Good afternoon, [0]", "Inverter restarted."]]  # file order
    assert store.get("field_app", "ml").data == second["json"]


def test_edit_of_a_two_sentence_string_is_remembered_per_sentence(tm, store):
    data = {"app": {"offline_banner": "You are offline. Changes will sync when you reconnect."}}
    i18n_json.localize_json(data, "en", ["ml"], store=store, backend=upper(), tm=tm)
    store.edit_key("field_app", "ml", "app.offline_banner", "നിങ്ങൾ ഓഫ്‌ലൈനാണ്. വീണ്ടും കണക്റ്റ് ചെയ്യുമ്പോൾ മാറ്റങ്ങൾ സമന്വയിപ്പിക്കും.",
                   tm=tm)
    assert tm.lookup_human("You are offline.", "en", "ml").target_text == "നിങ്ങൾ ഓഫ്‌ലൈനാണ്."
    with pytest.raises(KeyError):
        store.edit_key("field_app", "ml", "app.missing", "x", tm=tm)


def test_existing_targets_from_the_caller(tm, store):
    data = {"a": "Mark as resolved", "b": "Assign to technician"}
    # no bundle saved yet: a caller-supplied translation is trusted and only the missing key is translated
    res = i18n_json.localize_json(data, "en", ["ml"], store=store, backend=upper(), tm=tm,
                                  existing_targets={"ml": {"a": "പരിഹരിച്ചതായി അടയാളപ്പെടുത്തുക"}})["ml"]
    assert res["reused_keys"] == ["a"] and res["translated_keys"] == ["b"]
    # an empty existing bundle forces a full re-translation
    res = i18n_json.localize_json(data, "en", ["ml"], store=store, backend=upper(), tm=tm,
                                  existing_targets={"ml": {}})["ml"]
    assert res["translated_keys"] == ["a", "b"]


def test_no_glossary_and_raw_never_read_or_save_bundles(tm, store):
    data = {"a": "Mark as resolved"}
    for mode in ("no_glossary", "raw"):
        res = i18n_json.localize_json(data, "en", ["ml"], store=store, backend=upper(), tm=tm, mode=mode)["ml"]
        assert res["translated_keys"] == ["a"]
    assert store.list() == []


def test_bundle_list_and_shared_store_location():
    assert bundles.BundleStore.__init__.__defaults__[0] == ROOT / "data" / "linguagrid.db"


# ---- chat ----------------------------------------------------------------------------------------------------------
def test_chat_replay_detects_each_message_and_answers_in_the_owner_s_language(tm, batch_calls):
    messages = load_json("chat_session.json")["messages"]
    out = chat.localize_chat(messages, backend=upper(), tm=tm)
    assert [m["source_lang"] for m in out] == ["ml", "en", "ml", "en", "hi", "en", "sw", "en"]
    assert [m["target_lang"] for m in out] == ["en", "ml", "en", "ml", "en", "hi", "en", "sw"]
    assert [m["original"] for m in out] == [m["text"] for m in messages]
    assert out[6]["detection"]["method"] == "swahili-words"
    pairs = [(s, t) for s, t, _ in batch_calls]
    assert sorted(pairs) == sorted(set(pairs)) and len(pairs) == 6  # one call per (source, target) pair


def test_chat_uses_engine_detect(monkeypatch, tm):
    from engine import detect
    monkeypatch.setattr(detect, "detect_details", lambda t: {"lang": "ta", "method": "test", "confidence": 1.0})
    out = chat.localize_chat([{"role": "owner", "text": "anything"}], backend=upper(), tm=tm)
    assert out[0]["source_lang"] == "ta" and out[0]["detection"]["method"] == "test"


def test_technician_writing_first_is_left_untranslated_unless_a_default_is_given(tm):
    msgs = [{"role": "technician", "text": "Hello, how can we help?"}]
    assert chat.localize_chat(msgs, backend=upper(), tm=tm)[0]["text"] == "Hello, how can we help?"
    out = chat.localize_chat(msgs, default_lang="ml", backend=upper(), tm=tm)[0]
    assert out["target_lang"] == "ml" and out["text"] == "HELLO, HOW CAN WE HELP?"


def test_translate_one_message(tm):
    res = chat.translate_message("शुक्रिया, क्या मुझे कुछ भुगतान करना होगा?", "auto", "en", backend=upper(), tm=tm)
    assert res["detected"] == "hi" and res["detection"]["method"] == "script" and res["issues"] == []


# ---- HTML ----------------------------------------------------------------------------------------------------------
TRANSLATED_ATTRS = {"alt", "title", "placeholder", "lang", "dir"}


def tag_structure(html: str) -> list:
    """Every tag with its non-translated attributes, in order."""
    soup = BeautifulSoup(html, "html.parser")
    return [(t.name, sorted((k, str(v)) for k, v in t.attrs.items() if k not in TRANSLATED_ATTRS))
            for t in soup.find_all(True)]


def test_html_form_sample(tm, batch_calls):
    html = (SAMPLES / "service_request_form.html").read_text(encoding="utf-8")
    res = html_md.localize_html(html, "en", ["ar", "ml"], backend=upper(), tm=tm)
    assert len(batch_calls) == 2
    ar = BeautifulSoup(res["ar"]["html"], "html.parser")
    assert tag_structure(res["ar"]["html"]) == tag_structure(html)
    assert ar.form["dir"] == "rtl" and ar.form["lang"] == "ar"
    assert ar.find("input", id="name")["placeholder"] == "ENTER YOUR FULL NAME"
    assert ar.find("input", id="site")["placeholder"] == "FOR EXAMPLE SY-1042"
    assert [o.text for o in ar.find_all("option")][:2] == ["LOW ENERGY OUTPUT", "INVERTER SHOWS AN ERROR"]
    assert ar.find("label", attrs={"for": "problem"}).text == "WHAT IS THE PROBLEM?"
    ml = BeautifulSoup(res["ml"]["html"], "html.parser")
    assert ml.form["lang"] == "ml" and not ml.form.has_attr("dir")


def test_html_inline_tags_and_placeholders_are_kept(tm):
    html = (SAMPLES / "maintenance_quote.template.html").read_text(encoding="utf-8")
    out = html_md.localize_html(html, "en", ["ta"], backend=upper(), tm=tm)["ta"]["html"]
    assert tag_structure(out) == tag_structure(html)
    assert PLACEHOLDER.findall(out) == PLACEHOLDER.findall(html)
    # the live glossary rewrites "quote" -> "price quotation" before the (fake) model sees it
    assert "PRICE QUOTATION FOR <b>{{service_type}}</b> AT <i>{{site_name}}</i> ({{capacity_kwp}} kWp)." in out


def test_html_never_translates_code_script_style_or_comments(tm):
    html = ('<html><head><title>Site report</title><style>p {color: red}</style></head><body>'
            '<!-- internal note --><p>Run <code>reset inverter</code> now. See <img alt="Solar panel" src="p.png">'
            ' and <a href="https://solyield.com/help" title="Help page">the guide</a>.</p>'
            '<pre>raw text</pre><script>var greeting = "hello";</script>Loose text here</body></html>')
    out = html_md.localize_html(html, "en", ["ar"], backend=upper(), tm=tm)["ar"]["html"]
    soup = BeautifulSoup(out, "html.parser")
    assert soup.html["dir"] == "rtl" and soup.html["lang"] == "ar"
    assert soup.title.text == "SITE REPORT"
    assert soup.code.text == "reset inverter" and soup.pre.text == "raw text"
    assert soup.style.text == "p {color: red}" and 'var greeting = "hello";' in soup.script.text
    assert "<!-- internal note -->" in out
    assert soup.img["alt"] == "SOLAR PANEL" and soup.img["src"] == "p.png"
    assert soup.a["href"] == "https://solyield.com/help" and soup.a["title"] == "HELP PAGE"
    assert soup.a.text == "THE GUIDE" and "LOOSE TEXT HERE" in out


# ---- Markdown ------------------------------------------------------------------------------------------------------
def test_markdown_keeps_structure(tm, batch_calls):
    md = (SAMPLES / "weekly_report.template.md").read_text(encoding="utf-8")
    md += "\n```\ninverter --reset\n```\n- Run `reboot` and read [the guide](https://solyield.com/g).\n"
    out = html_md.localize_markdown(md, "en", ["ml"], backend=upper(), tm=tm)["ml"]["markdown"]
    assert len(batch_calls) == 1
    src_lines, out_lines = md.split("\n"), out.split("\n")
    assert len(out_lines) == len(src_lines)
    for s, o in zip(src_lines, out_lines):
        assert re.match(r"^\s*(#+ |\d+\. |- |\|)?", s).group(0) == re.match(r"^\s*(#+ |\d+\. |- |\|)?", o).group(0)
        assert s.count("|") == o.count("|") and s.count("**") == o.count("**")
        assert s.endswith("  ") == o.endswith("  ")  # hard line breaks kept
    assert PLACEHOLDER.findall(out) == PLACEHOLDER.findall(md)
    assert "|---|---|---|" in out and "inverter --reset" in out
    assert "# WEEKLY SOLAR HEALTH REPORT — {{site_name}}" in out
    assert "**WEEK:** {{week_start}} TO {{week_end}}  " in out
    assert "**{{energy_kwh}} kWh**" in out and "**{{performance_pct}}%**" in out
    assert out_lines[src_lines.index(next(l for l in src_lines if l.startswith("*This")))].startswith("*THIS REPORT")
    assert "- RUN `reboot` AND READ [THE GUIDE](https://solyield.com/g)." in out


def test_markdown_table_cell_from_human_memory_keeps_cell_spacing(tm):
    """A human entry for a whole cell must not eat the spaces around it ("| x |", not "|x|")."""
    tm.put_human("en", "ml", "Inverter {{id}} offline for {{h}} hours", "ഇൻവെർട്ടർ {{id}} {{h}} മണിക്കൂർ ഓഫ്‌ലൈനായിരുന്നു")
    md = "| Issue | Status |\n|---|---|\n| Inverter {{id}} offline for {{h}} hours | Resolved |"
    out = html_md.localize_markdown(md, "en", ["ml"], backend=upper(), tm=tm)["ml"]["markdown"]
    assert out.split("\n")[2] == "| ഇൻവെർട്ടർ {{id}} {{h}} മണിക്കൂർ ഓഫ്‌ലൈനായിരുന്നു | RESOLVED |"


def test_markdown_inline_conversion_round_trips():
    for s in ["**Week:** {{a}}", "Clean *now* or __soon__ ~~never~~", "Run `x` and see [link](http://a.b)"]:
        tagged, keeps = html_md.md_to_tags(s)
        assert "*" not in tagged and "`" not in tagged
        assert html_md.tags_to_md(tagged, keeps) == s
    assert html_md.tags_to_md("<md-b> सप्ताह:</md-b>", []) == "**सप्ताह:**"  # a space inside ** breaks bold


# ---- DOCX --------------------------------------------------------------------------------------------------------
def runs(paragraph) -> list[tuple]:
    return [(r.text, bool(r.bold), bool(r.italic)) for r in paragraph.runs]


def test_docx_fixture_round_trip(tm, batch_calls):
    data = DOCX_FIXTURE.read_bytes()
    res = localize_docx(data, "en", ["ml"], backend=upper(), tm=tm)["ml"]
    assert len(batch_calls) == 1
    doc, src = Document(io.BytesIO(res["docx"])), Document(io.BytesIO(data))
    p = doc.paragraphs
    assert p[0].text == "WEEKLY SOLAR HEALTH REPORT" and p[0].style.name == src.paragraphs[0].style.name
    assert runs(p[1]) == [("YOUR SOLAR SITE PRODUCED ", False, False), ("412.5 kWh", True, False),
                          (" THIS WEEK, WHICH IS 92% OF THE EXPECTED ENERGY OUTPUT.", False, False)]
    assert ("REDUCING OUTPUT", False, True) in runs(p[2]) and "SY-1042" in p[2].text
    assert runs(p[3]) == [("CLEAN THE PANELS BEFORE FRIDAY TO RECOVER LOST ENERGY OUTPUT.", False, False)]
    assert p[4].text == "STATUS:\tRESOLVED" and runs(p[4])[0] == ("STATUS:", True, False)
    assert p[5].text == "DEAR {{customer_name}}, THANK YOU FOR CHOOSING SolYield." and p[6].text == "2026-12-05"
    table = doc.tables[0]
    assert [c.text for c in table.rows[0].cells] == ["ISSUE", "ESTIMATED LOSS", "STATUS"]
    assert all(r.bold for c in table.rows[0].cells for r in c.paragraphs[0].runs)
    assert [c.text for c in table.rows[2].cells] == ["INVERTER INV-02 OFFLINE FOR 6 HOURS", "21 kWh", "RESOLVED"]
    assert doc.sections[0].footer.paragraphs[0].text == "THIS REPORT WAS GENERATED AUTOMATICALLY."
    assert res["summary"]["needs_review"] == 0 and res["summary"]["issues"] == []


def test_docx_runs_split_by_word_on_invisible_properties_are_one_text(tm):
    fake = upper()
    out = localize_docx(DOCX_FIXTURE.read_bytes(), "en", ["ml"], backend=fake, tm=tm)["ml"]
    assert "Today’s output is normal." in fake.inputs[0]  # one clean sentence, no <fN> tags inside the word
    p = Document(io.BytesIO(out["docx"])).paragraphs[7]
    assert runs(p) == [("TODAY’S OUTPUT IS NORMAL.", False, False)]


@pytest.mark.parametrize("lang", ["ml", "ar"])
def test_docx_bold_and_italic_also_set_for_complex_scripts(tm, lang):
    out = localize_docx(DOCX_FIXTURE.read_bytes(), "en", [lang], backend=upper(), tm=tm)[lang]["docx"]
    doc = Document(io.BytesIO(out))
    all_runs = [r for p in doc.paragraphs for r in p.runs] +                [r for row in doc.tables[0].rows for c in row.cells for p in c.paragraphs for r in p.runs]
    for r in all_runs:
        rpr = r._r.rPr
        for prop, twin in (("w:b", "w:bCs"), ("w:i", "w:iCs")):
            if rpr is not None and rpr.find(qn(prop)) is not None:
                names = [c.tag.split("}")[1] for c in rpr]
                assert names.index(twin[2:]) == names.index(prop[2:]) + 1, (r.text, names)
    assert any(r.bold for r in all_runs)


def test_docx_formatting_follows_words_the_model_moves(tm):
    # a "language" that puts the first protected token first: the bold run must move with it
    def front(t, call):
        return re.sub(r"^(.*?)(\[0\])", r"\2 \1", t, count=1).upper() if "[0]" in t else t.upper()
    out = localize_docx(DOCX_FIXTURE.read_bytes(), "en", ["hi"], backend=FakeBackend(front), tm=tm)["hi"]
    p = Document(io.BytesIO(out["docx"])).paragraphs[1]
    assert runs(p)[0] == ("412.5 kWh", True, False) and not any(b for _, b, _ in runs(p)[1:])


def test_docx_arabic_is_right_to_left(tm):
    out = localize_docx(DOCX_FIXTURE.read_bytes(), "en", ["ar"], backend=upper(), tm=tm)["ar"]["docx"]
    doc = Document(io.BytesIO(out))
    assert all(p._p.pPr is not None and p._p.pPr.find(qn("w:bidi")) is not None for p in doc.paragraphs)
    assert all(r._r.rPr.find(qn("w:rtl")) is not None for p in doc.paragraphs for r in p.runs)
    assert doc.tables[0]._tbl.tblPr.find(qn("w:bidiVisual")) is not None
    for p in doc.paragraphs:  # schema order: <w:bidi/> must come before <w:spacing>, <w:jc>, <w:rPr> ...
        names = [c.tag.split("}")[1] for c in p._p.pPr]
        assert all(names.index("bidi") < names.index(n) for n in ("spacing", "jc", "rPr") if n in names)


def qn(tag: str) -> str:
    from docx.oxml.ns import qn as _qn
    return _qn(tag)


# ---- the real model on the sample content ------------------------------------------------------------------------
TOKENS = re.compile(r"\{\{\w+\}\}%?|₹\{\{\w+\}\}|</?b>|CO₂|\bkWh\b|\bDC\b|\bMB\b")


@pytest.mark.slow
def test_real_field_app_in_all_five_languages(model, seeded_tm, store):
    data = load_json("field_app.en.json")
    res = i18n_json.localize_json(data, "en", TARGETS, store=store, backend=model, tm=seeded_tm)
    source = {key_of(p): t for p, t in flatten_strings(data)}
    for lang in TARGETS:
        assert res[lang]["summary"]["needs_review"] == 0, lang
        for path, out in flatten_strings(res[lang]["json"]):
            src = source[key_of(path)]
            assert sorted(TOKENS.findall(out)) == sorted(TOKENS.findall(src)), (lang, src, out)
            assert "⁇" not in out
    # resync with one changed key: only that key reaches the model
    data["dashboard"]["greeting"] = "Good evening, {{name}}"
    again = i18n_json.localize_json(data, "en", ["ml"], store=store, backend=model, tm=seeded_tm)["ml"]
    assert again["translated_keys"] == ["dashboard.greeting"] and "{{name}}" in again["json"]["dashboard"]["greeting"]


@pytest.mark.slow
def test_real_chat_replay(model, seeded_tm):
    out = chat.localize_chat(load_json("chat_session.json")["messages"], backend=model, tm=seeded_tm)
    assert [m["target_lang"] for m in out] == ["en", "ml", "en", "ml", "en", "hi", "en", "sw"]
    assert "E-21" in out[2]["text"] and "display" in out[2]["text"].lower()
    assert "INV-02" in out[1]["text"] and "11:40 AM" in out[1]["text"]
    assert "?" in out[0]["text"] and out[0]["text"].count(".") + out[0]["text"].count("?") >= 2  # both sentences
    assert all(not m["issues"] for m in out)


@pytest.mark.slow
@pytest.mark.parametrize("lang", ["ml", "ar"])
def test_real_html_and_markdown(model, seeded_tm, lang):
    for name in ("service_request_form.html", "maintenance_quote.template.html"):
        html = (SAMPLES / name).read_text(encoding="utf-8")
        res = html_md.localize_html(html, "en", [lang], backend=model, tm=seeded_tm)[lang]
        # same tags and attributes; inline tags may change order (ml human seed: <i>{{site_name}}</i>-ലെ
        # <b>{{service_type}}</b>-നുള്ള ... - Malayalam puts the site first)
        assert sorted(tag_structure(res["html"])) == sorted(tag_structure(html))
        assert sorted(PLACEHOLDER.findall(res["html"])) == sorted(PLACEHOLDER.findall(html))
        assert "⁇" not in res["html"] and res["summary"]["needs_review"] == 0
    md = (SAMPLES / "weekly_report.template.md").read_text(encoding="utf-8")
    res = html_md.localize_markdown(md, "en", [lang], backend=model, tm=seeded_tm)[lang]
    out = res["markdown"]
    assert sorted(PLACEHOLDER.findall(out)) == sorted(PLACEHOLDER.findall(md))
    assert out.split("\n")[0].startswith("# ") and "—" in out.split("\n")[0] and "⁇" not in out
    assert out.count("|") == md.count("|") and out.count("**") == md.count("**") and "CO₂" in out


@pytest.mark.slow
@pytest.mark.parametrize("lang", ["ml", "ar"])
def test_real_docx(model, seeded_tm, lang):
    res = localize_docx(DOCX_FIXTURE.read_bytes(), "en", [lang], backend=model, tm=seeded_tm)[lang]
    doc = Document(io.BytesIO(res["docx"]))
    bold = [r.text for r in doc.paragraphs[1].runs if r.bold]
    assert bold == ["412.5 kWh"]
    assert "{{customer_name}}" in doc.paragraphs[5].text and "SolYield" in doc.paragraphs[5].text
    assert "INV-02" in doc.tables[0].rows[2].cells[0].text
    assert res["summary"]["needs_review"] == 0
    assert all("⁇" not in p.text for p in doc.paragraphs)
