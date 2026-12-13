"""Default (and only shipped) backend: MADLAD-400 3B MT, quantised to int8, run on the CPU by CTranslate2.

Licence: the MADLAD-400 model weights are Apache-2.0 (Google); the CTranslate2 conversion we download
(Hugging Face repo SoybeanMilk/madlad400-3b-mt-ct2-int8_float16, pinned revision below) is tagged MIT. Both allow
commercial use and redistribution, which the hackathon rules require (NLLB-200 is CC-BY-NC, so it is not shipped).

How a translation is made (MADLAD's input format):
  source tokens = SentencePiece pieces of "<2ml> " + text, then "</s>"
  The target language is chosen by the "<2xx>" tag at the START OF THE SOURCE (there is no target prefix), and the
  output is the model's first hypothesis, decoded as it is. "<2ml>" etc. are single pieces in spiece.model (checked).

Threads: see evidence/madlad_tuning.txt for the measured choice on the Core Ultra 5 125H.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import ctranslate2
import sentencepiece as spm

from engine import langs

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_DIR = ROOT / "models" / "madlad400-3b-mt-ct2-int8"
HF_REPO = "SoybeanMilk/madlad400-3b-mt-ct2-int8_float16"
HF_REVISION = "9e4271d719749689f9b5e885f8206de8727be126"
# Part of every machine translation-memory key (engine/pipeline.py): a different model or revision never reuses
# another model's cached machine translations. Human translations do not depend on it.
CACHE_ID = f"madlad400-3b@{HF_REVISION[:7]}"
# Measured on the Core Ultra 5 125H (evidence/madlad_tuning.txt): 8 threads beat 6 and 4 (the 3B model is limited by
# memory bandwidth, so more cores help, unlike the small NLLB model). Capped at the machine's core count.
DEFAULT_INTRA_THREADS = int(os.environ.get("LINGUAGRID_THREADS") or min(8, os.cpu_count() or 4))
BEAM_SIZE = 2
MAX_DECODING_LENGTH = 256
MAX_BATCH_SIZE = 8
# Curly quotes are folded to ASCII for the model input (Word files are full of them). Dashes and pictographs are
# protected as tokens by engine/protect.py.
QUOTE_FOLD = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "«": '"', "»": '"'})


def _has_words(text: str) -> bool:
    """True if there is at least one letter to translate. '[0]', '412.5' or '' are left alone."""
    return any(ch.isalpha() for ch in text)


class MadladCt2Backend:
    """Loads the model once and translates lists of sentences in batches."""

    name = "MADLAD-400 3B MT · int8 · CTranslate2 (CPU)"
    cache_id = CACHE_ID

    def __init__(self, model_dir: Path | str = DEFAULT_MODEL_DIR, intra_threads: int = DEFAULT_INTRA_THREADS,
                 inter_threads: int = 1, warm_up: bool = True) -> None:
        model_dir = Path(model_dir)
        if not (model_dir / "model.bin").exists():
            raise FileNotFoundError(f"MADLAD model not found in {model_dir}. Run: python scripts/setup_models.py")
        t0 = time.perf_counter()
        self.translator = ctranslate2.Translator(str(model_dir), device="cpu", compute_type="int8",
                                                 inter_threads=inter_threads, intra_threads=intra_threads)
        self.sp = spm.SentencePieceProcessor(model_file=str(model_dir / "spiece.model"))
        self.load_seconds = time.perf_counter() - t0
        self._lock = threading.Lock()  # one translation at a time; callers may use several threads
        self.calls = 0                 # number of translate_batch calls that reached the model (tests use this)
        self.sentences = 0             # number of sentences the model translated
        if warm_up:
            self.translate_batch(["The solar site is online."], "en", "hi")  # first call is slow; pay it at startup
            self.calls = self.sentences = 0

    def _encode(self, text: str, tgt: str) -> list[str]:
        langs.get(tgt)  # clear error for an unsupported language
        return self.sp.encode(f"<2{tgt}> " + text.strip().translate(QUOTE_FOLD), out_type=str) + ["</s>"]

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        """Translate texts into tgt (short code). MADLAD does not need the source language; `src` is checked only.
        Texts with no letters are returned unchanged."""
        langs.get(src)
        outputs = list(texts)
        todo = [i for i, t in enumerate(texts) if _has_words(t)]
        if not todo:
            return outputs
        tokens = [self._encode(texts[i], tgt) for i in todo]
        with self._lock:
            results = self.translator.translate_batch(
                tokens, beam_size=BEAM_SIZE, max_decoding_length=MAX_DECODING_LENGTH,
                max_batch_size=MAX_BATCH_SIZE)
            self.calls += 1
            self.sentences += len(tokens)
        for i, r in zip(todo, results):
            outputs[i] = self.sp.decode(r.hypotheses[0]).strip()
        return outputs
