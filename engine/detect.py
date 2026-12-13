"""Which of our six languages is this message in?

Step 1 - script. Hindi, Malayalam, Tamil and Arabic each have their own alphabet, so counting characters per
         Unicode block settles them with no model at all. The biggest non-Latin script wins, so a Malayalam message
         that contains "E-21" is still Malayalam.
Step 2 - Latin script means English or Swahili. We count very common Swahili words and very common English words;
         the bigger count wins.
Step 3 - a tie: Swahili words almost always end in a vowel, English words mostly do not ("word-shape").
         Too little text to tell: English.
No language-ID model is used. fastText's lid.176 was removed (13 Dec): its licence is CC-BY-SA (share-alike, a
doubt for commercial redistribution) and it labelled our short Swahili chat line "Asante sana. Je, paneli
zinahitaji kusafishwa pia?" as Italian anyway (P0, PROGRESS.md).
Hindi typed in Latin letters ("Hinglish") is out of scope.
"""
from __future__ import annotations

import re

# Unicode blocks of the non-Latin scripts we support.
SCRIPT_RANGES: dict[str, list[tuple[int, int]]] = {
    "hi": [(0x0900, 0x097F), (0xA8E0, 0xA8FF)],                                      # Devanagari
    "ml": [(0x0D00, 0x0D7F)],                                                       # Malayalam
    "ta": [(0x0B80, 0x0BFF)],                                                       # Tamil
    "ar": [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],  # Arabic
}

# Very common Swahili words that are not English words (no "a", "i", "ya" - they also occur in English text).
SWAHILI_WORDS = frozenset("""
ni na wa kwa za je sana asante mambo vipi shikamoo poa nzuri samahani hii ili la cha vya katika kwenye hapana ndiyo ndio lakini pia leo kesho jana habari
nini gani sasa tu bado yangu yako yake wangu wako mimi wewe sisi yeye wao hakuna kuna karibu tafadhali hapa huko
kama kwamba hiyo huu hizi zile wala au tena kila mbili moja tatu siku saa wiki mwezi umeme jua fundi paneli
""".split())

# Very common English words, used only to break ties against the Swahili list.
ENGLISH_WORDS = frozenset("""
the is are was were an and of to in on for with this that it you your we our they will be not do does did please can
have has had at by from my what why how yes no hello thank thanks there here which when today tomorrow been would
should could about into its them their than then also any all
""".split())

_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def _script_counts(text: str) -> tuple[dict[str, int], int]:
    """Count characters per supported non-Latin script, and Latin letters."""
    counts = {code: 0 for code in SCRIPT_RANGES}
    latin = 0
    for ch in text:
        cp = ord(ch)
        if ch.isascii():
            latin += ch.isalpha()
            continue
        for code, ranges in SCRIPT_RANGES.items():
            if any(lo <= cp <= hi for lo, hi in ranges):
                counts[code] += 1
                break
        else:
            latin += ch.isalpha() and cp < 0x0250  # accented Latin letters
    return counts, latin


_VOWELS = set("aeiou")


def _swahili_shape(words: list[str]) -> tuple[str, float] | None:
    """Tie-break for Latin text the word lists could not settle. Swahili words almost always end in a vowel
    ("paneli imeharibika", "mambo vipi"); English words mostly do not. Needs at least two words of 2+ letters."""
    long_words = [w for w in words if len(w) >= 2]
    if len(long_words) < 2:
        return None
    share = sum(w[-1] in _VOWELS for w in long_words) / len(long_words)
    return ("sw", share) if share >= 0.85 else ("en", 1 - share)


def detect_details(text: str) -> dict:
    """Detect the language and say how: {"lang", "method", "confidence"}.

    method is one of: "script", "swahili-words", "english-words", "word-shape", "default".
    """
    counts, latin = _script_counts(text)
    best = max(counts, key=counts.get)
    if counts[best] > 0 and counts[best] >= 0.3 * (counts[best] + latin):
        share = counts[best] / max(1, sum(counts.values()) + latin)
        return {"lang": best, "method": "script", "confidence": round(share, 2)}

    words = [w.lower() for w in _WORD.findall(text)]
    sw_hits = sum(w in SWAHILI_WORDS for w in words)
    en_hits = sum(w in ENGLISH_WORDS for w in words)
    shape = _swahili_shape(words)
    if sw_hits > en_hits:
        # one short Swahili-list word ("na", "ya") inside English-shaped text is not enough
        if sw_hits >= 2 or shape is None or shape[0] == "sw":
            return {"lang": "sw", "method": "swahili-words", "confidence": round(sw_hits / max(1, len(words)), 2)}
        return {"lang": "en", "method": "word-shape", "confidence": round(shape[1], 2)}
    if en_hits > sw_hits:
        return {"lang": "en", "method": "english-words", "confidence": round(en_hits / max(1, len(words)), 2)}

    if shape is not None:
        return {"lang": shape[0], "method": "word-shape", "confidence": round(shape[1], 2)}
    return {"lang": "en", "method": "default", "confidence": 0.0}


def detect(text: str) -> str:
    """Return the short language code ('en', 'hi', 'ml', 'ta', 'ar' or 'sw') for a piece of text."""
    return detect_details(text)["lang"]
