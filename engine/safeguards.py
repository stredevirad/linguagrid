"""Critical-information safeguards: compare a source sentence with its translation and flag anything lost or altered.

check(source, output, src, tgt, plan) -> list of warnings, each
    {type, severity: "error" | "warning" | "info", message, value, found}
The UI shows every warning next to its sentence with two actions: edit the translation, or "use source text for this
sentence" (an explicit, visible fallback). Nothing is ever fixed or replaced silently.

What is checked (rules are deterministic, so a judge can predict them):
  numbers      every number in the source (with its sign and decimals: -2.5, 125.4, 039, 12,500) must appear in the
               output with the same value; a lost minus sign is its own error ("sign_changed")
  units        kW, kWh, kWp, MW, MWh, V, A, Hz, %, ₹, INR ... in the source must be in the output
  ids          alarm codes and IDs (INV-03, E-21, DEMO-PV-1001, codes with digits) must be in the output unchanged
  protected    the request's protectedTerms must be in the output unchanged
  terms        (info only) a glossary.json term of the request's domain whose preferred translation is not used
  symbols      a ®, © or ™ in the output that the source does not have (a model quirk next to placeholders)
  dates        ISO dates/times are numbers (checked above); an English month name needs the month in the output
  negation     a prohibition in the source (not, no, never, don't...) needs a negation cue in the output (ml അരുത്,
               ഇല്ല..., hi नहीं, मत, न..., ta வேண்டாம், இல்லை...); cue lists are in the pack's domains.json
  conditional  if / unless / until need a matching cue in the output (ml എങ്കിൽ/വരെ, hi अगर/तक, ta என்றால்/வரை)
  direction    increase/decrease, import/export, charge/discharge: the output must carry the same direction's cue and
               not only the opposite one (a flip is an error; no cue at all is a note)
For xx -> en the same checks run the other way: values must survive into the English, and Indic cues in the source
must be matched by English words in the output.
"""
from __future__ import annotations

import re
from collections import Counter

from engine import protect

_NATIVE = str.maketrans("०१२३४५६७८९൦൧൨൩൪൫൬൭൮൯௦௧௨௩௪௫௬௭௮௯", "0123456789" * 3)
_NUMBER = re.compile(r"(?<![\w.])([-−+]?)(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d])")
_UNITS = ["MWh", "kWh", "GWh", "kWp", "MWp", "kVA", "kW", "MW", "Wp", "Hz", "°C", "°F", "MΩ", "kΩ", "%", "₹", "INR",
          "Rs", "KSh", "V", "A", "W", "Ω", "°"]
_UNIT_RE = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(u) for u in _UNITS) + r")(?![A-Za-z])")
_ID = re.compile(r"\b(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z0-9]+(?:-[A-Z0-9]+)+\b|\b0\d+\b")
_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]

# other spellings of the month names that the app itself writes (Babel, engine/api.localize_dates): ml മേയ് = മെയ്
_LOCAL_MONTHS = {4: ("മേയ്",)}

EN_NEGATION = (r"\b(?:\w+n't|\w+n’t|not|no|never|don't|doesn't|didn't|cannot|can't|won't|mustn't|shouldn't|without|nor|"
               r"neither|none|dont|doesnt|didnt|isnt|wasnt|arent|shouldnt|mustnt|havent|hasnt)\b")
# (no "cant" / "wont": "cant" is the tilt angle of a panel and "wont" a word - precision first)
EN_CONDITIONAL = {"if": r"\bif\b", "unless": r"\bunless\b", "until": r"\buntil\b|\btill\b"}
EN_DIRECTION = {
    "increase": r"\b(?:increas\w*|rise|rose|risen|rising|higher|more|up|grew|grow\w*|gain\w*)\b",
    "decrease": r"\b(?:decreas\w*|drop\w*|fall|fell|fallen|falling|lower|less|down|reduc\w*|declin\w*|loss)\b",
    "export": r"\bexport\w*\b|\bsupplied to the grid\b|\bfed into the grid\b",
    "import": r"\bimport\w*\b|\b(?:drawn|received) from the grid\b",
    "charge": r"\bcharg(?:e|ed|ing)\b",
    "discharge": r"\bdischarg\w*\b",
}
OPPOSITE = {"increase": "decrease", "decrease": "increase", "export": "import", "import": "export",
            "charge": "discharge", "discharge": "charge"}


def _num(sign: str, digits: str) -> str:
    value = digits.replace(",", "")
    return ("-" if sign in "-−" and sign else "") + value


def numbers(text: str) -> Counter:
    """Numbers with sign: '-2.5 kW and 12,500 and 039' -> {'-2.5', '12500', '039'}."""
    return Counter(_num(m.group(1), m.group(2)) for m in _NUMBER.finditer(text.translate(_NATIVE)))


def _w(type_: str, severity: str, message: str, value=None, found=None) -> dict:
    return {"type": type_, "severity": severity, "message": message, "value": value, "found": found}


_WORD_SPLIT = re.compile(r"[\s.,;:!?।॥()\[\]\"'“”‘’]+")


def _cue_in(text: str, cues) -> bool:
    """Does the text contain one of the cues? Cue syntax (pack domains.json):
    "-x" a word ends with x (Malayalam/Tamil suffixes: പുനരാരംഭിക്കരുത് ends with -രുത്), "x-" a word starts with x, "!w" the word w never counts,
    "a b" (with a space) the phrase appears, anything else = a whole word (so Hindi न does not match उत्पादन)."""
    words = [w for w in _WORD_SPLIT.split(text) if w]
    excluded = {c[1:] for c in cues or [] if c.startswith("!")}  # "!word": never counts (ml അല്ലെങ്കിൽ = "or")
    words = [w for w in words if w not in excluded]
    for c in cues or []:
        if not c or c.startswith("!"):
            continue
        if " " in c.strip():
            if c.strip() in text:
                return True
        elif c.startswith("-") and len(c) > 1:
            if any(w.endswith(c[1:]) for w in words):
                return True
        elif c.endswith("-") and len(c) > 1:
            if any(w.startswith(c[:-1]) for w in words):
                return True
        elif c in words:
            return True
    return False


def _has_any(text: str, stems) -> bool:
    """Direction stems are matched anywhere (വർദ്ധ in വർദ്ധിച്ചു, बढ़ in बढ़ा)."""
    return any(s and s in text for s in stems or [])


def check(source: str, output: str, src: str, tgt: str, plan=None) -> list[dict]:
    """Compare one source sentence with its translation; see the module docstring."""
    warnings: list[dict] = []
    if not output.strip():
        return [_w("empty_output", "error", "The translation is empty.")]
    out_norm = output.translate(_NATIVE)
    cues = (plan.cues if plan is not None else {}) or {}

    # numbers and signs
    src_nums, out_nums = numbers(source), numbers(out_norm)
    for value, n in src_nums.items():
        if out_nums[value] >= n:
            continue
        flipped = value.lstrip("-") if value.startswith("-") else "-" + value
        if out_nums[flipped]:
            warnings.append(_w("sign_changed", "error", f"The sign of {value} changed in the translation.",
                               value, flipped))
        else:
            warnings.append(_w("number_missing", "error", f"The number {value} is missing or altered.", value))
    for value in out_nums:
        if value not in src_nums and value.lstrip("-") not in {v.lstrip("-") for v in src_nums}:
            warnings.append(_w("number_added", "warning", f"The translation has a number ({value}) that is not in "
                                                         f"the source.", value))

    # units, IDs, protected terms - exact strings
    for unit in sorted(set(_UNIT_RE.findall(source))):
        if unit in ("A", "V", "W") and not re.search(rf"\d\s?{unit}\b", source):
            continue  # a lone capital letter is a word ("A technician"), not a unit
        if not _UNIT_RE.search(output) or unit not in _UNIT_RE.findall(output):
            warnings.append(_w("unit_missing", "error", f"The unit {unit} is missing or was translated.", unit))
    for ident in sorted(set(_ID.findall(source))):
        if ident not in output:
            warnings.append(_w("id_altered", "error", f"The ID/code {ident} is missing or altered.", ident))
    # e-mail addresses and URLs must come back character for character (round 2: an e-mail was cut in two)
    for addr in sorted({m.group(0) for k in ("email", "url") for m in protect.PROTECT_PATTERNS[k].finditer(source)}):
        if addr not in output:
            warnings.append(_w("id_altered", "error", f"The address {addr} is missing or altered.", addr))
    for term in (plan.protected_terms if plan is not None else []):
        if term in source and term not in output:
            warnings.append(_w("protected_missing", "error", f"The protected term '{term}' is missing or altered.",
                               term))

    # symbols the model sometimes invents next to a value ("Dear {{customerName}}®"): flag any the source lacks
    for sym in sorted({c for c in output if c in "®©™"} - set(source)):
        warnings.append(_w("symbol_added", "warning", f"The translation has a symbol ({sym}) that is not in the "
                                                      f"source.", sym))

    domain = getattr(plan, "domain", None)
    if src == "en":
        warnings += _check_en_to_xx(source, output, cues, domain)
        warnings += check_terms(source, output, tgt, getattr(plan, "terms", None) or [], domain)
    else:
        warnings += _check_xx_to_en(source, output, cues)
    return warnings


# "Plant No. 5", "No.12": a number, not "no" - the dot is required ("no 5 kW inverters in stock" IS a negation)
_NUMBER_ABBR = re.compile(r"\bnos?\.\s*(?=\d)", re.I)


def _check_en_to_xx(source: str, output: str, cues: dict, domain: str | None = None) -> list[dict]:
    out = []
    low = _NUMBER_ABBR.sub(" ", source.lower().replace("’", "'"))
    if re.search(EN_NEGATION, low) and cues.get("negation") and not _cue_in(output, cues["negation"]):
        out.append(_w("negation_lost", "error", "The source contains a negation/prohibition, but no negation was "
                                                "found in the translation.", re.search(EN_NEGATION, low).group(0)))
    for kind, pattern in EN_CONDITIONAL.items():
        if re.search(pattern, low) and (cues.get("conditional") or {}).get(kind) \
                and not _cue_in(output, cues["conditional"][kind]):
            out.append(_w("conditional_lost", "error", f"The source has a condition ('{kind}') that was not found "
                                                       f"in the translation.", kind))
    direction = cues.get("direction") or {}
    for kind, pattern in EN_DIRECTION.items():
        if not re.search(pattern, low) or kind not in direction:
            continue
        if kind in ("charge", "discharge") and not (domain in ("battery_management", "solar")
                                                    or re.search(EN_DIRECTION["discharge"], low)):
            continue  # "charge" is a fee in billing/general text: no energy-flow direction to check
        if kind == "charge" and re.search(EN_DIRECTION["discharge"], low):
            continue
        same = _has_any(output, direction[kind])
        opposite = _has_any(output, direction.get(OPPOSITE[kind]))
        if not same and opposite:
            out.append(_w("direction_flipped", "error", f"'{kind}' in the source, but the translation reads as "
                                                        f"'{OPPOSITE[kind]}'.", kind, OPPOSITE[kind]))
        elif not same:
            out.append(_w("direction_unverified", "info", f"Could not confirm the direction '{kind}' in the "
                                                          f"translation; please check it.", kind))
    months = cues.get("months") or []
    plain = output.replace("\u093c", "")  # Hindi nukta: फ़रवरी (Babel) = फरवरी (pack cue)
    for i, name in enumerate(_MONTHS):
        cap = name.capitalize()
        # capitalised month names only; "May" only next to a day number, so the verb "may" is never a month
        pattern = r"\bMay\b(?=\s\d)|\d\s+May\b" if name == "may" else rf"\b{cap}\b"
        if not re.search(pattern, source) or len(months) != 12 or cap in output:
            continue
        names = {months[i], *_LOCAL_MONTHS.get(i, ())}
        # case endings change the last letter: ml chillu നവംബർ -> നവംബറിലെ, a final virama ta டிசம்பர் -> டிசம்பரில்
        stems = {n[:-1] for n in names if n and n[-1] in "ർൽൻൺൾ\u0bcd\u0d4d\u094d"}
        if not any(n.replace("\u093c", "") in plain for n in names | stems):
            out.append(_w("date_altered", "error", f"The month '{cap}' was not found in the translation.", cap))
    return out


def check_terms(source: str, output: str, tgt: str, terms: list[dict], domain: str | None) -> list[dict]:
    """Terminology note: a glossary.json term of the request's domain is in the English source, but no word of its
    preferred translation is in the output. Only an "info" note (Malayalam/Hindi inflect nouns, so the term is never
    forced into the sentence); terms copied exactly (preserveExact) are checked as protected values instead."""
    out = []
    if not domain or domain == "general":
        return out
    for t in terms:
        pref = (t.get("preferredTranslations") or {}).get(tgt)
        if not pref or t.get("preserveExact") or domain not in (t.get("domains") or []):
            continue
        if not re.search(rf"\b{re.escape(t['term'])}\b", source, re.I):
            continue
        stems = [w[:max(3, int(len(w) * 0.6))] for w in re.findall(r"[^\s()\[\],.]+", pref) if len(w) >= 3]
        if stems and not any(st in output for st in stems):
            out.append(_w("term_not_used", "info", f"Glossary: '{t['term']}' is usually '{pref}' (Packs tab, "
                                                   f"glossary.json); check the wording.", t["term"], pref))
    return out


def _check_xx_to_en(source: str, output: str, cues: dict) -> list[dict]:
    out = []
    low = _NUMBER_ABBR.sub(" ", output.lower().replace("’", "'"))
    if _cue_in(source, cues.get("negation")) and not re.search(EN_NEGATION, low):
        out.append(_w("negation_lost", "error", "The source contains a negation/prohibition, but the English has "
                                                "none.", None))
    for kind, words in (cues.get("conditional") or {}).items():
        if kind == "if" and _cue_in(source, words) and not re.search(r"\b(?:if|when|whenever|unless|in case|once)\b",
                                                                      low):
            out.append(_w("conditional_lost", "warning", "The source has a condition ('if'), but the English has no "
                                                         "'if'/'when'.", kind))
        # വരെ / तक also mean "up to", "so far" and a duration ("12 मिनट तक" = for 12 minutes, "80% വരെ" = to 80%),
        # so any of those English renderings is accepted (13 Dec stress set: 5 false alarms before)
        if kind == "until" and _cue_in(source, words) and not re.search(
                EN_CONDITIONAL["until"] + r"|\bbefore\b|\bup to\b|\bby\b|\bunless\b|\byet\b|\bto\b|\bfor\b"
                r"|\bthrough\b|\bwithin\b|\bso far\b", low):
            out.append(_w("conditional_lost", "warning", "The source has 'until' (വരെ/तक/வரை), but the English "
                                                         "has no 'until'/'before'.", kind))
    direction = cues.get("direction") or {}
    for kind, words in direction.items():
        if _has_any(source, words) and not _has_any(source, direction.get(OPPOSITE[kind])):
            if not re.search(EN_DIRECTION[kind], low) and re.search(EN_DIRECTION[OPPOSITE[kind]], low):
                out.append(_w("direction_flipped", "error", f"The source says '{kind}', the English reads as "
                                                            f"'{OPPOSITE[kind]}'.", kind, OPPOSITE[kind]))
    return out


def protected_tokens(text: str) -> list[str]:
    """The values engine/protect.py would hide in this text (used by the UI to highlight them)."""
    return protect.mask(text).tokens
