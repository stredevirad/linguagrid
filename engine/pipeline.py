"""The LinguaGrid pipeline: turn a batch of sentences into safe, checked translations.

localize_batch(texts, src, tgt, mode) runs these steps (see the table in CLAUDE.md "Pipeline"):

  step                                              full   no_glossary   raw
  1  exact TM lookup (human entries win)            yes    -             -
  2  glossary rewrite (English pre-edit)            yes    -             -
  3  protect: placeholders, tags, numbers, ...      yes    yes (no DNT)  -
  3b pattern TM lookup on the masked text           yes    -             -
  4  translate (one batched model call)             yes    yes           yes
  5  fix model quirks, glossary replace, restore    yes    yes (no rep.) -
  6  validate + retry ladder                        yes    yes           -
  7  store clean results in the TM                  yes    -             -
  +  optional confidence (back-translation + chrF)  any mode, only when asked (engine/quality.py)

Retry ladder (step 6), in this order, for segments that fail validation:
  1. primary attempt with [N] markers
  2. re-translate once with ZZNZZ markers
  3. last resort: split the sentence around the markers and translate the pieces (flag fallback_split, amber in
     the UI - word order may suffer in verb-final languages and Arabic)
  4. keep the best attempt, add any missing token at the end, flag needs_review (red). A token is never dropped.

Each input text is treated as ONE segment (split paragraphs into sentences first with engine/segment.py).
The glossary rules are in engine/glossary.py (data/glossary.csv); human translations from data/seed_tm.csv are loaded
into the TM the first time the shared TM is used.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field

from engine import langs, postfix, protect, quality, validate
from engine.backends.base import TranslationBackend
from engine.glossary import Glossary, get_glossary
from engine.paths import data_file
from engine.tm import TranslationMemory

MODES = ("full", "no_glossary", "raw")

_default_backend: TranslationBackend | None = None
_default_tm: TranslationMemory | None = None
_defaults_lock = threading.Lock()


def get_backend() -> TranslationBackend:
    """The shared IndicTrans2 backend (two models, each loaded lazily on first use; see backends/indictrans2_ct2.py)."""
    global _default_backend
    with _defaults_lock:
        if _default_backend is None:
            from engine.backends.indictrans2_ct2 import IndicTrans2Backend
            _default_backend = IndicTrans2Backend()
        return _default_backend


def get_tm() -> TranslationMemory:
    """The shared translation memory in data/linguagrid.db, with data/seed_tm.csv loaded as human entries."""
    global _default_tm
    with _defaults_lock:
        if _default_tm is None:
            _default_tm = TranslationMemory()
            _default_tm.import_csv(data_file("seed_tm.csv"))
        return _default_tm


def machine_tm_version(gloss: Glossary, backend: TranslationBackend) -> str:
    """The version part of every machine TM key: glossary hash + post-fix rules version + model id.
    Example: "e2534729af+pf7+indictrans2-200m@ee04de9+524aade"."""
    model_id = getattr(backend, "cache_id", None) or backend.name
    return f"{gloss.version}+pf{postfix.RULES_VERSION}+{model_id}"


# ---- one attempt ---------------------------------------------------------------------------------------------
@dataclass
class Attempt:
    rung: str            # primary | zz_retry | split | memory_pattern
    canonical: str       # model output with markers rewritten as [N], quirks fixed
    text: str            # final text with tokens restored
    issues: list[dict] = field(default_factory=list)


def finish(source: str, masked: protect.Masked, output: str, style: str, rung: str, src: str, tgt: str,
           glossary: Glossary | None, as_written: bool = False) -> Attempt:
    """Step 5 + 6 for one model output: read markers back, fix quirks, apply glossary replace rules (while the
    tokens are still hidden, so a rule can never change one), restore tokens, validate.
    as_written=True (a human pattern from the TM) skips the quirk fixes: only restore and validate."""
    canonical, counts = protect.canonicalize(output, style)
    if as_written:
        text = protect.restore(canonical, masked.tokens)
        return Attempt(rung, canonical, text, validate.validate(source, text, counts, masked.tokens))
    canonical = postfix.detokenize(canonical)
    canonical = postfix.drop_stray_marker_symbols(masked.text, canonical)
    canonical = postfix.drop_marker_fragments(masked.text, canonical)
    canonical = postfix.pipe_for_comma(masked.text, canonical)
    canonical = postfix.prime_for_punctuation(masked.text, canonical)
    canonical = postfix.glue_signs(masked.text, canonical)
    canonical = postfix.drop_stray_latin1(masked.text, canonical)
    canonical = postfix.fix_question_mark(masked.text, canonical)
    canonical = postfix.fix_hyphens(masked.text, canonical)
    canonical = postfix.fix_tag_spacing(masked.text, canonical, masked.tokens)
    canonical = postfix.fix_colons(masked.text, canonical)
    if tgt == "en":
        canonical = postfix.fix_comma_read_as_colon(masked.text, canonical)
        canonical = postfix.space_after_sentence_end(masked.text, canonical)
    if tgt == "hi":
        canonical = postfix.fix_hindi_full_stop(masked.text, canonical)
    if tgt == "ml":
        canonical = postfix.fix_malayalam_zwj_chillu(canonical)
        canonical = postfix.fix_malayalam_chillu(canonical)
        canonical = postfix.fix_malayalam_offline(canonical)
    if glossary is not None:
        canonical = glossary.replace(canonical, source, src, tgt)
    text = protect.restore(canonical, masked.tokens)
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


def marker_styles(backend) -> tuple[str, str]:
    """(primary, retry) marker styles: measured per model. Default [N] then ZZNZZ; IndicTrans2 ZZNZZ then #N."""
    return tuple(getattr(backend, "marker_styles", ("bracket", "zz")))


def localize_nbest(text: str, src: str, tgt: str, *, backend, n: int = 4, extra_protect: tuple = (),
                   mask_values: bool | tuple = True) -> list[Attempt]:
    """The model's n best translations of one sentence, each restored, post-fixed and validated like the normal path
    (no glossary, no memory). Used only by engine/repair.py for a sentence the safeguards flagged."""
    kinds = mask_values if isinstance(mask_values, tuple) else None
    masked = protect.mask(text, tuple(extra_protect), builtin=bool(mask_values), kinds=kinds)
    first, _ = marker_styles(backend)
    hyps = backend.translate_nbest([protect.with_style(masked.text, first)], src, tgt, n)[0]
    return [finish(text, masked, h, first, "nbest", src, tgt, None) for h in hyps]


def translate_with_ladder(sources: list[str], maskeds: list[protect.Masked], backend: TranslationBackend,
                          src: str, tgt: str, glossary: Glossary | None) -> list[Attempt]:
    """Steps 4-6 for many segments: one batched model call per rung, only failing segments go to the next rung."""
    attempts: list[list[Attempt]] = [[] for _ in sources]
    first, second = marker_styles(backend)
    primary = backend.translate_batch([protect.with_style(m.text, first) for m in maskeds], src, tgt)
    for i, out in enumerate(primary):
        attempts[i].append(finish(sources[i], maskeds[i], out, first, "primary", src, tgt, glossary))

    failing = [i for i, a in enumerate(attempts) if a[-1].issues]
    if failing:  # rung 2: the other marker style
        outs = backend.translate_batch([protect.with_style(maskeds[i].text, second) for i in failing], src, tgt)
        for i, out in zip(failing, outs):
            attempts[i].append(finish(sources[i], maskeds[i], out, second, "zz_retry", src, tgt, glossary))

    failing = [i for i, a in enumerate(attempts) if a[-1].issues]
    if failing:  # rung 3: split around the markers
        outs = _translate_split([maskeds[i] for i in failing], backend, src, tgt)
        for i, out in zip(failing, outs):
            attempts[i].append(finish(sources[i], maskeds[i], out, "bracket", "split", src, tgt, glossary))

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
                    needs_review=False, tokens=None, rung: str, memory_origin: str | None = None) -> dict:
    return {"source": source, "text": text, "issues": issues or [], "from_memory": from_memory,
            "memory_origin": memory_origin, "fallback_split": fallback_split, "needs_review": needs_review,
            "protected_tokens": list(tokens or []), "rung": rung, "confidence": None}


def localize_batch(texts: list[str], src: str, tgt: str, mode: str = "full", *,
                   backend: TranslationBackend | None = None, tm: TranslationMemory | None = None,
                   glossary: Glossary | None = None, confidence: bool = False, memory: bool = True,
                   extra_protect: tuple = (), mask_values: bool | tuple = True) -> list[dict]:
    """Translate each text (one segment each) from src to tgt.

    Returns, per input, {source, text, issues, from_memory, memory_origin, fallback_split, needs_review,
    protected_tokens, rung, confidence}.
    rung says where the answer came from: memory_exact, memory_pattern, primary, zz_retry, split, needs_review,
    unchanged (nothing to translate) or raw. memory_origin is "human" or "machine" for memory hits, else None.
    confidence is None unless confidence=True (then 0-100, see engine/quality.py; costs one more model call).
    glossary and tm default to the shared ones (data/glossary.csv, data/linguagrid.db); tests pass their own.
    memory=False: no translation-memory lookup and no store at all (steps 1, 3b and 7 skipped), even in full mode.
    Phase 2 scoring (engine/api.py) and the benchmarks use this: scored inference must be uncached.
    extra_protect: more compiled regexes to hide behind markers (context protected terms), in full and no_glossary.
    mask_values=False: hide only extra_protect, not the built-in numbers/units/IDs. A tuple of pattern names: hide
    only those built-in kinds. engine/api.py passes protect.XX_EN_KINDS for Indic -> English: the model copies plain
    numbers from an Indic sentence as they are (T01-T05 baseline kept every number), masking those only caused
    retries, but it mangled codes, money, slash dates and °C (13 Dec stress set). The safeguards check every value.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    langs.get(src)  # raises a clear error for an unsupported language code
    langs.get(tgt)
    backend = backend or get_backend()

    if mode == "raw":  # what the bare model does - untouched
        outs = backend.translate_batch(list(texts), src, tgt)
        results = [_segment_result(t, o, rung="raw") for t, o in zip(texts, outs)]
        if confidence:
            quality.add_confidence(results, list(texts), src, tgt, backend)
        return results

    full = mode == "full"  # only full mode uses the glossary and the TM
    gloss = (glossary or get_glossary()) if full else None
    tm = (tm or get_tm()) if (full and memory) else None
    # machine TM key: a new glossary.csv, new post-fix rules or a different model all mean old machine answers
    # are not reused (human entries ignore this key)
    version = machine_tm_version(gloss, backend) if gloss else ""
    dnt = (gloss.dnt_patterns(tgt) if gloss else ()) + tuple(extra_protect)

    unique = list(dict.fromkeys(texts))  # identical segments are translated once
    pre = {t: gloss.rewrite(t, src, tgt) if gloss else t for t in unique}  # step 2 (English pre-edit)
    done: dict[str, dict] = {}
    for text in unique:
        if src == tgt or not any(ch.isalpha() for ch in text):
            done[text] = _segment_result(text, text, rung="unchanged")
            continue
        if tm and (hit := tm.lookup_exact(text, src, tgt, version)):  # step 1
            tokens = protect.mask(pre[text], dnt).tokens  # so the UI can still highlight them
            done[text] = _segment_result(text, hit.target_text, from_memory=True, tokens=tokens,
                                         rung="memory_exact", memory_origin=hit.origin)

    todo = [t for t in unique if t not in done]
    maskeds = {}
    for text in todo:
        kinds = mask_values if isinstance(mask_values, tuple) else None
        maskeds[text] = protect.mask(pre[text], dnt, builtin=bool(mask_values), kinds=kinds)  # step 3
        if not any(ch.isalpha() for ch in maskeds[text].text):  # only protected tokens, e.g. "412.5 kWh"
            done[text] = _segment_result(text, text, tokens=maskeds[text].tokens, rung="unchanged")
    todo = [t for t in todo if t not in done]

    if tm:  # step 3b: pattern TM (only meaningful when something was masked)
        for text in todo:
            m = maskeds[text]
            if m.tokens and (hit := tm.lookup_pattern(m.text, src, tgt, version)):
                # a person's pattern is used as written (like a human exact entry): no post-fix, no replace rules
                a = finish(text, m, hit.target_text, "bracket", "memory_pattern", src, tgt,
                           None if hit.origin == "human" else gloss, as_written=hit.origin == "human")
                if not a.issues:
                    done[text] = _segment_result(text, a.text, from_memory=True, tokens=m.tokens,
                                                 rung="memory_pattern", memory_origin=hit.origin)
        todo = [t for t in todo if t not in done]

    if todo:  # steps 4-6
        attempts = translate_with_ladder(todo, [maskeds[t] for t in todo], backend, src, tgt, gloss)
        for text, a in zip(todo, attempts):
            m = maskeds[text]
            issues = list(a.issues)
            if a.rung == "split":
                issues.append(validate.issue("fallback_split", "Translated in pieces around protected text; "
                                                               "word order may need a check"))
            done[text] = _segment_result(text, a.text, issues=issues, fallback_split=a.rung == "split",
                                         needs_review=a.rung == "needs_review", tokens=m.tokens, rung=a.rung)
            if tm and a.rung in ("primary", "zz_retry"):  # step 7: only clean results are remembered
                tm.store("exact", text, a.text, src, tgt, glossary_version=version)
                if m.tokens:
                    tm.store("pattern", m.text, a.canonical, src, tgt, glossary_version=version)

    if confidence:  # optional: back-translate and compare with the English the model was given
        quality.add_confidence([done[t] for t in unique], [pre[t] for t in unique], src, tgt, backend, dnt)

    return [dict(done[t]) for t in texts]
