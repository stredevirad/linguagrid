"""Input clean-up before a sentence goes to the model (unseen-text round 2, 13 Dec 2026).

Two things the model measurably misreads, both rewritten WITHOUT changing the meaning:

1. Native digits in an Indic source (Devanagari ०-९, Malayalam ൦-൯, Tamil ௦-௯). The model mangles them:
   "SOC ६४%" became "SOC 0%", "+९१ ९८४७०" became "+ n1", a whole date became "Saturday" (hidden_like_2, hi -> en).
   They are the same numbers as 0-9, so they are written as 0-9 for the model. The safeguards already read both.

2. An English sentence in ALL CAPITALS. The model reads capitals as names or acronyms: "DO NOT TOUCH THE INVERTER
   WHILE IT IS RUNNING" gave Hindi "investor" (निवेशक) and "PAYMENT RECEIVED" gave Malayalam "reward". The sentence
   is put in sentence case for the model; acronyms, IDs and units keep their spelling (KEEP_UPPER, anything with a
   digit, the user's protected terms).

3. SMS shorthand in English ("pls", "amt", "dont"): the model copied "pls" and "amt" untranslated into Malayalam and
   Hindi, and "dont" (no apostrophe) is a negation the safeguards must see. Only unambiguous lower-case forms are
   expanded (SMS_WORDS); "u", "ur", "cant" (a panel's tilt angle) and "wont" are left alone.

The safeguards always compare the translation with the ORIGINAL sentence, not with this rewritten one.
"""
from __future__ import annotations

import re

_NATIVE_DIGITS = str.maketrans("०१२३४५६७८९൦൧൨൩൪൫൬൭൮൯௦௧௨௩௪௫௬௭௮௯", "0123456789" * 3)

# acronyms that stay in capitals inside a sentence-cased line (solar, billing and everyday Indian usage)
KEEP_UPPER = {
    "AC", "DC", "PV", "SOC", "SOH", "MPPT", "ID", "OTP", "GST", "UPI", "SMS", "KYC", "PIN", "ATM", "EV", "LED", "USB",
    "GPS", "AMC", "IST", "OK", "PDF", "URL", "FAQ", "BESS", "DG", "UPS", "MCB", "RCCB", "ELCB", "SPD",
    "ACDB", "DCDB", "LT", "HT", "NOC", "EMI", "PAN", "IFSC", "NEFT", "RTGS", "IMPS", "TDS", "HSN", "CGST", "SGST",
    "IGST", "PR", "CUF", "QR", "KSEB", "ANERT", "MNRE", "O&M", "SR", "INV", "IP", "NA", "N/A", "I"}
# units written in capitals by a shouting sentence, back to their real spelling
UNIT_CASE = {"KWH": "kWh", "MWH": "MWh", "GWH": "GWh", "KWP": "kWp", "MWP": "MWp", "KVA": "kVA", "KW": "kW",
             "MW": "MW", "WP": "Wp", "HZ": "Hz", "KG": "kg", "KM": "km", "HRS": "hrs", "MIN": "min"}
_WORD = re.compile(r"[A-Za-z][A-Za-z&/]*")
SMS_WORDS = {"pls": "please", "plz": "please", "thx": "thanks", "thnx": "thanks", "amt": "amount", "msg": "message",
             "asap": "as soon as possible", "tmrw": "tomorrow", "tmr": "tomorrow", "yday": "yesterday",
             "b4": "before", "govt": "government", "dont": "don't", "doesnt": "doesn't",
             "didnt": "didn't", "isnt": "isn't", "wasnt": "wasn't", "arent": "aren't", "shouldnt": "shouldn't",
             "wouldnt": "wouldn't", "couldnt": "couldn't", "havent": "haven't", "hasnt": "hasn't", "im": "I'm",
             "ive": "I've"}
_SMS = re.compile(r"\b(" + "|".join(sorted(SMS_WORDS, key=len, reverse=True)) + r")\b")


def expand_sms(sentence: str) -> str:
    """'dont restart pls' -> "don't restart please" (lower-case shorthand only; 'PLS' in capitals is left).
    Never inside a placeholder, tag, URL or e-mail ({{amt}}, https://x.in/pls stay as they are)."""
    from engine import protect
    hidden = protect.protected_spans(sentence)
    return _SMS.sub(lambda m: m.group(0) if any(a <= m.start() < b for a, b in hidden) else SMS_WORDS[m.group(1)],
                    sentence)


def native_digits(text: str) -> str:
    """'६४%' -> '64%' (Devanagari, Malayalam and Tamil digits to 0-9)."""
    return text.translate(_NATIVE_DIGITS)


def is_shouting(sentence: str) -> bool:
    """True for an ALL-CAPS sentence: at least 3 words of 2+ letters, and every such word in capitals, apart from
    the acronyms we keep anyway (so "Check the SOC" and "INV-03 OK" are not shouting)."""
    words = [w for w in _WORD.findall(sentence) if len(w) >= 2]
    plain = [w for w in words if w.upper() not in KEEP_UPPER and w.upper() not in UNIT_CASE]
    return len(words) >= 3 and len(plain) >= 2 and all(w.isupper() for w in words)


def sentence_case(sentence: str, protected=()) -> str:
    """'DO NOT TOUCH THE INVERTER.' -> 'Do not touch the inverter.'; 'BATTERY SOC 64 KWH' -> 'Battery SOC 64 kWh'.
    Tokens with a digit (INV-03, E-21) and protected terms (matched without case) keep their spelling."""
    keep = {p.upper(): p for p in protected or [] if p}
    # placeholders ({{SITE_ID}}), tags, URLs, e-mails, codes ... are never re-cased: the names must match exactly
    from engine import protect
    hidden = protect.protected_spans(sentence)
    first = True

    def fix(m: re.Match) -> str:
        nonlocal first
        w, up = m.group(0), m.group(0).upper()
        start, end = m.start(), m.end()
        if any(a <= start < b for a, b in hidden):
            return w  # (does not count as the sentence's first word)
        glued_digit = (start > 0 and (sentence[start - 1].isdigit() or sentence[start - 1] in "°-")) or \
            (end < len(sentence) and sentence[end:end + 1].isdigit())
        after_number = up in ("AM", "PM") and re.search(r"\d\s?$", sentence[:start]) is not None
        if re.search(r"[.!?]\s+$", sentence[:start]):
            first = True  # a new sentence inside the same line
        if up in keep:
            new = keep[up]
        elif up in UNIT_CASE:
            new = UNIT_CASE[up]
        elif up in KEEP_UPPER or glued_digit or after_number:
            new = w
        else:
            new = w.lower()
        if first and new and new[0].islower():
            new = new[0].upper() + new[1:]
        first = False
        return new

    return _WORD.sub(fix, sentence) if is_shouting(sentence) else sentence


def prepare(sentence: str, src: str, protected=()) -> str:
    """The clean-ups above, for one source sentence before context and protection."""
    if src == "en":
        return expand_sms(sentence_case(sentence, protected))
    return native_digits(sentence)
