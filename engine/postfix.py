"""Small repairs for measured model quirks (rules 1-6 from NLLB/MADLAD, rule 7 from IndicTrans2). Each works on the model output while markers are still "[N]".

1. Colon -> visarga/aytham. NLLB writes the colon of "Warning:" as ः (Hindi), ഃ (Malayalam) or ஃ (Tamil)
   (measured, evidence/probe_output.txt: "चेतावनीः", "ശ്രദ്ധഃ", "எச்சரிக்கைஃ"). We turn it back into ':' only when
   the English source had a colon, at most as many times as the source had colons, and only at the END of a word.
   Real words such as दुःख (Hindi) or எஃகு (Tamil) have the sign in the middle and are left alone.
2. Spaces around tags. The model likes "<b> ചേതാവനി </b>" even when the source was "<b>Warning</b>". If the source
   had no space between a tag and its neighbour, we remove the space the model added. Same for punctuation glued
   to a token in the source ("{{customer}}," must not become "{{customer}} ،" in Arabic), and for a space the
   model puts between a token and the full stop ("عاكسك Sungrow ." -> "عاكسك Sungrow.").
3. Hindi full stop (hi only). The model often ends a Hindi sentence with an ASCII '.' instead of the danda '।',
   nearly always when a protected token ends the sentence ("... [2]." -> "... {{visit_date}}."), measured in P2
   (evidence/compare_modes.txt). If the source ended with '.', the final '.' becomes '।'. Only the LAST character
   is touched (412.5 is safe), and not after a Latin letter (an abbreviation such as "Ltd." stays).
4. Malayalam broken chillu (ml only). The model writes consonant + virama + space where one chillu letter belongs:
   "ഉയര് ത്തുക" (should be ഉയർത്തുക), "കീഴില് ഒരു" (കീഴിൽ), "ഇൻവെര് റ്ററിലെ". Rules from the native review (P2):
   a) ര്/ല്/ള് at the end of a word -> ർ/ൽ/ൾ, unless the consonant is itself after a virama (കല്ല് stays).
      ണ് is never touched (ആണ് must not become ആൺ), and word-final ന് is left alone (കരാറിന്, ജനറേഷന് are
      correct) unless the next "word" is a broken-off fragment (rule b), which proves the word was split.
   b) chillu + one space + a fragment that cannot start a Malayalam word (റ്റ ത്ത ട്ട ക്ക പ്പ ന്ന ണ്ട ന്ത മ്പ):
      remove the space to join the word again.
5. Malayalam "offline" (ml only). The model writes ഓഫ്ലൈൻ with no break between ഫ് and ല, so the two letters can
   render as one conjunct ഫ്ല. Malayalam spells the English loan word with a zero-width non-joiner (U+200C)
   after the virama: ഓഫ്‌ലൈൻ, ഓഫ്‌ലൈനാണ്. We insert it (and remove a space the model sometimes puts there,
   "ഓഫ് ലൈനിൽ"). Native review, P3/P4.
6. Malayalam old-style chillus (ml only, first of the Malayalam rules). MADLAD writes a chillu the pre-2009 way:
   consonant + virama + ZERO WIDTH JOINER (U+200D), e.g. "ര്‍" instead of the atomic letter "ർ" (U+0D7C).
   Fonts usually draw both the same, but search, sorting, our own chillu rules and the human seeds all use the
   atomic letters (ൺ ൻ ർ ൽ ൾ ൿ, U+0D7A-U+0D7F), so we convert. One exception: old "ന്‍റ" (the nta sound) becomes
   the modern "ന്റ", not "ൻറ". A virama + ZERO WIDTH NON-JOINER (U+200C, as in ഓഫ്‌ലൈൻ) is never touched.
7. Detokenise (all languages, runs first). IndicTrans2 output is tokenised: a space before punctuation
   ("ആയിരുന്നു .", "है ।", "faulty ?") and inside brackets/quotes ("( INV-03 )"). We remove the space before
   . , ; : ! ? । ) ] and after ( [. Markers are already canonical "[N]" here (protect.canonicalize reads "[ 0 ]").
8. Question mark (all languages). IndicTrans2 often ends the translation of a question without "?" (measured:
   "...കുറഞ്ഞു" for "Why did generation decrease...?"). If the source ends with "?" and the output does not, a final
   "." / "।" is replaced by "?" (or "?" is added).
9. Hyphens (all languages). The model writes every hyphen with spaces ("उप - कुल", "{{customerName}} - നായി",
   "ग्राउंड - माउंटेड"). If the source has no spaced dash, " - " between two non-spaces becomes "-".
"""
from __future__ import annotations

import logging
import re

# Bump when a rule changes what the model's output turns into: it is part of the machine TM key (pipeline.py), so
# translations cached with the old rules are not reused.
log = logging.getLogger(__name__)
RULES_VERSION = "17"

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


_STRAY_SYMBOLS = "®©™′″"


def drop_stray_marker_symbols(masked_source: str, masked_output: str) -> str:
    """Rule 10: remove a symbol such as "®" or "′" that the model glued to a marker when the source has no such
    symbol ("ZZ0ZZ®" was measured where the source had "ZZ0ZZ,"). Symbols that ARE in the source are kept."""
    out = masked_output
    for sym in _STRAY_SYMBOLS:
        if sym not in masked_source:
            out = re.sub(r"(\[\d+\])" + re.escape(sym), r"\1", out)
    return out


def pipe_for_comma(masked_source: str, masked_output: str) -> str:
    """Rule 15: the model sometimes writes " | " where the source lists items with commas ("2 inverters, 128 panels,
    tilt 12°" -> "2 ഇൻവെർട്ടറുകൾ | 128 സോളാർ പാനലുകൾ | ...", en -> ml, 13 Dec round 2). Only when the source has no
    "|" and does have a comma: the bar becomes a comma again."""
    if "|" in masked_source or "," not in masked_source:
        return masked_output
    return re.sub(r"\s*\|\s*", ", ", masked_output)


def prime_for_punctuation(masked_source: str, masked_output: str) -> str:
    """Rule 16: a prime "′" the source does not have stands where the model dropped a comma or semicolon ("05-02-2027,"
    -> "05-02-2027′", "5th Jan;" -> "5th Jan′", en -> hi, 13 Dec round 2). Rule 10 already drops one glued to a
    marker; this one turns any other into a comma. A prime that IS in the source (12′ = 12 feet/minutes) stays."""
    if "′" in masked_source:
        return masked_output
    return re.sub(r"\s*′", ",", masked_output)


def glue_signs(masked_source: str, masked_output: str) -> str:
    """Rule 17: "−5 A" came back as "− 5 A" (hi -> en, 13 Dec, dash probe), which reads as a dash, not a minus. When
    the source writes a sign glued to a digit (-5, −5, +5), the same sign followed by a space and a digit in the
    output is glued again. Signs the source spaces itself are left alone."""
    for sign in "-−+":
        if re.search(rf"(?<![\w\d]){re.escape(sign)}\d", masked_source):
            masked_output = re.sub(rf"(?<![\w\d.,]){re.escape(sign)} (?=\d)", sign, masked_output)
    return masked_output


def drop_marker_fragments(masked_source: str, masked_output: str) -> str:
    """Rule 12: remove a leftover "zz" / "ZZ" (a piece of the ZZNZZ marker style) that the model wrote outside any
    marker, when the source has no such letters ("... your March bill.zz", ml -> en with a marker first, 13 Dec)."""
    if "zz" in re.sub(r"\[\d+\]", "", masked_source).lower():
        return masked_output
    return re.sub(r"\s?(?<![A-Za-z\d])[zZ]{2}(?![A-Za-z\d])", "", masked_output)


def drop_stray_latin1(masked_source: str, masked_output: str) -> str:
    """Rule 14: IndicTrans2's own target vocabulary contains mojibake pieces ("Â", "Ã", "®": pieces 28024, 28099, 27959
    of the indic-en model.TGT - learnt from badly decoded web text), and the decoder sometimes ends a sentence with a
    lone "Â" ("... 50 square meters.Â", ml -> en, 13 Dec). Our own files, database and bridge are UTF-8 throughout
    (checked 13 Dec), so this is model output, not our I/O. Narrow on purpose: only "Â" before a no-break space or at
    the very end, never when the source has "Â". Every removal is logged."""
    if "Â" in masked_source:
        return masked_output
    out = re.sub(r"\s?Â(?=\u00a0|$)", "", masked_output)
    if out != masked_output:
        log.warning("postfix rule 14 removed a stray 'Â' from the model output: %r", masked_output[-40:])
    return out


def space_after_sentence_end(masked_source: str, masked_output: str) -> str:
    """Rule 13 (-> English): "...the E-21 error.Pay ₹2,450" (ta -> en, 13 Dec) - a full stop, ! or ? glued to the
    next sentence gets its space back. Only between a lower-case word (2+ letters) and a capitalised word, so
    abbreviations (U.S.), decimals (2.5), codes and hidden values (URLs, e-mails are markers) are never touched.
    Also after a hidden value or a percentage ("25-45°C.The production", hi -> en, 13 Dec dash probe: "°C" is a marker
    "[1]" at this point)."""
    return re.sub(r"(?<=[a-z]{2}|\d\]|\d%)([.!?])(?=[A-Z][a-z])", r"\1 ", masked_output)


def fix_comma_read_as_colon(masked_source: str, masked_output: str) -> str:
    """Rule 11 (Indic -> English): IndicTrans2 wrote " : " for a comma ("ഇൻവെർട്ടർ ... കാണിക്കുന്നു, grid export" ->
    "Inverter ... shows : Grid export", 13 Dec stress set, ml and hi). When the source has commas but no colon, a
    colon with a space after it becomes a comma again (at most as many as the source has commas). Times (7:45) have
    no space after the colon and are never touched. A source with its own colons keeps that many, left to right, and
    only the extra ones are swapped ("Site [0]: [1], 2 inverters" -> "Site [0]: [1]: 2 inverters", round 2, ml/ta)."""
    if "," not in masked_source:
        return masked_output
    keep = len(re.findall(r":\s", masked_source))
    budget = masked_source.count(",")

    def swap(m: re.Match) -> str:
        nonlocal budget, keep
        if keep > 0:
            keep -= 1
            return m.group(0)
        if budget <= 0:
            return m.group(0)
        budget -= 1
        nxt = m.group(1)
        return ", " + (nxt.lower() if nxt.isupper() and not m.group(2) else nxt) + m.group(2)

    return re.sub(r"\s?:\s+([A-Za-z\d\[])([A-Z]?)", swap, masked_output)


def tidy_spaces(text: str) -> str:
    """Collapse double spaces and remove a space before closing punctuation (used after re-joining split pieces)."""
    text = re.sub(r"[ \t]{2,}", " ", text)
    return re.sub(r"[ \t]+([.,;:!?।؟،)])", r"\1", text).strip()


# ---- 3. Hindi: '.' -> '।' -------------------------------------------------------------------------------------
_HINDI_FINAL_DOT = re.compile(r"(?<=[\u0900-\u097F\]0-9])\.(?=\s*$)")  # after Devanagari, a marker or a digit


def fix_hindi_full_stop(masked_source: str, masked_output: str) -> str:
    """Hindi output: a final '.' becomes the danda '।' when the source sentence ended with '.'."""
    if not masked_source.rstrip().endswith(".") or masked_source.rstrip().endswith(".."):
        return masked_output
    return _HINDI_FINAL_DOT.sub("।", masked_output)


# ---- 4. Malayalam: broken chillu ----------------------------------------------------------------------------
VIRAMA = "\u0d4d"  # Malayalam virama (്)
_CHILLU = {"ര": "ർ", "ല": "ൽ", "ള": "ൾ", "ന": "ൻ"}
_NO_WORD_START = "|".join(["റ്റ", "ത്ത", "ട്ട", "ക്ക", "പ്പ", "ന്ന", "ണ്ട", "ന്ത", "മ്പ"])
_BROKEN_FRAGMENT = rf" (?={_NO_WORD_START})"
# a) ര്/ല്/ള് + whitespace or end of text, not part of a conjunct
_WORD_FINAL_RLL = re.compile(rf"(?<!{VIRAMA})([രലള]){VIRAMA}(?=\s|$)")
# a) ന് only when a broken-off fragment follows
_SPLIT_NA = re.compile(rf"(?<!{VIRAMA})ന{VIRAMA}(?={_BROKEN_FRAGMENT})")
# b) chillu + one space + broken-off fragment
_CHILLU_SPACE_FRAGMENT = re.compile(rf"([ർൽൾൺൻ]){_BROKEN_FRAGMENT}")


def fix_malayalam_chillu(masked_output: str) -> str:
    """Malayalam output: write the chillu letters the model split into consonant + virama, and re-join words it
    broke apart. See rule 4 in the module docstring for what is deliberately left alone."""
    text = _WORD_FINAL_RLL.sub(lambda m: _CHILLU[m.group(1)], masked_output)
    text = _SPLIT_NA.sub(_CHILLU["ന"], text)
    return _CHILLU_SPACE_FRAGMENT.sub(lambda m: m.group(1), text)


# ---- 5. Malayalam: "offline" needs a ZWNJ ----------------------------------------------------------------------
ZWNJ = "‌"
_OFFLINE_NO_ZWNJ = re.compile(rf"ഓഫ{VIRAMA} ?(?=ലൈ)")  # ഓഫ് + optional space, right before ലൈ


def fix_malayalam_offline(masked_output: str) -> str:
    """Malayalam output: ഓഫ്ലൈ / ഓഫ് ലൈ -> ഓഫ്‌ലൈ (zero-width non-joiner after the virama)."""
    return _OFFLINE_NO_ZWNJ.sub(f"ഓഫ{VIRAMA}{ZWNJ}", masked_output)


# ---- 6. Malayalam: old-style (ZWJ) chillus -> atomic chillus -------------------------------------------------
ZWJ = "\u200d"
_ATOMIC_CHILLU = {"\u0d23": "\u0d7a", "\u0d28": "\u0d7b", "\u0d30": "\u0d7c", "\u0d32": "\u0d7d",
                  "\u0d33": "\u0d7e", "\u0d15": "\u0d7f"}  # ണ ന ര ല ള ക -> ൺ ൻ ർ ൽ ൾ ൿ
_OLD_NTA = re.compile(f"\u0d28{VIRAMA}{ZWJ}\u0d31")  # ന് + ZWJ + റ (old spelling of nta)
_ZWJ_CHILLU = re.compile(f"([{''.join(_ATOMIC_CHILLU)}]){VIRAMA}{ZWJ}")


def fix_malayalam_zwj_chillu(masked_output: str) -> str:
    """Malayalam output: consonant + virama + ZWJ -> the atomic chillu letter (rule 6 in the module docstring)."""
    text = _OLD_NTA.sub(f"\u0d28{VIRAMA}\u0d31", masked_output)
    return _ZWJ_CHILLU.sub(lambda m: _ATOMIC_CHILLU[m.group(1)], text)


# ---- 7. Detokenise ---------------------------------------------------------------------------------------------
_SPACE_BEFORE_PUNCT = re.compile(r"[ \t]+(?=[.,;:!?।॥)\]%](?!\d))")
_SPACE_AFTER_OPEN = re.compile(r"(?<=[(\[])[ \t]+")
_DOUBLE_SPACE = re.compile(r"[ \t]{2,}")


_TIME_SPACE = re.compile(r"(?<!\d)(\d{1,2}):[ \t]+(\d{2})(?!\d)")  # "4: 30 PM" -> "4:30 PM"
_SPACE_BEFORE_CLITIC = re.compile(r"(?<=\w)[ \t]+(?=(?:'(?:s|re|ve|ll|d|m|t)|n't)\b)")


def detokenize(masked_output: str) -> str:
    """Remove the spaces a tokenised model output has before closing punctuation and after opening brackets, and
    inside English contractions ("What 's" -> "What's", "do n't" -> "don't")."""
    text = _SPACE_BEFORE_CLITIC.sub("", masked_output)
    text = _SPACE_BEFORE_PUNCT.sub("", text)
    text = _TIME_SPACE.sub(r"\1:\2", text)
    text = _SPACE_AFTER_OPEN.sub("", text)
    return _DOUBLE_SPACE.sub(" ", text).strip()


# ---- 8. Question mark --------------------------------------------------------------------------------------------
def fix_question_mark(masked_source: str, masked_output: str) -> str:
    """Keep a question a question: add the '?' the model dropped (rule 8)."""
    if not masked_source.rstrip().endswith("?") or masked_output.rstrip().endswith("?"):
        return masked_output
    return masked_output.rstrip().rstrip(".।").rstrip() + "?"


# ---- 9. Hyphens --------------------------------------------------------------------------------------------------
_SPACED_HYPHEN = re.compile(r"(?<=\S) - (?=\S)")


def fix_hyphens(masked_source: str, masked_output: str) -> str:
    """'उप - कुल' -> 'उप-कुल' unless the source itself uses a spaced dash (rule 9)."""
    if " - " in masked_source or " – " in masked_source:
        return masked_output
    return _SPACED_HYPHEN.sub("-", masked_output)
