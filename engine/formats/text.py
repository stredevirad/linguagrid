"""Plain text and paragraphs - and the shared core that every other format adapter uses.

localize_texts(texts, src, tgt) is the ONE place where formats meet the pipeline:
  1. split each text into sentences with engine/segment.py (P1 found that a whole paragraph sent as one segment can
     lose a sentence), keeping line breaks and spaces as separators;
  2. keep HTML-like tags balanced inside one segment: a tag pair that wraps the whole text is peeled off first, and
     sentences that split a tag pair (<a>First. Second</a>) are merged back into one segment;
  3. send every sentence of every text to pipeline.localize_batch in ONE call per target language;
  4. re-join each text with its original separators.
A person's approved translation of a whole multi-sentence text (an edited app string) wins over step 3.

The glossary and translation memory are the live ones in data/ (data/glossary.csv, data/linguagrid.db with
data/seed_tm.csv loaded) unless a test passes its own.
"""
from __future__ import annotations

import re

from engine import detect, pipeline, protect, segment
from engine.glossary import get_glossary
from engine.validate import tags_well_formed

_OPEN = re.compile(r"^<([A-Za-z][A-Za-z0-9-]*)(?:\s[^<>]*)?>")


def _close_tag_at_end(text: str, name: str) -> re.Match | None:
    return re.search(rf"</{re.escape(name)}\s*>$", text)


def peel_wrapper(text: str) -> tuple[str, str, str]:
    """'<i>One. Two.</i>' -> ('<i>', 'One. Two.', '</i>'): a tag pair around the WHOLE text is set aside, so the
    sentences inside can be translated one by one. Repeats for nested wrappers ('<p><b>..</b></p>')."""
    before, after = "", ""
    core = text
    while True:
        stripped = core.strip()
        m = _OPEN.match(stripped)
        end = _close_tag_at_end(stripped, m.group(1)) if m else None
        if not m or not end or end.start() < m.end():
            return before, core, after
        inner = stripped[m.end():end.start()]
        if not tags_well_formed(inner):  # '<b>a</b> x <b>b</b>': the first <b> does not wrap everything
            return before, core, after
        lead = core[: len(core) - len(core.lstrip())]
        trail = core[len(core.rstrip()):]
        before, after = before + lead + m.group(0), stripped[end.start():] + trail + after
        core = inner


def pieces(text: str, lang: str) -> list[tuple[str, bool]]:
    """Split text into (piece, translate?) pairs; ''.join of the pieces is the original text.

    Sentence pieces never cut a tag pair in two (adjacent sentences are merged until their tags balance). If the
    tags never balance ("Mail <support@solyield.com> today." looks like an unclosed tag), the sentences are sent
    one by one after all: one long segment can lose a sentence (P1), and nesting is not checked for such text."""
    before, core, after = peel_wrapper(text)
    out: list[tuple[str, bool]] = [(before, False)] if before else []
    group: list[segment.Chunk] = []  # sentences (and the separators between them) waiting for their tags to balance
    for chunk in segment.split(core, lang):
        if not chunk.is_sentence and not group:
            out.append((chunk.text, False))
            continue
        group.append(chunk)
        if chunk.is_sentence and tags_well_formed("".join(c.text for c in group)):
            out.append(("".join(c.text for c in group), True))
            group = []
    out.extend((c.text, c.is_sentence) for c in group)  # never balanced: one sentence per segment
    if after:
        out.append((after, False))
    return out


def _memory_segment(source: str, target: str, tokens: list[str], confidence: bool) -> dict:
    """A segment result (same keys as pipeline.localize_batch) for a whole text a person translated."""
    return {"source": source, "text": target, "issues": [], "from_memory": True, "memory_origin": "human",
            "fallback_split": False, "needs_review": False, "protected_tokens": tokens, "rung": "memory_exact",
            "confidence": 100 if confidence else None}


def localize_texts(texts: list[str], src: str, tgt: str, mode: str = "full", *, backend=None, tm=None,
                   glossary=None, confidence: bool = False) -> list[dict]:
    """Localize many texts (paragraphs, UI strings, table cells...) into ONE target with ONE localize_batch call.

    Returns, per text, {"text": translated text with the original layout, "segments": [pipeline segment results]}.
    """
    split = [pieces(t, src) for t in texts]
    results: list[dict | None] = [None] * len(texts)

    if mode == "full" and src != tgt:  # a person's translation of the WHOLE text wins (e.g. an edited app string)
        memory = tm or pipeline.get_tm()
        gloss = glossary or get_glossary()
        for i, text in enumerate(texts):
            if any(ch.isalpha() for ch in text) and (hit := memory.lookup_human(text, src, tgt)):
                tokens = protect.mask(text, gloss.dnt_patterns(tgt)).tokens
                lead, trail = text[: len(text) - len(text.lstrip())], text[len(text.rstrip()):]  # e.g. "| cell |"
                results[i] = {"text": lead + hit.target_text.strip() + trail, "segments":[_memory_segment(text.strip(), hit.target_text,
                                                                                    tokens, confidence)]}

    sentences = [p for i, parts in enumerate(split) if results[i] is None for p, tr in parts if tr]
    done = iter(pipeline.localize_batch(sentences, src, tgt, mode, backend=backend, tm=tm, glossary=glossary,
                                        confidence=confidence) if sentences else [])
    for i, parts in enumerate(split):
        if results[i] is not None:
            continue
        out, segs = [], []
        for piece, translate in parts:
            if translate:
                seg = next(done)
                segs.append(seg)
                out.append(seg["text"])
            else:
                out.append(piece)
        results[i] = {"text": "".join(out), "segments": segs}
    return results


def summarize(segments: list[dict]) -> dict:
    """Counts the UI shows next to a document or bundle, plus every issue with the sentence it belongs to."""
    return {
        "segments": len(segments),
        "from_memory": sum(s["from_memory"] for s in segments),
        "fallback_split": sum(s["fallback_split"] for s in segments),
        "needs_review": sum(s["needs_review"] for s in segments),
        "issues": [dict(issue, source=s["source"]) for s in segments for issue in s["issues"]],
    }


def resolve_source(text: str, source: str) -> str:
    """'auto' -> the detected language (engine/detect.py); any other code is returned as it is."""
    return detect.detect(text) if source == "auto" else source


def localize_text(text: str, source: str, targets: list[str], mode: str = "full", **engine) -> dict:
    """Plain text / paragraphs into several languages (the Translate tab).

    Returns {"source": src, "targets": {lang: {"text", "segments", "summary"}}}. source may be "auto".
    engine: backend / tm / glossary / confidence, passed through to localize_batch.
    """
    src = resolve_source(text, source)
    out = {}
    for tgt in targets:
        res = localize_texts([text], src, tgt, mode, **engine)[0]
        out[tgt] = {**res, "summary": summarize(res["segments"])}
    return {"source": src, "targets": out}
