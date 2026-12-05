"""The LinguaGrid pipeline: turn a batch of sentences into safe, checked translations.

localize_batch(texts, src, tgt, mode) runs these steps (see the table in CLAUDE.md "Pipeline"):

  step                                              full   no_glossary   raw
  1  exact TM lookup (human entries win)            yes    -             -
  2  glossary rewrite (English pre-edit)            yes    -             -      <- arrives in P2
  3  protect: placeholders, tags, numbers, ...      yes    yes (no DNT)  -
  3b pattern TM lookup on the masked text           yes    -             -
  4  translate (one batched model call)             yes    yes           yes
  5  restore tokens, fix model quirks               yes    yes           -
  6  validate + retry ladder                        yes    yes           -
  7  store clean results in the TM                  yes    -             -

Retry ladder (step 6), in this order, for segments that fail validation:
  1. primary attempt with [N] markers
  2. re-translate once with ZZNZZ markers
  3. last resort: split the sentence around the markers and translate the pieces (flag fallback_split, amber in
     the UI - word order may suffer in verb-final languages and Arabic)
  4. keep the best attempt, add any missing token at the end, flag needs_review (red). A token is never dropped.

Each input text is treated as ONE segment (split paragraphs into sentences first with engine/segment.py).
"""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field

from engine import langs, postfix, protect, validate
from engine.backends.base import TranslationBackend
from engine.tm import TranslationMemory

MODES = ("full", "no_glossary", "raw")
GLOSSARY_VERSION = "none"  # P2 replaces this with a hash of data/glossary.csv

_default_backend: TranslationBackend | None = None
_default_tm: TranslationMemory | None = None
_defaults_lock = threading.Lock()


def get_backend() -> TranslationBackend:
    """The shared NLLB backend, loaded (and warmed up) on first use."""
    global _default_backend
    with _defaults_lock:
        if _default_backend is None:
            from engine.backends.nllb_ct2 import NllbCt2Backend
            _default_backend = NllbCt2Backend()
        return _default_backend


def get_tm() -> TranslationMemory:
    """The shared translation memory in data/linguagrid.db."""
    global _default_tm
    with _defaults_lock:
        if _default_tm is None:
            _default_tm = TranslationMemory()
        return _default_tm


# ---- glossary hooks (P2 fills these in from engine/glossary.py) -----------------------------------------------
def glossary_rewrite(text: str, src: str, tgt: str) -> str:
    """Step 2: English pre-edit of ambiguous solar jargon. P1: no rules yet."""
    return text


def glossary_dnt_patterns(mode: str) -> tuple[re.Pattern, ...]:
    """Step 3: do-not-translate terms (brand names, IDs). P1: none yet; never used in no_glossary mode."""
    return ()


def glossary_replace(text: str, source: str, src: str, tgt: str) -> str:
    """Step 5: target-language post-edit rules. P1: no rules yet."""
    return text


# ---- one attempt ---------------------------------------------------------------------------------------------
@dataclass
class Attempt:
    rung: str            # primary | zz_retry | split | memory_pattern
    canonical: str       # model output with markers rewritten as [N], quirks fixed
    text: str            # final text with tokens restored
    issues: list[dict] = field(default_factory=list)


def finish(source: str, masked: protect.Masked, output: str, style: str, rung: str, src: str, tgt: str,
           mode: str) -> Attempt:
    """Step 5 + 6 for one model output: read markers back, fix quirks, restore tokens, validate."""
    canonical, counts = protect.canonicalize(output, style)
    canonical = postfix.fix_tag_spacing(masked.text, canonical, masked.tokens)
    canonical = postfix.fix_colons(masked.text, canonical)
    text = protect.restore(canonical, masked.tokens)
    if mode == "full":
        text = glossary_replace(text, source, src, tgt)
    return Attempt(rung, canonical, text, validate.validate(source, text, counts, masked.tokens))


def _missing_tokens(attempt: Attempt) -> int:
    return sum(i["type"] == "missing_token" for i in attempt.issues)


def _split_pieces(masked_text: str) -> list[tuple[str, str, str, bool]]:
    """Split around markers into (leading space, core, trailing space, translate?) pieces."""
    pieces = []
    for i, part in enumerate(protect.split_around_markers(masked_text)):
        if not part:
            continue
        core = part.strip()
        lead, trail = part[: len(part) - len(part.lstrip())], part[len(part.rstrip()):]
        pieces.append((lead, core, trail, i % 2 == 0 and any(ch.isalpha() for ch in core)))
    return pieces


_END_PUNCT = ".!?।؟。"


def _translate_split(maskeds: list[protect.Masked], backend: TranslationBackend, src: str, tgt: str) -> list[str]:
    """Rung 3: translate only the text between markers, keep markers where they were, re-join."""
    all_pieces = [_split_pieces(m.text) for m in maskeds]
    to_translate = [core for pieces in all_pieces for (_, core, _, tr) in pieces if tr]
    translated = iter(backend.translate_batch(to_translate, src, tgt) if to_translate else [])
    outputs = []
    for pieces in all_pieces:
        parts = []
        for lead, core, trail, tr in pieces:
            if tr:
                out = next(translated).strip()
                if core[-1:] not in _END_PUNCT:  # the model adds a full stop to fragments; remove it
                    out = out.rstrip(_END_PUNCT).rstrip()
                core = out
            parts.append(lead + core + trail)
        outputs.append(postfix.tidy_spaces("".join(parts)))
    return outputs


def translate_with_ladder(sources: list[str], maskeds: list[protect.Masked], backend: TranslationBackend,
                          src: str, tgt: str, mode: str) -> list[Attempt]:
    """Steps 4-6 for many segments: one batched model call per rung, only failing segments go to the next rung."""
    attempts: list[list[Attempt]] = [[] for _ in sources]
    primary = backend.translate_batch([m.text for m in maskeds], src, tgt)
    for i, out in enumerate(primary):
        attempts[i].append(finish(sources[i], maskeds[i], out, "bracket", "primary", src, tgt, mode))

    failing = [i for i, a in enumerate(attempts) if a[-1].issues]
    if failing:  # rung 2: ZZNZZ markers
        outs = backend.translate_batch([protect.with_style(maskeds[i].text, "zz") for i in failing], src, tgt)
        for i, out in zip(failing, outs):
            attempts[i].append(finish(sources[i], maskeds[i], out, "zz", "zz_retry", src, tgt, mode))

    failing = [i for i, a in enumerate(attempts) if a[-1].issues]
    if failing:  # rung 3: split around the markers
        outs = _translate_split([maskeds[i] for i in failing], backend, src, tgt)
        for i, out in zip(failing, outs):
            attempts[i].append(finish(sources[i], maskeds[i], out, "bracket", "split", src, tgt, mode))

    results = []
    for i, tries in enumerate(attempts):
        if not tries[-1].issues:
            results.append(tries[-1])
            continue
        # rung 4: keep the attempt that lost the fewest tokens (earlier rung wins a tie: better word order)
        best = min(tries, key=lambda a: (_missing_tokens(a), len(a.issues)))
        text = best.text
        for issue in best.issues:
            if issue["type"] == "missing_token":  # never silently drop a token: put it back at the end
                text = f"{text} {issue['token']}".strip()
                issue["message"] += " - added back at the end"
        results.append(Attempt("needs_review", best.canonical, text, best.issues))
    return results


# ---- the public entry point ----------------------------------------------------------------------------------
def _segment_result(source: str, text: str, *, issues=None, from_memory=False, fallback_split=False,
                    needs_review=False, tokens=None, rung: str) -> dict:
    return {"source": source, "text": text, "issues": issues or [], "from_memory": from_memory,
            "fallback_split": fallback_split, "needs_review": needs_review,
            "protected_tokens": list(tokens or []), "rung": rung}


def localize_batch(texts: list[str], src: str, tgt: str, mode: str = "full", *,
                   backend: TranslationBackend | None = None, tm: TranslationMemory | None = None) -> list[dict]:
    """Translate each text (one segment each) from src to tgt.

    Returns, per input, {source, text, issues, from_memory, fallback_split, needs_review, protected_tokens, rung}.
    rung says where the answer came from: memory_exact, memory_pattern, primary, zz_retry, split, needs_review,
    unchanged (nothing to translate) or raw.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    langs.get(src)  # raises a clear error for an unsupported language code
    langs.get(tgt)
    backend = backend or get_backend()

    if mode == "raw":  # what the bare model does - untouched
        outs = backend.translate_batch(list(texts), src, tgt)
        return [_segment_result(t, o, rung="raw") for t, o in zip(texts, outs)]

    use_tm = mode == "full"
    if use_tm:
        tm = tm or get_tm()

    done: dict[str, dict] = {}
    unique = list(dict.fromkeys(texts))  # identical segments are translated once
    for text in unique:
        if src == tgt or not any(ch.isalpha() for ch in text):
            done[text] = _segment_result(text, text, rung="unchanged")
            continue
        if use_tm and (hit := tm.lookup_exact(text, src, tgt, GLOSSARY_VERSION)):  # step 1
            tokens = protect.mask(glossary_rewrite(text, src, tgt), glossary_dnt_patterns(mode)).tokens  # for the UI
            done[text] = _segment_result(text, hit.target_text, from_memory=True, tokens=tokens,
                                         rung="memory_exact")

    todo = [t for t in unique if t not in done]
    maskeds = {}
    for text in todo:
        pre = glossary_rewrite(text, src, tgt) if use_tm else text           # step 2
        maskeds[text] = protect.mask(pre, glossary_dnt_patterns(mode) if use_tm else ())  # step 3
        if not any(ch.isalpha() for ch in maskeds[text].text):  # only protected tokens, e.g. "412.5 kWh"
            done[text] = _segment_result(text, text, tokens=maskeds[text].tokens, rung="unchanged")
    todo = [t for t in todo if t not in done]

    if use_tm:  # step 3b: pattern TM (only meaningful when something was masked)
        for text in todo:
            m = maskeds[text]
            if m.tokens and (hit := tm.lookup_pattern(m.text, src, tgt, GLOSSARY_VERSION)):
                a = finish(text, m, hit.target_text, "bracket", "memory_pattern", src, tgt, mode)
                if not a.issues:
                    done[text] = _segment_result(text, a.text, from_memory=True, tokens=m.tokens,
                                                 rung="memory_pattern")
        todo = [t for t in todo if t not in done]

    if todo:  # steps 4-6
        attempts = translate_with_ladder(todo, [maskeds[t] for t in todo], backend, src, tgt, mode)
        for text, a in zip(todo, attempts):
            m = maskeds[text]
            issues = list(a.issues)
            if a.rung == "split":
                issues.append(validate.issue("fallback_split", "Translated in pieces around protected text; "
                                                               "word order may need a check"))
            done[text] = _segment_result(text, a.text, issues=issues, fallback_split=a.rung == "split",
                                         needs_review=a.rung == "needs_review", tokens=m.tokens, rung=a.rung)
            if use_tm and a.rung in ("primary", "zz_retry"):  # step 7: only clean results are remembered
                tm.store("exact", text, a.text, src, tgt, glossary_version=GLOSSARY_VERSION)
                if m.tokens:
                    tm.store("pattern", m.text, a.canonical, src, tgt, glossary_version=GLOSSARY_VERSION)

    return [dict(done[t]) for t in texts]
