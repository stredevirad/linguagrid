"""Check a translation before we trust it. Returns a list of issues; an empty list means "clean".

Rules:
- every protected token appears exactly once (no missing, no duplicate markers);
- no invented markers (e.g. "[3]" when only [0]-[2] were issued);
- HTML tags still nest properly if they did in the source;
- the output is not empty when the source was not;
- no " ⁇ " in the output (the model's mark for a character it cannot write) unless the source had one.
Any issue sends the segment down the retry ladder in pipeline.py.
"""
from __future__ import annotations

import re
from collections import Counter

_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9-]*)[^<>]*?(/?)>")
UNKNOWN = "⁇"  # what SentencePiece decodes an unknown piece to
VOID_TAGS = {"br", "img", "hr", "input", "meta", "link", "wbr", "source", "area", "col", "embed", "track"}


def issue(kind: str, message: str, token: str | None = None) -> dict:
    """One problem found in a segment. kind: missing_token, duplicate_token, unknown_marker, tags_out_of_order,
    empty_output, unknown_character, fallback_split."""
    return {"type": kind, "message": message, "token": token}


def tags_well_formed(text: str) -> bool:
    """True if every opening tag is closed in the right order (void tags such as <br> are ignored)."""
    stack: list[str] = []
    for closing, name, self_closing in _TAG.findall(text):
        name = name.lower()
        if name in VOID_TAGS or self_closing:
            continue
        if not closing:
            stack.append(name)
        elif not stack or stack.pop() != name:
            return False
    return not stack


def validate(source: str, output: str, marker_counts: Counter, tokens: list[str]) -> list[dict]:
    """Compare the restored output with the source and the markers the model returned."""
    issues = []
    for n, token in enumerate(tokens):
        count = marker_counts.get(n, 0)
        if count == 0:
            issues.append(issue("missing_token", f"Protected text {token!r} was dropped by the model", token))
        elif count > 1:
            issues.append(issue("duplicate_token", f"Protected text {token!r} appeared {count} times", token))
    for n in sorted(k for k in marker_counts if k >= len(tokens)):
        issues.append(issue("unknown_marker", f"The model invented marker [{n}]"))
    if tags_well_formed(source) and not tags_well_formed(output):
        issues.append(issue("tags_out_of_order", "HTML tags are no longer properly nested"))
    if source.strip() and not output.strip():
        issues.append(issue("empty_output", "The model returned nothing"))
    if UNKNOWN in output and UNKNOWN not in source:
        issues.append(issue("unknown_character", "The model could not write a character (shown as ⁇)"))
    return issues
