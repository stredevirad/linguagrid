"""Split text into sentences WITHOUT losing anything, so the translation keeps the original layout.

The model translates one sentence at a time best. But a paragraph's line breaks, blank lines and indentation must
come back exactly as they were ("preserve formatting"). So `split()` returns chunks of two kinds:
  - sentences (translate these), and
  - separators (newlines, spaces between sentences, indentation - copied as they are).
Joining all chunks gives back the exact original text.

Also kept as separators, never sent to the model (13 Dec, unseen-text round 2, evidence/hidden_like_2_*.md):
  - a list marker at the start of a line ("1. ", "2) ", "- ", "• "): in Hindi/Malayalam -> English the model glued
    the number into the sentence ("Wait for 2. 5 minutes") or invented "a.c." / "b." after it;
  - emoji and pictograph runs (☀️👍 ⚠️ 🔋 🙏): the model dropped them, wrote "†" for 🙏, or broke the word order
    and the sentence had to be split around them.
A dot inside an e-mail address, a URL, a decimal number or a common abbreviation ("approx.", "Rs.") is never a
sentence end: the Malayalam splitter cut
"support@solyield.in" after "solyield." and the e-mail was lost.

Sentence splitters: pysbd for English and Arabic (Swahili uses the English rules), indic-nlp-library for Hindi,
Malayalam and Tamil (idea from ymoslem/DesktopTranslator utils/paragraph_splitter.py, MIT), and a simple regex if a
splitter fails.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

INDIC = {"hi", "ml", "ta"}
PYSBD_LANG = {"en": "en", "sw": "en", "ar": "ar"}
_LINE_BREAKS = re.compile(r"(\s*\n\s*)")
_FALLBACK = re.compile(r"(?<=[.!?।؟])\s+")
_LIST_MARK = re.compile(r"^(?:[-•*▪●◦·–]|\(?\d{1,2}[.)]|\(?[a-z][.)])\s+(?=\S)")
_EMOJI = re.compile(r"\s*(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF]"
                    r"[\uFE0F\u200D\u20E3\U0001F3FB-\U0001F3FF]*)+\s*")
# dots that do not end a sentence: inside an e-mail, a URL or a decimal number
_NO_SPLIT = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b|\b(?:https?://|www\.)\S+[^\s.,;:!?)]|\d\.\d"
                       # abbreviations that end with a dot inside a sentence (pysbd split "approx. 10.30 am", the
                       # Malayalam splitter split "Rs. 1,250" - round 2b, 13 Dec)
                       r"|\b(?:approx|e\.g|i\.e|etc|vs|Mr|Mrs|Ms|Dr|No|Nos|Rs|Ltd|Pvt|dept|qty|amt|min|max)\.(?=\s+\S)")
_SHIELD = "\u2024"  # ONE DOT LEADER: looks like a dot, is not a sentence end for any splitter


@dataclass(frozen=True)
class Chunk:
    text: str
    is_sentence: bool  # False = separator (whitespace), copied unchanged


@lru_cache(maxsize=None)
def _pysbd(lang: str):
    import pysbd
    return pysbd.Segmenter(language=lang, clean=False)


def sentences(line: str, lang: str) -> list[str]:
    """Split one line (no newlines) into sentences with a language-appropriate splitter."""
    try:
        if lang in INDIC:
            from indicnlp.tokenize import sentence_tokenize
            parts = sentence_tokenize.sentence_split(line, lang=lang)
        else:
            parts = _pysbd(PYSBD_LANG.get(lang, "en")).segment(line)
    except Exception:
        parts = _FALLBACK.split(line)
    return [p.strip() for p in parts if p.strip()]


def _shield(line: str) -> str:
    """The same line with every dot inside an e-mail, URL or decimal number replaced by a same-length non-dot."""
    return _NO_SPLIT.sub(lambda m: m.group(0).replace(".", _SHIELD), line)


def _split_line(line: str, lang: str) -> list[Chunk]:
    """Turn one line into sentence chunks with the exact whitespace between them kept as separators.
    Leading list markers and emoji runs become separators (see the module docstring)."""
    chunks: list[Chunk] = []
    mark = _LIST_MARK.match(line)
    if mark:
        chunks.append(Chunk(mark.group(0), False))
        line = line[mark.end():]
    cursor = 0
    for m in _EMOJI.finditer(line):
        if m.start() > cursor:
            chunks.extend(_split_text(line[cursor:m.start()], lang))
        chunks.append(Chunk(m.group(0), False))
        cursor = m.end()
    if cursor < len(line):
        chunks.extend(_split_text(line[cursor:], lang))
    return chunks


def _split_text(line: str, lang: str) -> list[Chunk]:
    """Sentence chunks for a piece of a line (no list marker, no emoji)."""
    chunks: list[Chunk] = []
    shielded = _shield(line)  # same length as line, so positions match
    cursor = 0
    for sent in sentences(shielded, lang):
        start = shielded.find(sent, cursor)
        if start < 0:  # a splitter changed the text: give up on splitting this line rather than lose characters
            return [Chunk(line, not line.isspace())]
        if start > cursor:
            chunks.append(Chunk(line[cursor:start], False))
        chunks.append(Chunk(line[start:start + len(sent)], True))
        cursor = start + len(sent)
    if cursor < len(line):
        rest = line[cursor:]
        chunks.append(Chunk(rest, not rest.isspace()))
    return chunks


def split(text: str, lang: str) -> list[Chunk]:
    """Split text into sentence and separator chunks. ''.join(c.text for c in split(t)) == t, always."""
    chunks: list[Chunk] = []
    for i, part in enumerate(_LINE_BREAKS.split(text)):
        if not part:
            continue
        if i % 2 == 1 or part.isspace():  # odd parts are the captured line-break separators
            chunks.append(Chunk(part, False))
            continue
        lead = len(part) - len(part.lstrip())
        trail = len(part.rstrip())
        if lead:
            chunks.append(Chunk(part[:lead], False))
        chunks.extend(_split_line(part[lead:trail], lang))
        if trail < len(part):
            chunks.append(Chunk(part[trail:], False))
    return chunks


def join(chunks: list[Chunk], translations: list[str]) -> str:
    """Rebuild text: sentence chunks are replaced, in order, by `translations`; separators are kept."""
    it = iter(translations)
    return "".join(next(it) if c.is_sentence else c.text for c in chunks)
