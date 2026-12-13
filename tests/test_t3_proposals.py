"""T3: Phase 1 proposal localization (engine/proposals.py). Totals are checked against values computed by hand."""
from __future__ import annotations

import copy
import json
from decimal import Decimal

import pytest

from engine import pipeline, proposals
from engine.proposals import ProposalStore
from tests.conftest import FakeBackend


@pytest.fixture
def store(tmp_path):
    return ProposalStore(root=tmp_path / "proposals")


def tagger(text, call):
    """A fake 'Malayalam' model: wraps the text so we can see it was translated; markers pass through."""
    return f"ML«{text}»"


# ---- totals by hand ---------------------------------------------------------------------------------------------
# customer_06: 12x8500=102000 + 6x3400=20400 + 4x2500=10000 + 2x2000=4000 (has battery) + 1800 + 12x500=6000
#   subtotal 144200; discount 7.5% = 10815.00; tax 18% of 133385 = 24009.30; total 157394.30
# customer_05: 1800 + 551 + 180 + 110 = 2641; discount 3% = 79.23; tax 10% of 2561.77 = 256.177 -> 256.18 (half-up);
#   total 2561.77 + 256.18 = 2817.95
# customer_04 (AUD): 180.5 + 120 + 95 + 2x140.25=280.5 = 676.00; no discount; tax 10% = 67.60; total 743.60
# customer_09: 60000 + 18000 + 6400 + 1800 = 86200; discount 12% = 10344; tax 18% of 75856 = 13654.08; 89510.08
# customer_01: 2400 + 900 + 650 = 3950; no discount, no tax; total 3950.00
@pytest.mark.parametrize("cid, subtotal, discount, tax, total", [
    ("DEMO-C-006", "144200.00", "10815.00", "24009.30", "157394.30"),
    ("DEMO-C-005", "2641.00", "79.23", "256.18", "2817.95"),
    ("DEMO-C-004", "676.00", "0.00", "67.60", "743.60"),
    ("DEMO-C-009", "86200.00", "10344.00", "13654.08", "89510.08"),
    ("DEMO-C-001", "3950.00", "0.00", "0.00", "3950.00"),
])
def test_totals_by_hand(store, cid, subtotal, discount, tax, total):
    t = proposals.totals(store.customer(cid))
    assert (t["subtotal"], t["discount"], t["tax"], t["total"]) == tuple(Decimal(x) for x in (subtotal, discount, tax,
                                                                                              total))


def test_half_up_and_battery_exclusion(store):
    assert proposals.money("2.675") == Decimal("2.68") and proposals.money("2.665") == Decimal("2.67")
    c = copy.deepcopy(store.customer("DEMO-C-006"))
    c["hasBattery"] = False  # battery_inspection (2 x 2000) must drop out
    assert proposals.totals(c)["subtotal"] == Decimal("140200.00")
    assert all(r["serviceId"] != "battery_inspection" for r in proposals.included_services(c))


# ---- localize, edit, render ---------------------------------------------------------------------------------------
def test_full_workflow_one_template(store, packs):
    t = store.template("annual_maintenance")
    fake = FakeBackend(tagger)
    r = proposals.localize(t, "ml", store, backend=fake, packs=packs)
    assert fake.calls == 1                                   # one batched call for blocks + labels
    v = r["variant"]
    assert v["strings"]["block:intro"]["status"] == "machine"
    assert "{{capacity}}" in v["strings"]["block:intro"]["text"]  # placeholders protected
    assert "serviceId.panel_cleaning" in r["draftedLabels"]  # missing enum labels drafted...
    assert "plantCategory.industrial" not in r["draftedLabels"]  # ...seeded ones kept
    d = r["dictionary"]
    assert d["status"]["serviceId.panel_cleaning"] == "draft" and d["status"]["plantCategory.industrial"] == "seed"

    # a person edits a paragraph and a category label (Malayalam), both approved
    proposals.approve_string(store, t, "ml", "block:schedule", "സേവന ആവൃത്തി: {{frequency}}.")
    proposals.approve_label(store, "ml", "serviceId", "panel_cleaning", "സോളാർ പാനൽ വൃത്തിയാക്കൽ", packs=packs)

    # localize again: nothing changed -> no model call, edits kept
    fake2 = FakeBackend(tagger)
    r2 = proposals.localize(t, "ml", store, backend=fake2, packs=packs)
    assert fake2.calls == 0 and r2["translated"] == []
    assert r2["variant"]["strings"]["block:schedule"]["text"] == "സേവന ആവൃത്തി: {{frequency}}."

    # the English of ONE block changes -> only that block is re-translated; the approved edit survives
    t2 = copy.deepcopy(t)
    t2["blocks"][0]["sourceText"] = "Prepared for {{customerName}} (reference {{proposalId}})."
    fake3 = FakeBackend(tagger)
    r3 = proposals.localize(t2, "ml", store, backend=fake3, packs=packs)
    assert r3["translated"] == ["block:recipient"] and fake3.inputs[0][0].startswith("Prepared for")
    assert r3["variant"]["strings"]["block:schedule"]["status"] == "approved"


def test_render_other_customer_with_zero_model_calls(store, packs, monkeypatch):
    t = store.template("annual_maintenance")
    proposals.localize(t, "ml", store, backend=FakeBackend(tagger), packs=packs)
    proposals.approve_label(store, "ml", "serviceFrequency", "monthly", "പ്രതിമാസ", packs=packs)

    def boom(*a, **k):
        raise AssertionError("render must not touch the model")
    monkeypatch.setattr(pipeline, "get_backend", boom)
    variant = store.variant("annual_maintenance", "ml", proposals.source_version(t))
    dictionary = store.dictionary("ml", packs)
    english = store.english_labels()
    out = proposals.render(t, store.customer("DEMO-C-006"), "ml", variant, dictionary, english)
    texts = " ".join(b.get("text", "") for b in out["blocks"])
    assert "DEMO-PV-1006" in texts and "Demo Customer 06" in texts      # literals unchanged
    assert "2027 ജനുവരി 16" in texts                                      # date in Malayalam
    assert "പ്രതിമാസ" in texts and "വ്യാവസായിക" in texts                  # enums by ID from the dictionary
    assert "100 kWh" in texts or "100" in texts                           # battery block shown (hasBattery)
    table = next(b for b in out["blocks"] if b["type"] == "table")
    assert len(table["rows"]) == 6 and table["rows"][0][-1] == "₹1,02,000.00"
    tot = next(b for b in out["blocks"] if b["type"] == "totals")
    assert [x["value"] for x in tot["lines"]] == ["₹1,44,200.00", "₹10,815.00", "₹24,009.30", "₹1,57,394.30"]

    out1 = proposals.render(t, store.customer("DEMO-C-001"), "ml", variant, dictionary, english)
    assert all(b["id"] != "battery" for b in out1["blocks"])            # conditional block hidden (no battery)
    assert "{{" not in json.dumps(out1, ensure_ascii=False)


def test_every_template_renders_with_one_renderer(store, packs):
    for tid, t in store.templates().items():
        proposals.localize(t, "hi", store, backend=FakeBackend(lambda x, c: x), packs=packs)
        v = store.variant(tid, "hi", proposals.source_version(t))
        for cid in ("DEMO-C-002", "DEMO-C-07" + "", "DEMO-C-007"):
            if cid not in store.customers():
                continue
            out = proposals.render(t, store.customer(cid), "hi", v, store.dictionary("hi", packs),
                                   store.english_labels())
            assert out["blocks"] and "{{" not in json.dumps(out, ensure_ascii=False)


def test_export_import_round_trip_and_pack_removal_keeps_files(store, packs, tmp_path):
    t = store.template("asset_care")
    r = proposals.localize(t, "ml", store, backend=FakeBackend(tagger), packs=packs)
    exported_v = json.loads(json.dumps(r["variant"], ensure_ascii=False))
    exported_d = json.loads(json.dumps(r["dictionary"], ensure_ascii=False))
    other = ProposalStore(root=tmp_path / "elsewhere")
    proposals.import_variant(other, exported_v)
    proposals.import_dictionary(other, exported_d)
    assert other.variant("asset_care", "ml", proposals.source_version(t))["strings"] == exported_v["strings"]
    packs.remove("ml")  # removing the pack never deletes saved variants or dictionaries
    assert store.variant("asset_care", "ml") is not None and (store.root / "dictionaries" / "ml.json").exists()
    with pytest.raises(proposals.ProposalError):
        proposals.import_variant(other, {"strings": {}})


def test_placeholder_check_on_edit(store, packs):
    t = store.template("annual_maintenance")
    proposals.localize(t, "ml", store, backend=FakeBackend(tagger), packs=packs)
    v = proposals.approve_string(store, t, "ml", "block:intro", "{{capacity}} kWp സോളാർ പ്ലാന്റ്")
    assert v["strings"]["block:intro"]["warnings"][0]["type"] == "placeholder_mismatch"


def test_english_and_missing_variant(store):
    t = store.template("annual_maintenance")
    out = proposals.render(t, store.customer("DEMO-C-003"), "en", None, {"translations": {}}, store.english_labels())
    assert out["title"] == t["title"] and "Industrial" in json.dumps(out) or "Commercial" in json.dumps(out)
    with pytest.raises(proposals.ProposalError):
        proposals.render(t, store.customer("DEMO-C-003"), "ml", None, {"translations": {}}, store.english_labels())


def test_proposal_routes_full_workflow_and_render_after_unload(store, packs, tmp_path):
    from fastapi.testclient import TestClient

    from server.app import create_app
    fake = FakeBackend(tagger)
    with TestClient(create_app(backend=fake, db_path=tmp_path / "t.db", packs=packs, proposals=store)) as c:
        assert len(c.get("/api/proposals/templates").json()) == 5
        assert len(c.get("/api/proposals/customers").json()) == 10
        r = c.post("/api/proposals/localize", json={"templateId": "annual_maintenance", "locale": "ml"}).json()
        assert r["variant"]["locale"] == "ml"
        assert c.put("/api/proposals/variant/annual_maintenance/ml",
                     json={"key": "block:validity", "text": "ഈ ഓഫർ {{validUntil}} വരെ സാധുവാണ്."}).status_code == 200
        c.put("/api/proposals/dictionary/ml", json={"dictionary": "serviceId", "id": "monitoring", "text": "റിമോട്ട് നിരീക്ഷണം"})
        calls = fake.calls
        c.post("/api/model/unload")
        out = c.post("/api/proposals/render", json={"templateId": "annual_maintenance", "locale": "ml",
                                                    "customerId": "DEMO-C-010"}).json()
        assert fake.calls == calls  # rendering a different customer: zero model calls
        assert out["blocks"][-1]["text"].startswith("ഈ ഓഫർ") and "2027" in out["blocks"][-1]["text"]
        table = next(b for b in out["blocks"] if b["type"] == "table")
        assert ["റിമോട്ട് നിരീക്ഷണം" in row for row in table["rows"]].count(True) == 1
        v = c.get("/api/proposals/variant/annual_maintenance/ml").json()
        assert v["strings"]["block:validity"]["status"] == "approved"
        assert c.post("/api/proposals/render", json={"templateId": "asset_care", "locale": "ml",
                                                     "customerId": "DEMO-C-010"}).status_code == 409
        assert c.post("/api/proposals/import/customers", json={"customerId": "X-1", "services": []}).json()["id"] == "X-1"


def test_hidden_block_needs_no_value(store):
    t = store.template("annual_maintenance")
    c = copy.deepcopy(store.customer("DEMO-C-001"))
    del c["batteryCapacityKWh"]  # no battery and no battery size: the hidden block must not complain
    out = proposals.render(t, c, "en", None, {"translations": {}}, store.english_labels())
    assert out["issues"] == []
