"""Shared test helpers: a scriptable fake backend (no model) and the real IndicTrans2 backend (slow tests only)."""
from __future__ import annotations

import sys
from typing import Callable

import pytest

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252


class FakeBackend:
    """Translates with a Python function so tests can script exactly how the 'model' misbehaves.

    rule(text, call_number) -> output. call_number starts at 1 and counts translate_batch calls.
    """

    name = "fake"

    def __init__(self, rule: Callable[[str, int], str] | None = None) -> None:
        self.rule = rule or (lambda text, call: f"T({text})")
        self.calls = 0
        self.inputs: list[list[str]] = []

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        self.calls += 1
        self.inputs.append(list(texts))
        return [self.rule(t, self.calls) for t in texts]


class CountingBackend:
    """Wraps a real backend; counts how many sentences reach the model and remembers what it was given."""

    def __init__(self, inner) -> None:
        self.inner, self.name, self.calls, self.sentences = inner, inner.name, 0, 0
        self.cache_id = getattr(inner, "cache_id", None)
        self.marker_styles = getattr(inner, "marker_styles", ("bracket", "zz"))
        self.inputs: list[list[str]] = []

    def translate_batch(self, texts, src, tgt):
        self.calls += 1
        self.sentences += len(texts)
        self.inputs.append(list(texts))
        return self.inner.translate_batch(texts, src, tgt)


@pytest.fixture
def tm(tmp_path):
    from engine.tm import TranslationMemory
    return TranslationMemory(tmp_path / "tm.db")  # never the real data/linguagrid.db


@pytest.fixture(scope="session")
def model():
    """The real shipped models (IndicTrans2 200M, both directions), loaded once per test session. Slow tests only."""
    from engine.backends.indictrans2_ct2 import IndicTrans2Backend
    b = IndicTrans2Backend()
    if not (b.is_installed("en-indic") and b.is_installed("indic-en")):
        pytest.skip("IndicTrans2 models not downloaded (run scripts/setup_models.py)")
    return b


@pytest.fixture
def packs(tmp_path):
    """A PackManager on temporary folders: the repo's packs/ as the source, fake model files for both assets."""
    import json
    import shutil
    from pathlib import Path

    from engine.packs import PackManager
    root = Path(__file__).resolve().parent.parent
    src = tmp_path / "packs"
    shutil.copytree(root / "packs", src)
    models = tmp_path / "models"
    for asset in json.loads((src / "assets.json").read_text(encoding="utf-8"))["assets"]:
        for f in asset["files"]:
            p = models / f["path"]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x")
    pm = PackManager(source_dir=src, install_dir=tmp_path / "installed", models_dir=models)
    pm.ensure_defaults()
    return pm


# Legacy features (overnight build: app strings, chat, DOCX/HTML documents, weekly-report templates, Arabic, Swahili,
# MADLAD-specific raw outputs) are outside Challenge 1's scope (user decision, 13 Dec). Their real-model tests are
# skipped after the switch to IndicTrans2, not fixed.
LEGACY_SLOW = {
    "test_formats.py::test_real_field_app_in_all_five_languages", "test_formats.py::test_real_chat_replay",
    "test_formats.py::test_real_html_and_markdown[ar]", "test_formats.py::test_real_docx[ar]",
    "test_pipeline.py::test_raw_model_translates_placeholder_names", "test_pipeline.py::test_full_keeps_every_token[ar]",
    "test_pipeline.py::test_full_keeps_every_token[sw]", "test_pipeline.py::test_site_name_and_kwh_survive_in_full_mode",
    "test_pipeline.py::test_tags_kept_and_colon_not_turned_into_visarga[ar]",
    "test_pipeline.py::test_tags_kept_and_colon_not_turned_into_visarga[sw]",
    "test_pipeline.py::test_raw_model_gets_solar_jargon_wrong", "test_pipeline.py::test_full_fixes_solar_jargon",
    "test_pipeline.py::test_full_mode_has_no_crop_or_botanical_words[ar]",
    "test_pipeline.py::test_full_mode_has_no_crop_or_botanical_words[sw]",
    "test_pipeline.py::test_reverse_direction_on_chat_sample", "test_server.py::test_real_raw_vs_full_on_the_customer_sentence",
    "test_templates.py::test_weekly_report_real_model_all_languages",
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.nodeid.split("/")[-1] in LEGACY_SLOW:
            item.add_marker(pytest.mark.skip(reason="legacy, not in Challenge 1 scope"))
