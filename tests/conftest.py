"""Shared test helpers: a scriptable fake backend (no model) and the real MADLAD backend (slow tests only)."""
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
    """The real shipped model (MADLAD-400 3B), loaded once per test session. Slow tests only."""
    from engine.backends.madlad_ct2 import DEFAULT_MODEL_DIR, MadladCt2Backend
    if not (DEFAULT_MODEL_DIR / "model.bin").exists():
        pytest.skip("MADLAD model not downloaded (run scripts/setup_models.py)")
    return MadladCt2Backend()
