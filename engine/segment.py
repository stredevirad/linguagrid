"""Split text into sentences WITHOUT losing anything, so the translation keeps the original layout.

The model translates one sentence at a time best. But a paragraph's line breaks, blank lines and indentation must
come back exactly as they were ("preserve formatting"). So `split()` returns chunks of two kinds:
  - sentences (translate these), and
  - separators (newlines, spaces between sentences, indentation - copied as they are).
Joining all chunks gives back the exact original text.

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


def _split_line(line: str, lang: str) -> list[Chunk]:
    """Turn one line into sentence chunks with the exact whitespace between them kept as separators."""
    chunks: list[Chunk] = []
    cursor = 0
    for sent in sentences(line, lang):
        start = line.find(sent, cursor)
        if start < 0:  # a splitter changed the text: give up on splitting this line rather than lose characters
            return [Chunk(line, True)]
        if start > cursor:
            chunks.append(Chunk(line[cursor:start], False))
        chunks.append(Chunk(sent, True))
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
