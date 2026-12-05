"""Optional confidence score (0-100) for each translated segment, made without any reference translation.

How: translate the output BACK into the source language with the same model, then measure how close the
back-translation is to the English the model was given (chrF, a character n-gram F-score from sacrebleu: 100 =
identical, 0 = nothing in common). If meaning was lost on the way, the back-translation drifts and the score drops.

- We compare with the glossary-REWRITTEN English ("annual maintenance contract", not "AMC"), because that is what
  the model translated; otherwise a correct translation of the rewrite would be punished.
- Protected tokens ({{customer}}, 412.5 kWh, SolYield) are masked on both sides and left out of the score: they
  are copied, not translated, so they would only inflate it.
- needs_review segments get 0. Human-approved memory entries and segments with nothing to translate get 100.
- It is a rough signal, not a grade: back-translation also paraphrases good translations, so a clean, correct
  sentence typically scores 50-80. It costs a second model call per segment, which is why it is optional.
"""
from __future__ import annotations

import re

from sacrebleu.metrics import CHRF

from engine import protect
from engine.backends.base import TranslationBackend

_chrf = CHRF()
_MARKERS = re.compile(r"\[\s*\d+\s*\]|[Zz]{2}\s*\d+\s*[Zz]{2}")


def chrf(hypothesis: str, reference: str) -> float:
    """chrF score of one sentence, 0-100."""
    return _chrf.sentence_score(hypothesis, [reference]).score


def _words_only(text: str, dnt_patterns: tuple[re.Pattern, ...]) -> str:
    """Mask protected tokens, then drop the markers: what is left is what the model really translated."""
    masked = protect.mask(text, dnt_patterns).text
    return re.sub(r"\s+", " ", _MARKERS.sub(" ", masked)).strip()


def add_confidence(segments: list[dict], references: list[str], src: str, tgt: str, backend: TranslationBackend,
                   dnt_patterns: tuple[re.Pattern, ...] = ()) -> None:
    """Set segment["confidence"] (int 0-100) on each segment, with ONE batched back-translation call.

    references[i] is the source-language text the model was given for segments[i] (after glossary rewrites).
    """
    todo = []
    for i, seg in enumerate(segments):
        if seg.get("needs_review"):
            seg["confidence"] = 0
        elif seg.get("memory_origin") == "human" or seg.get("rung") == "unchanged":
            seg["confidence"] = 100
        else:
            todo.append(i)
    if not todo:
        return
    forward = [protect.mask(segments[i]["text"], dnt_patterns).text for i in todo]
    back = backend.translate_batch(forward, tgt, src)
    for i, bt in zip(todo, back):
        hypothesis = re.sub(r"\s+", " ", _MARKERS.sub(" ", bt)).strip()
        reference = _words_only(references[i], dnt_patterns)
        segments[i]["confidence"] = round(chrf(hypothesis, reference)) if reference else 100
