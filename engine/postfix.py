"""Small repairs for known NLLB quirks. Each works on the model output while markers are still "[N]".

1. Colon -> visarga/aytham. NLLB writes the colon of "Warning:" as ः (Hindi), ഃ (Malayalam) or ஃ (Tamil)
   (measured, evidence/probe_output.txt: "चेतावनीः", "ശ്രദ്ധഃ", "எச்சரிக்கைஃ"). We turn it back into ':' only when
   the English source had a colon, at most as many times as the source had colons, and only at the END of a word.
   Real words such as दुःख (Hindi) or எஃகு (Tamil) have the sign in the middle and are left alone.
2. Spaces around tags. The model likes "<b> ചേതാവനി </b>" even when the source was "<b>Warning</b>". If the source
   had no space between a tag and its neighbour, we remove the space the model added. Same for punctuation glued
   to a token in the source ("{{customer}}," must not become "{{customer}} ،" in Arabic), and for a space the
   model puts between a token and the full stop ("عاكسك Sungrow ." -> "عاكسك Sungrow.").
"""
from __future__ import annotations

import re

COLON_LOOKALIKES = "ःഃஃ"  # Devanagari visarga ः, Malayalam visarga ഃ, Tamil aytham ஃ
_COLON_AT_WORD_END = re.compile(rf"[{COLON_LOOKALIKES}](?=\s|\[|<|$|[.,;!?)\]\"'”’])")
_GLUED_PUNCT = ",.;:!?"
_TARGET_PUNCT = "،؛؟।"  # Arabic comma, semicolon, question mark; Devanagari danda


def fix_colons(masked_source: str, masked_output: str) -> str:
    """Turn a word-final ः/ഃ/ஃ back into ':' when the source had a colon (left to right, at most as many as there
    were colons in the source text outside protected tokens)."""
    budget = masked_source.count(":") - masked_output.count(":")
    if budget <= 0:
        return masked_output

    def swap(m: re.Match) -> str:
        nonlocal budget
        if budget <= 0:
            return m.group(0)
        budget -= 1
        return ":"

    return _COLON_AT_WORD_END.sub(swap, masked_output)


def fix_tag_spacing(masked_source: str, masked_output: str, tokens: list[str]) -> str:
    """Remove spaces the model put between a tag marker and the word it was glued to in the source."""
    out = masked_output
    for n, token in enumerate(tokens):
        marker = f"[{n}]"
        pos = masked_source.find(marker)
        if pos < 0:
            continue
        before = masked_source[pos - 1] if pos > 0 else ""
        after_pos = pos + len(marker)
        after = masked_source[after_pos] if after_pos < len(masked_source) else ""
        if token.endswith(">") and after and not after.isspace():
            out = re.sub(re.escape(marker) + r"[ \t]+", marker, out)
        if token.startswith("<") and before and not before.isspace():
            out = re.sub(r"[ \t]+" + re.escape(marker), marker, out)
        if after and after in _GLUED_PUNCT:  # "{{customer}}," must not become "{{customer}} ،"
            out = re.sub(re.escape(marker) + rf"[ \t]+(?=[{_GLUED_PUNCT}{_TARGET_PUNCT}])", marker, out)
    if tokens and not re.search(rf"[ \t][{_GLUED_PUNCT}]", masked_source):
        # The source never puts a space before punctuation, so a space the model put between a marker and the
        # final punctuation is a quirk: "عاكسك [0] ." -> "عاكسك [0]." (measured in Arabic, P2).
        out = re.sub(rf"(\[\d+\])[ \t]+(?=[{_GLUED_PUNCT}{_TARGET_PUNCT}](?:\s|$))", r"\1", out)
    return out


def tidy_spaces(text: str) -> str:
    """Collapse double spaces and remove a space before closing punctuation (used after re-joining split pieces)."""
    text = re.sub(r"[ \t]{2,}", " ", text)
    return re.sub(r"[ \t]+([.,;:!?।؟،)])", r"\1", text).strip()
