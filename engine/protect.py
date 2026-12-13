"""Hide things the model must not touch behind numbered markers, and put them back afterwards.

Why: the bare model translates placeholder NAMES ({{customer}} -> {{ग्राहक}}), drops {site_name}, and rewrites
"412.5 kWh" (measured, evidence/probe_output.txt). So before translation we replace every placeholder, HTML tag,
number+unit (also "{{percent}}%"), URL, e-mail, ID code, symbol the model cannot write (— ⚠ CO₂, P3) and (from P2)
glossary do-not-translate term with a marker:

    "Hello {{customer}}, your site made 412.5 kWh."  ->  "Hello [0], your site made [1]."   tokens = [..., ...]

Marker style: "[0]" survived NLLB best (82/85 tokens across hi/ml/ta/ar/sw, best of 7 styles tested,
evidence/marker_survival.txt). "ZZ0ZZ" is the alternate used once for a retry (it rescued 3 of 3 failures).

IndicTrans2 (event day, evidence/marker_survival_it2.txt): ZZ0ZZ 81/84, #0 78/84, [0] 68/84, <ID0> 0/84 - so a
backend can choose its own order with a `marker_styles` attribute (IndicTrans2: ("zz", "hash")); the default is
("bracket", "zz"). Masks are always stored in canonical "[N]" form and rewritten with with_style() for the model.

Reading markers back is forgiving: "[ 0 ]", localized digits ("[൦]", "[٠]") and "zz0zz" are all accepted.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

# Each pattern finds one kind of thing to protect. Order does not matter: overlaps are resolved by position/length.
PROTECT_PATTERNS: dict[str, re.Pattern] = {
    "html_tag": re.compile(r"</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>|<!--.*?-->", re.S),
    "placeholder": re.compile(
        r"\{\{\s*[^{}\s][^{}]*?\s*\}\}"          # {{customer}}  {{ site.name }}
        r"|\{[A-Za-z_][\w.]*\}"                  # {site_name}
        r"|\$\{[A-Za-z_][\w.]*\}"                # ${count}
        r"|\$t\([^()]*\)"                         # i18next nesting $t(key)
        r"|%(?:\(\w+\))?\d*\$?[sdif]"            # %s  %d  %(name)s  %1$s
        r"|\[\d+\]|ZZ\d+ZZ"),                    # text that already looks like one of our markers
    "url": re.compile(r"\b(?:https?://|www\.)[^\s<>\"']*[^\s<>\"'.,;:!?)\]]"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    # (a trailing comma is punctuation, not part of the amount: "₹2,450, due ..." -> "₹2,450")
    "money": re.compile(r"(?:[₹$€£]\s?(?:\d(?:[\d,]*\d)?(?:\.\d+)?|\{\{[^{}]+\}\})"     # ₹1,250  ₹{{amount}}
                        r"|\b(?:Rs\.?|INR|KSh|Ksh|AED|USD)\s?\d(?:[\d,]*\d)?(?:\.\d+)?)(?:/-)?"),  # ₹2,450/-
    # a number OR a placeholder together with its unit: 412.5 kWh, 8%, {{percent}}%, {{size}} MB
    # (P3: with only the placeholder hidden, ml wrote the word "percent" instead of "%")
    "number_unit": re.compile(
        r"(?:(?<![\w.])[-−+]?\d+(?:[.,]\d+)*|\{\{[^{}]+\}\}|\{[A-Za-z_][\w.]*\})"
        r"\s?(?:kWh|MWh|GWh|kWp|MWp|kVA|kW|MW|Wp|W|V|A|Hz|°C|°F|°|%|KB|MB|GB|MΩ|kΩ|Ω)(?![\w])"),
    # characters the model cannot write (it outputs " ⁇ ": — – ⚠ ...) or silently changes (CO₂ -> CO2), P3
    "symbol": re.compile(r"[A-Za-z]*[⁰-₟²³¹]+[A-Za-z0-9]*"   # CO₂  m²
                         r"|[—–™☀-➿\U0001F300-\U0001FAFF]"),
    "code": re.compile(r"\b[A-Z][A-Z0-9]{0,5}(?:-[A-Z0-9]{1,6})*-\d+[A-Z]?\b"),  # INV-02, E-21, DEMO-PV-1001
    "time": re.compile(r"\b\d{1,2}:\d{2}(?:\s?(?:[AaPp][Mm]\b|[AaPp]\.[Mm]\.))?"     # 11:40, 11:40 AM, 11:40 a.m.
                       r"|\b\d{1,2}\.\d{2}\s?(?:[AaPp][Mm]\b|[AaPp]\.[Mm]\.)"),     # 10.30 am (round 2b: "10. 30")
    "date": re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}-\d{1,2}-\d{4}\b"),  # 2026-12-05, 05-02-2027 (round 2:
    #                                                           en -> hi wrote "05-02-2027′" for "05-02-2027,")
    "slash_date": re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),       # 15/01/2027 (13 Dec: ml/hi -> en wrote "2022.pdf")
    # a day + month NAME with no year ("1 February", "March 3"): unprotected, ml wrote the day as a word
    # ("ഫെബ്രുവരി ഒന്നിന്", 13 Dec stress set). engine/api.localize_dates writes it the target language's way.
    "day_month": re.compile(r"\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|"
                            r"November|December)\b(?! \d{4})|\b(?:January|February|March|April|May|June|July|"
                            r"August|September|October|November|December) \d{1,2}\b(?!,? \d{4})(?![\d:])"),
    "degree": re.compile(r"(?<![\w.])[-−+]?\d+(?:\.\d+)?\s?(?:°C|°F|°|MΩ|kΩ|Ω)"),   # 45 °C (ml/hi -> en wrote "45 ° C")
    # round 2 (13 Dec): "+91 98470 12345" came back as "+ 91 98470 12345" (ml/hi -> en); "12°" became "12′" and
    # "2.4 MΩ" became "2.4 എം." (en -> ml) - so phone numbers, degrees and ohms are hidden too
    "phone": re.compile(r"(?<![\w+])\+\d{1,3}(?:[\s-]?\d){6,14}\b"),
    # a CamelCase brand ("SolYield", "WhatsApp") stays in Latin script: en -> ml wrote സോൾഇൽഡ്, en -> hi "SolYild"
    "brand": re.compile(r"\b[A-Z][a-z]+[A-Z][a-z]+[A-Za-z]*\b"),
    # Indic -> English only (en -> xx already hides dashes as "symbol"): a spaced em/en dash came back as a glued
    # hyphen ("₹1,23,456.50-payable", "The visit-which is on Monday-has", dash probe 13 Dec)
    "dash": re.compile(r"(?<=\s)[—–](?=\s)"),
}

# Indic -> English: the model copies plain numbers, percentages and times from an Indic sentence correctly, so only
# the values it measurably mangled are hidden (13 Dec stress set: E-21 -> E21, 15/01/2027 -> "15 / 01 / 2022.pdf",
# "₹640" -> "640", "45 °C" -> "45 ° C"). Everything else stays visible to the model, as before.
XX_EN_KINDS = ("placeholder", "url", "email", "money", "code", "date", "slash_date", "degree", "phone", "dash")


def en_kinds(tgt: str) -> tuple[str, ...] | bool:
    """The built-in kinds hidden for English -> tgt. Hindi keeps day-month dates visible: Hindi kept the digits anyway
    and, with the date hidden, wrote "3 मार्च पर" instead of "3 मार्च को" (13 Dec)."""
    return tuple(k for k in PROTECT_PATTERNS if k != "day_month") if tgt == "hi" else True

# Digits the model sometimes writes inside markers, mapped back to 0-9 (Devanagari, Arabic-Indic, Persian,
# Malayalam, Tamil). Cheap defence; it was not needed in testing.
_LOCAL_DIGITS = "०१२३४५६७८९" "٠١٢٣٤٥٦٧٨٩" "۰۱۲۳۴۵۶۷۸۹" "൦൧൨൩൪൫൬൭൮൯" "௦௧௨௩௪௫௬௭௮௯"
DIGIT_MAP = str.maketrans(_LOCAL_DIGITS, "0123456789" * 5)
_D = "0-9" + _LOCAL_DIGITS

STYLES = {"bracket": "[{}]", "zz": "ZZ{}ZZ", "hash": "#{}"}
_READ = {
    "bracket": re.compile(rf"\[\s*([{_D}]+)\s*\]"),
    "zz": re.compile(rf"[Zz]{{2,}}\s*([{_D}]+)\s*[Zz]{{2,}}"),  # IndicTrans2 sometimes writes ZZ0ZZZ
    "hash": re.compile(rf"#\s*([{_D}]+)(?![{_D}])"),
}
_CANONICAL = re.compile(r"\[(\d+)\]")


@dataclass
class Masked:
    text: str                                       # source with markers in canonical "[N]" form
    tokens: list[str] = field(default_factory=list)  # tokens[N] is what marker [N] stands for


def protected_spans(text: str, dnt_patterns: tuple[re.Pattern, ...] | list[re.Pattern] = (),
                    builtin: bool = True, kinds: tuple[str, ...] | None = None) -> list[list[int]]:
    """Find the [start, end] spans to protect, left to right, without overlaps.

    Where two matches overlap, the one that starts first wins, then the longer one. Spans that touch
    ("<b>{{name}}</b>") are merged into one, because every extra marker is another chance for the model to drop one.
    """
    spans: list[tuple[int, int]] = []
    builtins = [p for k, p in PROTECT_PATTERNS.items() if kinds is None or k in kinds] if builtin else []
    for pattern in [*builtins, *dnt_patterns]:
        spans.extend(m.span() for m in pattern.finditer(text) if m.end() > m.start())
    spans.sort(key=lambda s: (s[0], -(s[1] - s[0])))
    chosen: list[list[int]] = []
    for start, end in spans:
        if chosen and start < chosen[-1][1]:
            continue  # overlaps an earlier, longer match
        if chosen and start == chosen[-1][1]:
            chosen[-1][1] = end  # touching: merge
        else:
            chosen.append([start, end])
    return chosen


def mask(text: str, dnt_patterns: tuple[re.Pattern, ...] | list[re.Pattern] = (), builtin: bool = True,
         kinds: tuple[str, ...] | None = None) -> Masked:
    """Replace protected spans with [0], [1], ... from left to right.

    dnt_patterns: extra regexes for do-not-translate terms (from the glossary).
    builtin=False: only dnt_patterns, not the built-in placeholders/numbers/IDs.
    kinds: only these built-in patterns (Indic -> English uses XX_EN_KINDS, see pipeline).
    """
    out, tokens, cursor = [], [], 0
    for start, end in protected_spans(text, dnt_patterns, builtin, kinds):
        out.append(text[cursor:start])
        out.append(f"[{len(tokens)}]")
        tokens.append(text[start:end])
        cursor = end
    out.append(text[cursor:])
    return Masked("".join(out), tokens)


def with_style(masked_text: str, style: str) -> str:
    """Rewrite canonical [N] markers in another style, e.g. "ZZ0ZZ" for the retry, for the model's input.

    A marker glued to a comma, semicolon or colon gets a space before that mark ("Dear ZZ0ZZ , we ..."): glued, the
    model wrote a stray "®" or "′" in its place and dropped the comma (measured 13 Dec, "Dear {{customerName}}," in
    the service_renewal kit template, ml and hi). postfix.fix_tag_spacing glues the mark back afterwards."""
    template = STYLES[style]
    spaced = re.sub(r"(\[\d+\])(?=[,;:])", r"\1 ", masked_text)
    return _CANONICAL.sub(lambda m: template.format(m.group(1)), spaced)


def canonicalize(model_output: str, style: str) -> tuple[str, Counter]:
    """Find the markers the model wrote (any spacing, local digits), rewrite them as "[N]", and count each N."""
    counts: Counter = Counter()

    def fix(m: re.Match) -> str:
        n = int(m.group(1).translate(DIGIT_MAP))
        counts[n] += 1
        return f"[{n}]"

    return _READ[style].sub(fix, model_output), counts


def restore(canonical_text: str, tokens: list[str]) -> str:
    """Put the original tokens back in one pass. A marker that appears twice is restored only once (validation
    reports the duplicate). A marker number we never issued is left visible so validation can flag it."""
    seen: set[int] = set()

    def put_back(m: re.Match) -> str:
        n = int(m.group(1))
        if n >= len(tokens):
            return m.group(0)
        if n in seen:
            return ""
        seen.add(n)
        return tokens[n]

    return _CANONICAL.sub(put_back, canonical_text)


def split_around_markers(masked_text: str) -> list[str]:
    """'Call [0] if it shows [1].' -> ['Call ', '[0]', ' if it shows ', '[1]', '.'] (odd items are markers)."""
    return re.split(r"(\[\d+\])", masked_text)


def mask_like(translation: str, tokens: list[str]) -> str | None:
    """Mask a person's translation with the SAME markers as its source: tokens[N] -> "[N]".

    Used to turn a human correction into a pattern (translation memory pattern tier):
    source "Generated [0] today." + translation "आज 412.5 kWh उत्पन्न हुआ।" -> "आज [0] उत्पन्न हुआ।".
    Returns None when it cannot be done safely: no tokens, a token that is repeated in the source (which "</b>" is
    which?), or a token that is missing from / repeated in the translation. Longest token first, one pass, so
    "412.5" can never match inside "412.5 kWh".
    """
    if not tokens or len(set(tokens)) != len(tokens):
        return None
    index = {tok: n for n, tok in enumerate(tokens)}
    found: Counter = Counter()

    def to_marker(m: re.Match) -> str:
        found[m.group(0)] += 1
        return f"[{index[m.group(0)]}]"

    pattern = re.compile("|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True)))
    masked = pattern.sub(to_marker, translation)
    return masked if all(found[t] == 1 for t in tokens) else None
