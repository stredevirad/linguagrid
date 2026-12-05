"""The one thing a translation model must offer LinguaGrid.

Everything else in the engine (masking, glossary, memory, retry ladder) is model-independent, so a different model
(for example a commercially licensed one) can be swapped in by writing one class with this method.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class TranslationBackend(Protocol):
    name: str  # shown in the UI header, e.g. "NLLB-200 distilled 600M (int8, CTranslate2)"

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        """Translate each text from language `src` to `tgt` (short codes like 'en', 'ml').

        Returns one output per input, in the same order. Must not call the internet.
        """
        ...
