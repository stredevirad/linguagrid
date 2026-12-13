"""I4: proposal robustness (engine/proposals.py).

(a) every starter-kit template x every customer x en/ml/hi renders; totals are recomputed here INDEPENDENTLY (own
    Decimal code, HALF-UP, 2 places) and compared with both the numbers and the formatted strings; no {{...}} is left;
    every literal (customer name, proposal ID, site ID) appears unchanged.
(b) fuzzed inputs never crash; each shows a visible issue where something is off, drafts a label for a new ID, and
    formats deterministically (same input -> byte-identical output).
(c) re-rendering a saved variant for a new customer makes zero model calls; a person's edits survive
    re-localization after a template block changes.
The fake model tags text so a translated string is visible; markers pass through it like through the real model.
"""
from __future__ import annotations

import copy
import json
import re
from decimal import ROUND_HALF_UP, Decimal

import pytest

from engine import pipeline, proposals
from engine.proposals import ProposalStore
from tests.conftest import FakeBackend

LOCALES = ("en", "ml", "hi")


def tag(text, call):
    return f"T«{text}»"


@pytest.fixture
def store(tmp_path):
    return ProposalStore(root=tmp_path / "proposals")


def q2(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def expected(c: dict) -> dict:
    """The starter kit's rules, written again here on purpose (not calling engine code)."""
    rows = [r for r in c.get("services", []) if c.get("hasBattery") or r["serviceId"] != "battery_inspection"]
    lines = [q2(Decimal(str(r["quantity"])) * Decimal(str(r["unitPrice"]))) for r in rows]
    sub = sum(lines, Decimal("0"))
    disc = q2(sub * Decimal(str(c.get("discountPercent") or 0)) / Decimal(100))
    tax = q2((sub - disc) * Decimal(str(c.get("taxPercent") or 0)) / Decimal(100))
    return {"rows": rows, "lines": lines, "subtotal": q2(sub), "discount": disc, "tax": tax,
            "total": q2(sub - disc + tax)}


def amount(formatted: str) -> Decimal:
    """'₹1,57,394.30' / '$1,234.50' / '-₹5.00' -> Decimal (digits, sign and the decimal point only)."""
    neg = formatted.strip().startswith("-")
    d = Decimal(re.sub(r"[^\d.]", "", formatted))
    return -d if neg else d


def localize_all(store, packs, locales=("ml", "hi")):
    for t in store.templates().values():
        for loc in locales:
            proposals.localize(t, loc, store, backend=FakeBackend(tag), packs=packs)


def render(store, packs, t, c, loc):
    variant = None if loc == "en" else store.variant(t["templateId"], loc, proposals.source_version(t))
    d = {} if loc == "en" else store.dictionary(loc, packs)
    return proposals.render(t, c, loc, variant, d, store.english_labels())


def all_text(out: dict) -> str:
    """Everything a reader sees: title, paragraphs, table heading/columns/cells, totals labels and values."""
    parts = [out["title"]]
    for b in out["blocks"]:
        parts += [b.get("text", ""), b.get("heading", "")] + list(b.get("columns", []))
        parts += [cell for row in b.get("rows", []) for cell in row]
        parts += [x for line in b.get("lines", []) for x in (line["label"], line["value"])]
    return "\n".join(parts)


# ---- (a) the matrix -----------------------------------------------------------------------------------------------
def test_matrix_templates_customers_locales(store, packs, monkeypatch):
    templates, customers = store.templates(), store.customers()
    assert len(templates) == 5 and len(customers) == 10
    localize_all(store, packs)
    monkeypatch.setattr(pipeline, "get_backend", lambda *a, **k: pytest.fail("render must not use the model"))
    n = 0
    for t in templates.values():
        literals = [v["source"] for v in t["variables"].values() if v.get("type") == "literal"]
        for c in customers.values():
            exp = expected(c)
            for loc in LOCALES:
                out = render(store, packs, t, c, loc)
                text = all_text(out)
                assert "{{" not in text and "}}" not in text, (t["templateId"], c["customerId"], loc)
                for name in literals:  # literals and IDs unchanged
                    used = any(f"{{{{{k}}}}}" in s for k, v in t["variables"].items() if v["source"] == name
                               for s in proposals.source_strings(t).values())
                    if used:
                        assert str(c[name]) in text, (name, t["templateId"], c["customerId"], loc)
                # totals: numbers and formatted strings
                assert {k: Decimal(out["totals"][k]) for k in ("subtotal", "discount", "tax", "total")} == \
                    {k: exp[k] for k in ("subtotal", "discount", "tax", "total")}
                tot = next(b for b in out["blocks"] if b["type"] == "totals")
                for line in tot["lines"]:
                    assert amount(line["value"]) == exp[line["key"]], (line, c["customerId"], loc)
                table = next((b for b in out["blocks"] if b["type"] == "table"), None)
                if table:
                    assert len(table["rows"]) == len(exp["rows"])  # battery_inspection out when no battery
                    assert [amount(r[-1]) for r in table["rows"]] == exp["lines"]
                n += 1
    assert n == 5 * 10 * 3


# ---- (b) fuzzing --------------------------------------------------------------------------------------------------
def base(store):
    return copy.deepcopy(store.template("annual_maintenance")), copy.deepcopy(store.customer("DEMO-C-006"))


def mutate_new_block(t, c):
    t["blocks"].insert(3, {"id": "safety", "type": "text", "sourceText": "All work follows the site safety rules."})


def mutate_condition_other_field(t, c):
    t["blocks"].append({"id": "roof", "type": "conditionalText", "sourceText": "Roof access is checked first.",
                        "visibleWhen": {"field": "roofAccess", "equals": True}})


def mutate_unknown_service(t, c):
    c["services"].append({"serviceId": "drone_thermography", "quantity": 1, "unitPrice": 4500})


def mutate_unknown_enum(t, c):
    c["plantCategory"] = "floating_solar"


def mutate_missing_optional(t, c):
    for k in ("batteryCapacityKWh", "discountPercent", "taxPercent", "validUntil", "mountingType"):
        c.pop(k, None)


def mutate_currency(t, c):
    c["currency"] = "USD"


def mutate_large_amount(t, c):
    c["services"] = [{"serviceId": "panel_cleaning", "quantity": 1, "unitPrice": 1234567.89}]
    c["discountPercent"], c["taxPercent"] = 0, 0


def mutate_discount_and_tax(t, c):
    c["discountPercent"], c["taxPercent"] = 12.5, 18


def mutate_zero_quantity(t, c):
    c["services"][0]["quantity"] = 0


def mutate_bad_numbers(t, c):
    c["services"][1]["unitPrice"] = "abc"
    c["services"][2]["quantity"] = -1


FUZZ = {  # name: (mutation, issue types that must be visible)
    "new text block": (mutate_new_block, {"stale_variant", "missing_string"}),
    "conditionalText on another field": (mutate_condition_other_field, {"condition_field_missing"}),
    "service ID not in the dictionary": (mutate_unknown_service, {"missing_label"}),
    "unknown enum value": (mutate_unknown_enum, {"missing_label"}),
    "missing optional fields": (mutate_missing_optional, {"missing_value"}),
    "non-INR currency": (mutate_currency, {"currency_note"}),
    "large amount": (mutate_large_amount, set()),
    "discount and tax together": (mutate_discount_and_tax, set()),
    "zero quantity": (mutate_zero_quantity, {"zero_quantity"}),
    "bad and negative numbers": (mutate_bad_numbers, {"bad_number", "negative_value"}),
}


@pytest.mark.parametrize("name", list(FUZZ))
def test_fuzz_never_crashes_shows_issues_and_is_deterministic(store, packs, name):
    mutate, want = FUZZ[name]
    t0, _ = base(store)
    proposals.localize(t0, "ml", store, backend=FakeBackend(tag), packs=packs)  # the saved variant (old template)
    proposals.localize(t0, "hi", store, backend=FakeBackend(tag), packs=packs)
    t, c = base(store)
    mutate(t, c)
    for loc in LOCALES:
        variant = None if loc == "en" else store.variant(t["templateId"], loc, proposals.source_version(t))
        args = (t, c, loc, variant, {} if loc == "en" else store.dictionary(loc, packs), store.english_labels())
        out1, out2 = proposals.render(*args), proposals.render(*args)
        assert json.dumps(out1, ensure_ascii=False) == json.dumps(out2, ensure_ascii=False)  # deterministic
        assert "{{" not in all_text(out1)
        need = want - {"stale_variant", "missing_string"} if loc == "en" else want  # English is the source
        assert need <= {i["type"] for i in out1["issues"]}, (loc, out1["issues"])
        tot = next(b for b in out1["blocks"] if b["type"] == "totals")
        assert [amount(x["value"]) for x in tot["lines"]] == \
            [Decimal(out1["totals"][x["key"]]) for x in tot["lines"]]


def test_large_amount_uses_indian_grouping_in_every_locale(store, packs):
    t, c = base(store)
    mutate_large_amount(t, c)
    localize_all(store, packs)
    for loc in LOCALES:
        out = render(store, packs, store.template("annual_maintenance"), c, loc)
        tot = {x["key"]: x["value"] for x in next(b for b in out["blocks"] if b["type"] == "totals")["lines"]}
        assert tot["total"] == "₹12,34,567.89", (loc, tot)


def test_discount_and_tax_together(store):
    t, c = base(store)
    mutate_discount_and_tax(t, c)
    # customer_06 lines: 102000 + 20400 + 10000 + 4000 + 1800 + 6000 = 144200; 12.5% = 18025.00;
    # tax 18% of 126175 = 22711.50; total 148886.50 (by hand)
    tt = proposals.totals(c)
    assert (tt["subtotal"], tt["discount"], tt["tax"], tt["total"]) == \
        (Decimal("144200.00"), Decimal("18025.00"), Decimal("22711.50"), Decimal("148886.50"))


def test_non_inr_currency_keeps_its_symbol(store, packs):
    t, c = base(store)
    mutate_currency(t, c)
    localize_all(store, packs)
    for loc in LOCALES:
        out = render(store, packs, store.template("annual_maintenance"), c, loc)
        values = [x["value"] for x in next(b for b in out["blocks"] if b["type"] == "totals")["lines"]]
        assert all("$" in v and "₹" not in v for v in values), (loc, values)


def test_new_ids_get_an_engine_drafted_label(store, packs):
    """An imported customer with a new service ID and a new category: Localize drafts both labels (status draft),
    the next render shows them, with zero model calls."""
    t, c = base(store)
    mutate_unknown_service(t, c)
    mutate_unknown_enum(t, c)
    c["customerId"] = "FUZZ-C-1"
    store.import_json("customers", c)
    fake = FakeBackend(tag)
    r = proposals.localize(t, "ml", store, backend=fake, packs=packs)
    assert {"serviceId.drone_thermography", "plantCategory.floating_solar"} <= set(r["draftedLabels"])
    assert "Drone thermography" in fake.inputs[0] and "Floating solar" in fake.inputs[0]
    d = store.dictionary("ml", packs)
    assert d["status"]["serviceId.drone_thermography"] == "draft"
    out = render(store, packs, t, store.customer("FUZZ-C-1"), "ml")
    assert "missing_label" not in {i["type"] for i in out["issues"]}
    assert "T«Drone thermography»" in all_text(out)


def test_new_text_block_is_translated_alone_and_edits_survive(store, packs):
    t, c = base(store)
    proposals.localize(t, "ml", store, backend=FakeBackend(tag), packs=packs)
    proposals.approve_string(store, t, "ml", "block:schedule", "എഡിറ്റ് ചെയ്തത്: {{frequency}}.")
    mutate_new_block(t, c)
    fake = FakeBackend(tag)
    r = proposals.localize(t, "ml", store, backend=fake, packs=packs)
    assert r["translated"] == ["block:safety"] and fake.calls == 1
    assert r["variant"]["strings"]["block:schedule"]["text"] == "എഡിറ്റ് ചെയ്തത്: {{frequency}}."
    out = render(store, packs, t, c, "ml")
    assert "എഡിറ്റ് ചെയ്തത്" in all_text(out) and not [i for i in out["issues"] if i["type"] == "missing_string"]


# ---- (c) zero model calls and edits that survive ------------------------------------------------------------------
def test_saved_variant_renders_a_new_customer_with_zero_model_calls(store, packs, monkeypatch):
    localize_all(store, packs)
    calls = []
    monkeypatch.setattr(pipeline, "get_backend", lambda *a, **k: calls.append(1))
    t, c = base(store)
    c.update(customerId="NEW-C-77", customerName="Nila Farms", siteId="NEW-PV-7777", proposalId="NEW-P-77")
    for loc in ("ml", "hi"):
        out = render(store, packs, t, c, loc)
        assert "Nila Farms" in all_text(out) and "NEW-PV-7777" in all_text(out)
    assert calls == []


def test_edits_survive_relocalize_after_a_template_block_changes(store, packs):
    t, _ = base(store)
    proposals.localize(t, "hi", store, backend=FakeBackend(tag), packs=packs)
    proposals.approve_string(store, t, "hi", "block:validity", "यह प्रस्ताव {{validUntil}} तक मान्य है।")
    proposals.approve_string(store, t, "hi", "totals:total", "कुल प्रस्ताव राशि")
    t2 = copy.deepcopy(t)
    t2["blocks"][1]["sourceText"] = "We propose regular maintenance for the {{capacity}} kWp {{category}} plant."
    fake = FakeBackend(tag)
    r = proposals.localize(t2, "hi", store, backend=fake, packs=packs)
    assert r["translated"] == ["block:intro"]
    s = r["variant"]["strings"]
    assert s["block:validity"]["status"] == "approved" and s["totals:total"]["text"] == "कुल प्रस्ताव राशि"
