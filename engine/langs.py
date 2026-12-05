"""The six languages LinguaGrid supports, and how each one is named for the NLLB model.

Our code uses short ISO codes (en, hi, ...). NLLB-200 wants FLORES-200 codes (eng_Latn, hin_Deva, ...), which also
name the script. Arabic is the only right-to-left language here.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    code: str        # short code used everywhere in LinguaGrid and in the API
    flores: str      # NLLB-200 / FLORES-200 code
    name: str        # English name
    native: str      # name in its own script (for the language picker)
    rtl: bool = False


LANGUAGES: dict[str, Language] = {
    "en": Language("en", "eng_Latn", "English", "English"),
    "hi": Language("hi", "hin_Deva", "Hindi", "हिन्दी"),
    "ml": Language("ml", "mal_Mlym", "Malayalam", "മലയാളം"),
    "ta": Language("ta", "tam_Taml", "Tamil", "தமிழ்"),
    "ar": Language("ar", "arb_Arab", "Arabic", "العربية", rtl=True),
    "sw": Language("sw", "swh_Latn", "Swahili", "Kiswahili"),
}

CODES: list[str] = list(LANGUAGES)


def get(code: str) -> Language:
    """Return the Language for a short code, with a clear error for anything we do not support."""
    try:
        return LANGUAGES[code]
    except KeyError:
        raise ValueError(f"Unsupported language {code!r}; use one of {', '.join(CODES)}") from None


def to_flores(code: str) -> str:
    """'ml' -> 'mal_Mlym'."""
    return get(code).flores


def is_rtl(code: str) -> bool:
    """True for right-to-left languages (Arabic)."""
    return get(code).rtl
