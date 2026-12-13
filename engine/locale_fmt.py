"""Numbers, money and dates written the way each language's readers expect (Babel + one rule of our own).

| lang | locale | grouping | default currency | notes |
|---|---|---|---|---|
| en hi ml ta | en_IN hi_IN ml_IN ta_IN | Indian: 12,34,56,789 (lakh/crore) | INR ₹ | grouping is OUR code, see below |
| ar | ar_AE | 1,234,567 | AED | right to left; Latin digits by default, Arabic-Indic (١٢٣) as a setting |
| sw | sw_KE | 1,234,567 | KES, written "KSh" | Babel writes "Ksh"; Kenyans (and the Central Bank) write KSh |

Why our own Indian grouping: Babel 2.19 groups plain numbers in lakhs for all four Indian locales, but its currency
pattern does it only for en_IN and hi_IN. ml_IN gives "₹125,000.00" and ta_IN "₹ 125,000.00" (measured in P0).
So for en/hi/ml/ta we group the digits ourselves: the last three, then pairs (1,25,000 · 12,34,56,789), and write
money as "₹1,25,000" - the same in all four languages, which is how Indian invoices look.

Money shows paise/cents only when there are some: ₹1,25,000 and ₹1,25,000.50 (after rounding to 2 places, so
125000.004 is ₹1,25,000). Negative: -₹1,25,000.50. kWh and % are not added here: the template keeps its unit
("{{energy_kwh}} kWh", "{{performance_pct}}%"); we only write the number.
"""
from __future__ import annotations

import copy
from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from babel import Locale
from babel.dates import format_date as babel_format_date
from babel.numbers import get_currency_symbol

from engine import langs

LOCALES = {"en": "en_IN", "hi": "hi_IN", "ml": "ml_IN", "ta": "ta_IN", "ar": "ar_AE", "sw": "sw_KE"}
INDIAN = {"en", "hi", "ml", "ta"}
DEFAULT_CURRENCY = {"en": "INR", "hi": "INR", "ml": "INR", "ta": "INR", "ar": "AED", "sw": "KES"}
SYMBOL_OVERRIDES = {"KES": "KSh"}
VALUE_TYPES = ("text", "number", "money", "date", "kwh", "percent")

_LATIN_DIGITS = "0123456789"
_ARABIC_INDIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
_TO_ARABIC = str.maketrans(_LATIN_DIGITS, _ARABIC_INDIC_DIGITS)
_TO_LATIN = str.maketrans(_ARABIC_INDIC_DIGITS, _LATIN_DIGITS)


def locale_of(lang: str) -> str:
    """'ml' -> 'ml_IN'."""
    langs.get(lang)  # clear error for an unsupported code
    return LOCALES[lang]


def direction(lang: str) -> str:
    """'rtl' for Arabic, else 'ltr'."""
    return "rtl" if langs.is_rtl(lang) else "ltr"


def to_decimal(value) -> Decimal:
    """A number from int / float / Decimal / string ("1,25,000.50" is fine). Floats go through str() so 0.1 stays 0.1."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError(f"not a number: {value!r}")
    text = str(value).strip().replace(",", "").replace("_", "")
    try:
        return Decimal(text)
    except InvalidOperation:
        raise ValueError(f"not a number: {value!r}") from None


def indian_group(digits: str) -> str:
    """Group a string of digits the Indian way: '125000' -> '1,25,000', '123456789' -> '12,34,56,789'."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    pairs = []
    while len(head) > 2:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([head, *pairs, tail])


def _indian(d: Decimal, places: int) -> str:
    """Write an already-rounded Decimal with Indian grouping and exactly `places` decimals (no sign)."""
    text = f"{abs(d):.{places}f}"
    whole, _, frac = text.partition(".")
    return indian_group(whole) + (f".{frac}" if frac else "")


def _round(d: Decimal, places: int) -> Decimal:
    d = d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN)
    return abs(d) if d == 0 else d  # never "-0"


def _digits(text: str, lang: str, arabic_digits: bool) -> str:
    """Arabic only: switch every digit to Arabic-Indic (setting on) or Latin (setting off)."""
    if lang != "ar":
        return text
    return text.translate(_TO_ARABIC) if arabic_digits else text.translate(_TO_LATIN)


def _babel_pattern(locale: Locale, kind: str, frac: tuple[int, int] | None):
    pattern = copy.copy(locale.currency_formats["standard"] if kind == "currency" else locale.decimal_formats[None])
    if frac is not None:
        pattern.frac_prec = frac
    return pattern


def format_number(value, lang: str, *, decimals: int | None = None, arabic_digits: bool = False) -> str:
    """1250000.5 -> '12,50,000.5' (en/hi/ml/ta), '1,250,000.5' (sw), '١٬٢٥٠٬٠٠٠٫٥' (ar with Arabic-Indic digits).

    decimals=None writes up to 3 decimals and drops trailing zeros (412.50 -> 412.5), like Babel; a number fixes it.
    """
    d = to_decimal(value)
    places = 3 if decimals is None else decimals
    d = _round(d, places)
    if lang in INDIAN:
        text = _indian(d, places)
        if decimals is None and "." in text:
            text = text.rstrip("0").rstrip(".")
        return ("-" if d < 0 else "") + text
    locale = Locale.parse(locale_of(lang))
    frac = None if decimals is None else (decimals, decimals)
    numbering = "arab" if lang == "ar" and arabic_digits else "latn"
    text = _babel_pattern(locale, "decimal", frac).apply(d, locale, numbering_system=numbering)
    return _digits(text, lang, arabic_digits)  # Babel's "arab" system changes the separators, not the digits


def format_money(value, lang: str, currency: str | None = None, *, arabic_digits: bool = False,
                 always_cents: bool = False) -> str:
    """125000 -> '₹1,25,000' and 125000.5 -> '₹1,25,000.50' in en/hi/ml/ta; 'KSh 125,000' in sw with KES.

    currency is the template's currency (a Kochi quote stays in rupees in every language - we never convert);
    None = the language's own (INR / AED / KES). always_cents=True always writes 2 decimals (proposal tables).
    """
    currency = (currency or DEFAULT_CURRENCY[lang]).upper()
    d = _round(to_decimal(value), 2)
    places = 0 if (d == d.to_integral_value() and not always_cents) else 2
    locale_code = locale_of(lang)
    symbol = SYMBOL_OVERRIDES.get(currency) or get_currency_symbol(currency, locale_code)
    if lang in INDIAN:
        return ("-" if d < 0 else "") + symbol + _indian(d, places)
    locale = Locale.parse(locale_code)
    numbering = "arab" if lang == "ar" and arabic_digits else "latn"
    text = _babel_pattern(locale, "currency", (places, places)).apply(
        d, locale, currency=currency, currency_digits=False, numbering_system=numbering)
    if currency in SYMBOL_OVERRIDES:
        text = text.replace(get_currency_symbol(currency, locale_code), SYMBOL_OVERRIDES[currency])
    return _digits(text, lang, arabic_digits)


def to_date(value) -> date:
    """A date from a date / datetime / 'YYYY-MM-DD' string."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip()[:10])
    except ValueError:
        raise ValueError(f"not a date (use YYYY-MM-DD): {value!r}") from None


def format_date(value, lang: str, *, arabic_digits: bool = False, fmt: str = "long") -> str:
    """2026-12-05 -> '5 December 2026' (en), '2026 ഡിസംബർ 5' (ml), '5 Desemba 2026' (sw); Arabic month names,
    digits per the setting (Babel ignores the numbering system for dates, so we switch them ourselves)."""
    text = babel_format_date(to_date(value), fmt, locale=locale_of(lang))
    return _digits(text, lang, arabic_digits)


def format_day_month(value, lang: str) -> str:
    """A day and month without a year: '1 February' (en), 'ഫെബ്രുവരി 1' (ml), '1 फ़रवरी' (hi) (Babel skeleton MMMMd)."""
    from babel.dates import format_skeleton
    return format_skeleton("MMMMd", to_date(value), locale=locale_of(lang))


def format_value(value, vtype: str, lang: str, *, currency: str | None = None, arabic_digits: bool = False) -> str:
    """Format one template variable by its type: text, number, money, date, kwh, percent.

    kwh and percent are numbers; the unit ("kWh", "%") is part of the template text, so it is kept as written.
    """
    if vtype == "text":
        return _digits(str(value), lang, arabic_digits) if isinstance(value, (int, float, Decimal)) else str(value)
    if vtype in ("number", "kwh", "percent"):
        return format_number(value, lang, arabic_digits=arabic_digits)
    if vtype == "money":
        return format_money(value, lang, currency, arabic_digits=arabic_digits)
    if vtype == "date":
        return format_date(value, lang, arabic_digits=arabic_digits)
    raise ValueError(f"unknown variable type {vtype!r}; use one of {', '.join(VALUE_TYPES)}")
