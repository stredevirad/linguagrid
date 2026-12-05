"""Which of our six languages is this message in?

Step 1 - script. Hindi, Malayalam, Tamil and Arabic each have their own alphabet, so counting characters per
         Unicode block settles them with no model at all. The biggest non-Latin script wins, so a Malayalam message
         that contains "E-21" is still Malayalam.
Step 2 - Latin script means English or Swahili. We check a list of very common Swahili words FIRST, because
         fastText (lid.176) labelled our short Swahili chat line "Asante sana. Je, paneli zinahitaji kusafishwa
         pia?" as Italian (measured in P0, PROGRESS.md).
Step 3 - only if the word lists are undecided, ask fastText which of en/sw it rates higher. We call
         model.f.predict(...) because model.predict() crashes on NumPy 2 (workaround from ymoslem/DesktopTranslator,
         MIT). If fastText is missing, the answer is English.
Hindi typed in Latin letters ("Hinglish") is out of scope.
"""
from __future__ import annotations

import re
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LID_MODEL = ROOT / "models" / "lid.176.ftz"

# Unicode blocks of the non-Latin scripts we support.
SCRIPT_RANGES: dict[str, list[tuple[int, int]]] = {
    "hi": [(0x0900, 0x097F), (0xA8E0, 0xA8FF)],                                      # Devanagari
    "ml": [(0x0D00, 0x0D7F)],                                                       # Malayalam
    "ta": [(0x0B80, 0x0BFF)],                                                       # Tamil
    "ar": [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],  # Arabic
}

# Very common Swahili words that are not English words (no "a", "i", "ya" - they also occur in English text).
SWAHILI_WORDS = frozenset("""
ni na wa kwa za je sana asante hii ili la cha vya katika kwenye hapana ndiyo ndio lakini pia leo kesho jana habari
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


class _FastText:
    """Lazy, thread-safe loader for lid.176.ftz. If fastText cannot load, `model` stays None."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self.model = None

    def get(self):
        with self._lock:
            if not self._loaded:
                self._loaded = True
                try:
                    import fasttext
                    fasttext.FastText.eprint = lambda *args, **kwargs: None  # silence its load-time warning
                    self.model = fasttext.load_model(str(LID_MODEL))
                except Exception:  # missing package or model file: the word lists still work
                    self.model = None
            return self.model


_fasttext = _FastText()


def _fasttext_en_or_sw(text: str) -> tuple[str, float] | None:
    """Ask fastText for its top guesses and return whichever of en/sw it rates higher (None if unavailable)."""
    model = _fasttext.get()
    if model is None:
        return None
    try:
        preds = model.f.predict(text.replace("\n", " "), 20, 0.0, "strict")
    except Exception:
        return None
    scores = {label.replace("__label__", ""): prob for prob, label in preds}
    en, sw = scores.get("en", 0.0), scores.get("sw", 0.0)
    return ("sw", sw) if sw > en else ("en", en)


def detect_details(text: str) -> dict:
    """Detect the language and say how: {"lang", "method", "confidence"}.

    method is one of: "script", "swahili-words", "english-words", "fasttext", "default".
    """
    counts, latin = _script_counts(text)
    best = max(counts, key=counts.get)
    if counts[best] > 0 and counts[best] >= 0.3 * (counts[best] + latin):
        share = counts[best] / max(1, sum(counts.values()) + latin)
        return {"lang": best, "method": "script", "confidence": round(share, 2)}

    words = [w.lower() for w in _WORD.findall(text)]
    sw_hits = sum(w in SWAHILI_WORDS for w in words)
    en_hits = sum(w in ENGLISH_WORDS for w in words)
    if sw_hits > en_hits:
        return {"lang": "sw", "method": "swahili-words", "confidence": round(sw_hits / max(1, len(words)), 2)}
    if en_hits > sw_hits:
        return {"lang": "en", "method": "english-words", "confidence": round(en_hits / max(1, len(words)), 2)}

    guess = _fasttext_en_or_sw(text) if words else None
    if guess is not None:
        return {"lang": guess[0], "method": "fasttext", "confidence": round(guess[1], 2)}
    return {"lang": "en", "method": "default", "confidence": 0.0}


def detect(text: str) -> str:
    """Return the short language code ('en', 'hi', 'ml', 'ta', 'ar' or 'sw') for a piece of text."""
    return detect_details(text)["lang"]
