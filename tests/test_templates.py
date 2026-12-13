"""P4: locale formatting (engine/locale_fmt.py) and reusable templates (engine/templates.py)."""
from __future__ import annotations

import io
import re
import time
from decimal import Decimal

import pytest
from babel.numbers import format_decimal
from bs4 import BeautifulSoup
from docx import Document

from engine import locale_fmt, pipeline
from engine.formats import docx as docx_fmt
from engine.formats import html_md
from engine.locale_fmt import format_date, format_money, format_number, format_value, indian_group
from engine.paths import ROOT, data_file
from engine.templates import (FSI, PDI, NotLocalizedError, TemplateError, TemplateStore, placeholders,
                              seed_samples)
from tests.conftest import FakeBackend

SAMPLES = ROOT / "sample_content"
ALL = ["en", "hi", "ml", "ta", "ar", "sw"]
INDIAN = ["en", "hi", "ml", "ta"]
LATIN_DIGIT = re.compile(r"[0-9]")
ARABIC_INDIC_DIGIT = re.compile("[٠-٩]")


def upper() -> FakeBackend:
    return FakeBackend(lambda t, call: t.upper())


@pytest.fixture
def store(tmp_path):
    return TemplateStore(tmp_path / "templates.db")  # never the real data/linguagrid.db


@pytest.fixture
def forbid_model(monkeypatch):
    """Call it after localize(): from then on any model call fails the test (render must not translate)."""
    def forbid():
        def boom(*a, **k):
            raise AssertionError("render called the model")
        monkeypatch.setattr(pipeline, "get_backend", boom)
        monkeypatch.setattr(pipeline, "localize_batch", boom)
    return forbid


# ---- Indian grouping (Babel does not do it for ml_IN / ta_IN currency) ------------------------------------------
def test_indian_group():
    assert [indian_group(s) for s in ["0", "999", "1000", "125000", "1250000", "123456789"]] == \
        ["0", "999", "1,000", "1,25,000", "12,50,000", "12,34,56,789"]


@pytest.mark.parametrize("lang", INDIAN)
def test_rupees_use_lakh_grouping_in_all_four_indian_locales(lang):
    assert format_money(125000, lang) == "₹1,25,000"
    assert format_money(125000.5, lang) == "₹1,25,000.50"
    assert format_money("1,25,000.50", lang) == "₹1,25,000.50"
    assert format_money(-125000.5, lang) == "-₹1,25,000.50"
    assert format_money(-125000, lang) == "-₹1,25,000"
    assert format_money(123456789, lang) == "₹12,34,56,789"
    assert format_money(999.99, lang) == "₹999.99"
    assert format_money(125000.004, lang) == "₹1,25,000"  # rounded to paise first, then .00 dropped
    assert format_money(-0.001, lang) == "₹0"  # never "-₹0"
    assert format_money(Decimal("0.1") + Decimal("0.2"), lang) == "₹0.30"


@pytest.mark.parametrize("lang", INDIAN)
def test_indian_numbers_match_babel_format_decimal(lang):
    for v in [0, 7, 999, 1000, 12345, 125000, 1250000.5, 412.5, 7184.6, -125000.25, 123456789, 0.125, -0.5,
              98765.4321]:
        assert format_number(v, lang) == format_decimal(Decimal(str(v)), locale=locale_fmt.LOCALES[lang]), v
    assert format_number(1250000.5, lang) == "12,50,000.5"
    assert format_number(412.5, lang, decimals=2) == "412.50"
    assert format_number(-0.0001, lang) == "0"


def test_swahili_kenya_shillings_and_no_currency_conversion():
    assert format_money(125000, "sw", "KES") == "KSh\xa0125,000"
    assert format_money(125000.5, "sw") == "KSh\xa0125,000.50"  # KES is Swahili's own currency
    assert "Ksh" not in format_money(-125000, "sw", "KES")
    inr = format_money(125000, "sw", "INR")  # a Kochi quote read in Swahili is still in rupees
    assert "₹" in inr and "KSh" not in inr and "125,000" in inr
    assert format_number(1250000.5, "sw") == "1,250,000.5"


def test_arabic_digits_setting_applies_to_numbers_money_and_dates():
    on = [format_number(1250000.5, "ar", arabic_digits=True), format_money(125000.5, "ar", arabic_digits=True),
          format_date("2026-12-05", "ar", arabic_digits=True),
          format_value(92.3, "percent", "ar", arabic_digits=True)]
    off = [format_number(1250000.5, "ar"), format_money(125000.5, "ar"), format_date("2026-12-05", "ar"),
           format_value(92.3, "percent", "ar")]
    assert all(ARABIC_INDIC_DIGIT.search(t) and not LATIN_DIGIT.search(t) for t in on), [ascii(t) for t in on]
    assert all(LATIN_DIGIT.search(t) and not ARABIC_INDIC_DIGIT.search(t) for t in off), [ascii(t) for t in off]
    assert off[0] == "1,250,000.5"
    assert format_number(1250000.5, "hi", arabic_digits=True) == "12,50,000.5"  # the setting is Arabic only


def test_long_local_dates():
    assert format_date("2026-12-05", "en") == "5 December 2026"
    assert format_date("2026-12-05", "hi") == "5 दिसंबर 2026"
    assert "ഡിസംബർ" in format_date("2026-12-05", "ml") and "2026" in format_date("2026-12-05", "ml")
    assert "டிசம்பர்" in format_date("2026-12-05", "ta")
    assert format_date("2026-12-05", "sw") == "5 Desemba 2026"
    with pytest.raises(ValueError):
        format_date("05/12/2026", "en")


def test_format_value_types_keep_units_in_the_template():
    assert format_value(7184.6, "kwh", "ml") == "7,184.6"  # "{{energy_kwh}} kWh": the unit is template text
    assert format_value(92.3, "percent", "en") == "92.3"
    assert format_value("INV-03", "text", "ar") == "INV-03"
    with pytest.raises(ValueError):
        format_value(1, "colour", "en")
    with pytest.raises(ValueError):
        format_number("abc", "en")


# ---- templates -------------------------------------------------------------------------------------------------
def _weekly(store):
    seed_samples(store)
    return store.get_by_name("Weekly solar health report")


def test_seed_samples_is_insert_only(store):
    assert seed_samples(store) == 3
    t = store.get_by_name("Maintenance quote")
    store.update(t.id, sample_values={"total_price": 1})
    assert seed_samples(store) == 0
    assert store.get(t.id).sample_values == {"total_price": 1}  # a user's edit is never overwritten
    assert [x.kind for x in store.list()] == ["markdown", "html", "form"]


def test_variables_get_types_and_undeclared_ones_are_text(store):
    t = store.create("t", "markdown", "Hi {{name}}, you saved {{amount}}.", variables={"amount": "money"})
    assert t.variables == [{"name": "name", "type": "text"}, {"name": "amount", "type": "money"}]
    with pytest.raises(TemplateError):
        store.create("bad", "markdown", "{{x}}", variables={"x": "colour"})
    with pytest.raises(TemplateError):
        store.create("bad", "pdf", "{{x}}")
    with pytest.raises(TemplateError):
        store.create("t", "markdown", "duplicate name")


def test_weekly_report_renders_in_all_six_languages_under_one_second_without_the_model(store, tm, forbid_model):
    t = _weekly(store)
    fb = upper()
    results = store.localize(t.id, backend=fb, tm=tm)
    assert sorted(results) == ["ar", "hi", "ml", "sw", "ta"] and fb.calls == 5  # one batch per language
    assert all(not r["issues"] for r in results.values())
    assert sorted(store.get(t.id).localized) == ["ar", "hi", "ml", "sw", "ta"]

    forbid_model()
    start = time.perf_counter()
    out = {lang: store.render(t.id, lang) for lang in ALL}
    assert time.perf_counter() - start < 1.0
    for lang, r in out.items():
        assert not r["missing"] and "{{" not in r["body"], lang
        assert r["dir"] == ("rtl" if lang == "ar" else "ltr")
    assert "**7,184.6 kWh**" in out["en"]["body"] and "**92.3%**" in out["en"]["body"]
    assert "₹53,884.50" in out["en"]["body"] and "₹53,884.50" in out["ml"]["body"]
    assert "23 November 2026" in out["en"]["body"] and "Kakkanad Rooftop, Kochi" in out["en"]["body"]
    assert "| Inverter INV-03 offline for 6.5 hours | 148.2 kWh | Resolved |" in out["en"]["body"]
    assert out["ar"]["locale"] == "ar_AE" and out["ml"]["locale"] == "ml_IN"
    assert ARABIC_INDIC_DIGIT.search(store.render(t.id, "ar", arabic_digits=True)["body"])
    assert not ARABIC_INDIC_DIGIT.search(out["ar"]["body"])


def test_quote_html_lakh_total_escaping_and_rtl(store, tm, forbid_model):
    seed_samples(store)
    t = store.get_by_name("Maintenance quote")
    store.localize(t.id, ["ml", "ar"], backend=upper(), tm=tm)
    forbid_model()
    ml = store.render(t.id, "ml")["body"]
    assert "<b>₹1,25,000</b>" in ml and "₹96,600" in ml and "ഡിസംബർ" in ml
    ar = store.render(t.id, "ar", {**t.sample_values, "customer_name": "<script>x</script> & Co"})
    assert ar["dir"] == "rtl"
    soup = BeautifulSoup(ar["body"], "html.parser")
    assert all(el.get("dir") == "rtl" for el in soup.find_all(recursive=False))
    assert "<script>" not in ar["body"] and "&lt;script&gt;x&lt;/script&gt; &amp; Co" in ar["body"]


def test_arabic_weekly_report_isolates_the_site_name_in_the_heading(store, tm, forbid_model):
    """The Arabic heading "... — {{site_name}}" showed as "Kakkanad Rooftop, — Kochi" on the S24: the Latin value
    was not isolated from the Arabic text and the dash. In RTL output every value is wrapped FSI ... PDI (Markdown
    has no tags); left-to-right languages are unchanged."""
    t = _weekly(store)
    store.localize(t.id, ["ar", "ml"], backend=upper(), tm=tm)
    forbid_model()
    ar = store.render(t.id, "ar")["body"]
    heading = ar.splitlines()[0]
    assert heading.startswith("# ") and heading.endswith(f"{FSI}Kakkanad Rooftop, Kochi{PDI}"), heading
    types = t.types()
    for name, raw in t.sample_values.items():  # every value is isolated, exactly as Babel/locale_fmt wrote it
        value = format_value(raw, types.get(name, "text"), "ar", currency=t.currency)
        assert f"{FSI}{value}{PDI}" in ar, name
    assert f"**{FSI}7,184.6{PDI} kWh**" in ar  # Markdown bold still wraps the isolated value (unit is template text)
    assert ar.count(FSI) == ar.count(PDI) == len(placeholders(t.kind, t.body))
    ml = store.render(t.id, "ml")["body"]
    assert FSI not in ml and PDI not in ml and "<bdi>" not in ml


def test_arabic_html_values_use_bdi_in_text_and_marks_in_attributes(store, tm, forbid_model):
    """HTML: <bdi> only in text; a value inside a tag (attribute) or a text-only element such as <textarea> gets the
    invisible FSI/PDI marks instead, so no tag is ever written into an attribute. Values are escaped first."""
    body = ('<p title="Site {{site_name}}">Report for {{site_name}}.</p>'
            '<input placeholder="{{customer}}"><textarea>{{customer}}</textarea><title>{{site_name}}</title>')
    t = store.create("attrs", "html", body)
    store.localize(t.id, ["ar"], backend=upper(), tm=tm)
    forbid_model()
    value = 'Meera "M" <b>Nair</b> & Co'
    r = store.render(t.id, "ar", {"site_name": value, "customer": value})
    soup = BeautifulSoup(r["body"], "html.parser")
    p = soup.find("p")
    assert p["title"].endswith(f"{FSI}{value}{PDI}")  # attribute: marks, value intact after unescaping
    assert p.find("bdi").get_text() == value and p.find("bdi").find("b") is None  # text: <bdi>, escaped value
    assert soup.find("input")["placeholder"] == f"{FSI}{value}{PDI}"
    for name in ("textarea", "title"):
        el = soup.find(name)
        assert el.find("bdi") is None and el.get_text() == f"{FSI}{value}{PDI}", name
    for tag in re.findall(r"<[^>]*>", r["body"]):  # no <bdi> written inside another tag
        assert tag.count("<") == 1 and "bdi" not in tag.lower().replace("<bdi>", "").replace("</bdi>", ""), tag
    assert "<b>Nair</b>" not in r["body"]


def test_form_template_has_no_variables_and_is_rtl_in_arabic(store, tm, forbid_model):
    seed_samples(store)
    t = store.get_by_name("Service request form")
    assert t.variables == []
    store.localize(t.id, ["ar"], backend=upper(), tm=tm)
    forbid_model()
    r = store.render(t.id, "ar", {})
    form = BeautifulSoup(r["body"], "html.parser").find("form")
    assert form["dir"] == "rtl" and form["lang"] == "ar" and r["missing"] == []
    assert BeautifulSoup(r["body"], "html.parser").find("input", id="site")["placeholder"].startswith("FOR EXAMPLE")


def test_missing_values_stay_visible_and_are_listed(store, tm):
    t = store.create("t", "markdown", "Dear {{name}}, pay {{amount}} by {{due}}.",
                     variables={"amount": "money", "due": "date"})
    r = store.render(t.id, "en", {"amount": 125000})
    assert r["body"] == "Dear {{name}}, pay ₹1,25,000 by {{due}}." and r["missing"] == ["name", "due"]


def test_new_body_deletes_versions_but_a_rename_does_not(store, tm):
    t = store.create("t", "markdown", "Hello {{name}}.")
    store.localize(t.id, ["sw"], backend=upper(), tm=tm)
    store.update(t.id, name="greeting")
    assert store.render(t.id, "sw", {"name": "Asha"})["body"] == "HELLO Asha."
    store.update(t.id, body="Goodbye {{name}}.")
    assert store.get(t.id).localized == []
    with pytest.raises(NotLocalizedError):
        store.render(t.id, "sw", {"name": "Asha"})
    store.delete(t.id)
    with pytest.raises(TemplateError):
        store.get(t.id)


def test_lost_or_doubled_placeholder_is_reported(store, tm, monkeypatch):
    t = store.create("t", "markdown", "Hello {{name}}, site {{site}}.")
    monkeypatch.setattr(html_md, "localize_markdown", lambda md, src, targets, **kw: {
        lang: {"markdown": "Hola {{name}} {{name}}.", "segments": [], "summary": {"issues": []}} for lang in targets})
    issues = store.localize(t.id, ["sw"])["sw"]["issues"]
    assert sorted(i["token"] for i in issues) == ["{{name}}", "{{site}}"]
    assert all(i["type"] == "placeholder_mismatch" for i in issues)
    assert store.version(t.id, "sw")["issues"] == issues


# ---- docx templates ----------------------------------------------------------------------------------------------
def _docx_with_split_placeholders() -> bytes:
    doc = Document()
    p = doc.add_paragraph()
    p.add_run("Quote for ")
    p.add_run("{{site").bold = True   # Word often splits a placeholder over runs
    p.add_run("_name}}").bold = True
    p.add_run(": total ")
    p.add_run("{{total}}")
    p.add_run(".")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Valid until {{valid_until}}."
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def test_docx_fill_placeholders_across_runs():
    data = _docx_with_split_placeholders()
    assert placeholders("docx", data) == ["site_name", "total", "valid_until"]
    filled = docx_fmt.fill_placeholders(data, re.compile(r"\{\{(\w+)\}\}"),
                                        lambda m: {"site_name": "Kochi", "total": "₹1,25,000"}.get(m.group(1)))
    doc = Document(io.BytesIO(filled))
    p = doc.paragraphs[0]
    assert p.text == "Quote for Kochi: total ₹1,25,000."
    assert [r.text for r in p.runs if r.bold] == ["Kochi", ""]  # the value takes the formatting where it starts
    assert doc.tables[0].cell(0, 0).text == "Valid until {{valid_until}}."  # None = left alone


def test_docx_template_localize_then_render_ml(store, tm, forbid_model):
    t = store.create("docx quote", "docx", _docx_with_split_placeholders(),
                     variables={"total": "money", "valid_until": "date"},
                     sample_values={"site_name": "Kakkanad Rooftop, Kochi", "total": 125000,
                                    "valid_until": "2026-12-31"})
    with pytest.raises(TemplateError):
        store.create("bad docx", "docx", "not bytes")
    assert not store.localize(t.id, ["ml"], backend=upper(), tm=tm)["ml"]["issues"]
    forbid_model()
    r = store.render(t.id, "ml")
    doc = Document(io.BytesIO(r["body"]))
    text = "\n".join(p.text for p in doc.paragraphs) + doc.tables[0].cell(0, 0).text
    assert "{{" not in text and "₹1,25,000" in text and "Kakkanad Rooftop, Kochi" in text and "ഡിസംബർ" in text


# ---- real model ----------------------------------------------------------------------------------------------
@pytest.mark.slow
def test_weekly_report_real_model_all_languages(store, tm, model, forbid_model):
    tm.import_csv(data_file("seed_tm.csv"))  # the live human translations, in a temporary database
    t = _weekly(store)
    results = store.localize(t.id, backend=model, tm=tm)
    for lang, r in results.items():
        assert not [i for i in r["issues"] if i["type"] == "placeholder_mismatch"], lang
        assert r["summary"]["needs_review"] == 0, lang
    ml_body = store.version(t.id, "ml")["body"]
    assert "| ഇൻവെർട്ടർ {{inverter_id}} {{downtime_hours}} മണിക്കൂർ ഓഫ്‌ലൈനായിരുന്നു |" in ml_body
    assert "ഓൺലൈ" not in ml_body  # "offline" must never become "online"

    forbid_model()
    start = time.perf_counter()
    out = {lang: store.render(t.id, lang) for lang in ALL}
    assert time.perf_counter() - start < 1.0
    assert all(not r["missing"] and "{{" not in r["body"] for r in out.values())
    assert "₹53,884.50" in out["ml"]["body"] and "7,184.6 kWh" in out["ta"]["body"]
    assert out["ar"]["dir"] == "rtl"
