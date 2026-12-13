"""Reference-free checks for one translation, used by eval/run_eval.py. Plain functions, no model: unit-tested in
tests/test_eval_metrics.py.

Each function looks at the English source and one system output and answers a yes/no or a count. They measure the
engineering problems LinguaGrid exists to fix (broken placeholders, lost brand names, wrong solar sense), not
general translation quality; chrF against human references covers that (run_eval.py).
"""
from __future__ import annotations

import re
from collections import Counter

from engine import protect

# Words protected as do-not-translate in our glossary, plus IDs/units: they must come back unchanged.
BRANDS = ["SolYield", "Enphase", "SolarEdge", "Fronius", "Sungrow", "Solis", "Growatt", "SMA", "GoodWe", "Sofar",
          "MPPT"]
UNIT_OR_ID = re.compile(r"\b(?:INV-\d+|SY-\d+|E-\d{1,4}|kWh|kWp|kW|MW)\b")

# Wrong-sense words the bare model produced in our probes (tests/test_pipeline.py, evidence/compare_modes.txt):
# crop / botanical "plant", human "generation", "faeces" for soiling, "pipes" for panels, transformer for inverter.
KNOWN_ERRORS = {
    "hi": ["पौधे", "पौधों", "उपज", "पीढ़ी"],
    "ml": ["സസ്യ", "വിളവ്", "തലമുറ"],
    "ta": ["தலைமுறை", "மலம்", "குழாய்"],
    "ar": ["النبات", "نبات", "الجيل", "غلة"],
    "sw": ["mazao", "mimea", "mmea", "kizazi"],
}
INVERTER_AS_TRANSFORMER = {"ar": ["محول", "المحول"], "ta": ["மாற்றி"]}
UNKNOWN_PIECE = "⁇"

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
ZWJ_CHILLU = re.compile("[ണനരലളക]്‍")
TAG = re.compile(r"</?([a-zA-Z][\w-]*)[^>]*>")


def protected_tokens(source: str) -> list[str]:
    """Placeholders, tags, numbers+units, URLs, IDs ... that LinguaGrid would protect (no glossary terms)."""
    return protect.mask(source).tokens


def tokens_kept(source: str, output: str) -> tuple[int, int]:
    """(kept, total), counted per occurrence: a token the source uses n times is kept when the output has it
    exactly n times (a lost or a duplicated token both count as not kept)."""
    want = Counter(protected_tokens(source))
    kept = sum(n for tok, n in want.items() if output.count(tok) == n)
    return kept, sum(want.values())


def brands_kept(source: str, output: str) -> tuple[int, int]:
    """(kept, total) for brand names and ID/unit codes written in Latin letters in the source."""
    names = [b for b in BRANDS if re.search(rf"\b{re.escape(b)}\b", source)]
    names += UNIT_OR_ID.findall(source)
    return sum(re.search(rf"(?<![\w-]){re.escape(n)}(?![\w])", output) is not None for n in names), len(names)


def tags_balanced(source: str, output: str) -> bool:
    """Same multiset of HTML tag names (open + close) and the same number of ** (Markdown bold) markers."""
    src_tags = Counter(m.group(0).split()[0].strip("<>/") + ("/" if m.group(0).startswith("</") else "")
                       for m in TAG.finditer(source))
    out_tags = Counter(m.group(0).split()[0].strip("<>/") + ("/" if m.group(0).startswith("</") else "")
                       for m in TAG.finditer(output))
    return src_tags == out_tags and source.count("**") == output.count("**")


def known_errors(source: str, output: str, lang: str) -> int:
    """How many known wrong-sense words appear (plus ⁇ and inverter-as-transformer when the source says inverter
    and not transformer)."""
    n = sum(output.count(w) for w in KNOWN_ERRORS.get(lang, []))
    if re.search(r"\binverter", source, re.I) and not re.search(r"\btransformer", source, re.I):
        n += sum(output.count(w) for w in INVERTER_AS_TRANSFORMER.get(lang, [])) and 1
    return n + output.count(UNKNOWN_PIECE)


def hindi_full_stop_ok(source: str, output: str) -> bool | None:
    """For Hindi: a source ending in '.' should end in the danda '।' (None when the check does not apply)."""
    s = source.rstrip()
    if not s.endswith(".") or not DEVANAGARI.search(output):
        return None
    return output.rstrip().endswith("।")


def malayalam_atomic_chillus(output: str) -> bool:
    """True when the Malayalam output has no old-style (consonant + virama + ZWJ) chillu."""
    return ZWJ_CHILLU.search(output) is None
