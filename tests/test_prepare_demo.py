"""scripts/prepare_demo.py: one command makes a fresh database demo-ready, and running it again changes nothing a
person edited and makes no model call. Fake model, temporary database (never data/linguagrid.db)."""
from __future__ import annotations

import csv
import json

from engine.bundles import BundleStore, flatten_strings, key_of
from engine.formats import i18n_json
from engine.paths import data_file
from engine.templates import TemplateStore
from engine.tm import TranslationMemory
from scripts.prepare_demo import BUNDLE, SAMPLE_BUNDLE, TARGETS, prepare
from tests.conftest import FakeBackend


def _strings(data: dict) -> dict[str, str]:
    return {key_of(path): text for path, text in flatten_strings(data)}


def _quiet(*_a, **_k) -> None:
    pass


def _seed_rows() -> list[dict]:
    with data_file("seed_tm.csv").open(encoding="utf-8", newline="") as f:
        return [row for row in csv.DictReader(f) if row["source_text"] and row["target_text"]]


def test_fresh_database_becomes_demo_ready(tmp_path):
    db = tmp_path / "demo.db"
    fake = FakeBackend()
    summary = prepare(db, fake, log=_quiet)

    assert 0 < summary["seeds_added"] <= len(_seed_rows())
    assert fake.calls > 0 and summary["model_calls"] == fake.calls

    sample_keys = set(_strings(json.loads(SAMPLE_BUNDLE.read_text(encoding="utf-8"))))
    bundles = BundleStore(db)
    for lang in TARGETS:
        saved = bundles.get(BUNDLE, lang)
        assert saved is not None, lang
        assert set(_strings(saved.data)) == sample_keys
        assert summary["bundle"][lang]["issues"] == 0

    store = TemplateStore(db)
    templates = store.list()
    assert len(templates) == 3
    for t in templates:
        assert sorted(t.localized) == sorted(TARGETS), t.name
        assert store.render(t.id, "ml")["missing"] == []  # renders with no model call


def test_second_run_keeps_human_edits_and_makes_no_model_call(tmp_path):
    db = tmp_path / "demo.db"
    prepare(db, FakeBackend(), log=_quiet)

    # a person corrects one app string and one seeded sentence, and adds a key in the UI
    tm = TranslationMemory(db)
    bundles = BundleStore(db)
    key = sorted(_strings(bundles.get(BUNDLE, "ml").data))[0]
    bundles.edit_key(BUNDLE, "ml", key, "HUMAN EDIT", tm=tm)
    seed = next(r for r in _seed_rows() if r["tgt"] == "ml")
    tm.put_human("en", "ml", seed["source_text"], "CORRECTED IN THE UI")
    english = bundles.get(BUNDLE, "en").data
    english["added_in_ui"] = "Panels cleaned."
    i18n_json.localize_json(english, "en", TARGETS, bundle_name=BUNDLE, store=bundles, backend=FakeBackend(), tm=tm)
    store = TemplateStore(db)
    bodies = {t.id: store.version(t.id, "ml")["body"] for t in store.list()}

    fake = FakeBackend()
    summary = prepare(db, fake, log=_quiet)

    assert fake.calls == 0 and summary["model_calls"] == 0
    assert summary["seeds_added"] == 0
    assert all(r["translated"] == 0 for r in summary["bundle"].values())
    assert all(r["localized"] == [] for r in summary["templates"].values())
    ml = _strings(bundles.get(BUNDLE, "ml").data)
    assert ml[key] == "HUMAN EDIT"
    assert "added_in_ui" in ml  # the saved English bundle is the source, so keys added in the UI survive
    assert tm.lookup_human(seed["source_text"], "en", "ml").target_text == "CORRECTED IN THE UI"
    assert {t.id: store.version(t.id, "ml")["body"] for t in store.list()} == bodies


def test_from_sample_resyncs_to_the_sample_file(tmp_path):
    db = tmp_path / "demo.db"
    prepare(db, FakeBackend(), log=_quiet)
    bundles = BundleStore(db)
    english = bundles.get(BUNDLE, "en").data
    english["extra_key"] = "Only in the UI."
    i18n_json.localize_json(english, "en", TARGETS, bundle_name=BUNDLE, store=bundles, backend=FakeBackend(),
                            tm=TranslationMemory(db))

    prepare(db, FakeBackend(), from_sample=True, log=_quiet)
    assert "extra_key" not in _strings(bundles.get(BUNDLE, "sw").data)


def test_relocalize_after_a_model_change_retranslates_but_keeps_human_text(tmp_path):
    """--relocalize (used after the MADLAD swap): every string goes back through the pipeline, machine memory from
    the old model is not reused, and a human translation still wins."""
    db = tmp_path / "demo.db"
    old = FakeBackend(lambda t, c: f"OLD({t})")
    old.cache_id = "old-model@1"
    prepare(db, old, log=_quiet)
    tm = TranslationMemory(db)
    first_key, first_text = next(iter(_strings(json.loads(SAMPLE_BUNDLE.read_text(encoding="utf-8"))).items()))
    tm.put_human("en", "ml", first_text, "HUMAN-ML")

    new = FakeBackend(lambda t, c: f"NEW({t})")
    new.cache_id = "new-model@1"
    summary = prepare(db, new, relocalize=True, log=_quiet)
    assert new.calls > 0 and summary["model_calls"] == new.calls
    ml = _strings(BundleStore(db).get(BUNDLE, "ml").data)
    assert ml[first_key] == "HUMAN-ML"
    assert not any(v.startswith("OLD(") for v in ml.values())
    store = TemplateStore(db)
    for t in store.list():
        assert sorted(t.localized) == sorted(TARGETS), t.name
