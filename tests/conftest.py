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
