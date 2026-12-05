"""Default backend: NLLB-200 distilled 600M, quantised to int8, run on the CPU by CTranslate2.

How a translation is made (NLLB's input format):
  source tokens = [source FLORES code] + SentencePiece pieces + ["</s>"]
  the decoder is forced to start with the target FLORES code (target_prefix), and we drop that code from the output.
Loading and tokenising follow ymoslem/DesktopTranslator (MIT licence), engine.py.

Speed on the Core Ultra 5 125H (measured in P0, PROGRESS.md): intra_threads=4 is fastest (~0.25 s per sentence in
batches). More threads are slower because they land on the slower E-cores.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path

import ctranslate2
import sentencepiece as spm

from engine import langs

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_DIR = ROOT / "models" / "nllb-200-distilled-600M-int8"
DEFAULT_INTRA_THREADS = 4  # measured best on this laptop (P0 benchmark)
BEAM_SIZE = 2
MAX_DECODING_LENGTH = 256
MAX_BATCH_SIZE = 16
# Characters NLLB's SentencePiece vocabulary does not have: the model would write " ⁇ " for them (measured in P3:
# ‘ ’ “ ” « » — – and pictographs such as ⚠). Quotes are folded to ASCII here, just for the model input ("Today’s"
# is common in Word files); dashes and pictographs are protected as tokens by engine/protect.py instead.
QUOTE_FOLD = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "«": '"', "»": '"'})


def _has_words(text: str) -> bool:
    """True if there is at least one letter to translate. '[0]', '412.5' or '' are left alone."""
    return any(ch.isalpha() for ch in text)


class NllbCt2Backend:
    """Loads the model once and translates lists of sentences in batches."""

    name = "NLLB-200 distilled 600M · int8 · CTranslate2 (CPU)"

    def __init__(self, model_dir: Path | str = DEFAULT_MODEL_DIR, intra_threads: int = DEFAULT_INTRA_THREADS,
                 warm_up: bool = True) -> None:
        model_dir = Path(model_dir)
        if not (model_dir / "model.bin").exists():
            raise FileNotFoundError(f"NLLB model not found in {model_dir}. Run: python scripts/setup_models.py")
        t0 = time.perf_counter()
        self.translator = ctranslate2.Translator(str(model_dir), device="cpu", compute_type="int8",
                                                 inter_threads=1, intra_threads=intra_threads)
        self.sp = spm.SentencePieceProcessor(model_file=str(model_dir / "sentencepiece.model"))
        self.load_seconds = time.perf_counter() - t0
        self._lock = threading.Lock()  # one translation at a time; the web server calls us from a thread pool
        self.calls = 0                 # number of translate_batch calls that reached the model (tests use this)
        self.sentences = 0             # number of sentences the model translated
        if warm_up:
            self.translate_batch(["The solar site is online."], "en", "hi")  # first call is slow; pay it at startup
            self.calls = self.sentences = 0

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        """Translate texts from src to tgt (short codes). Texts with no letters are returned unchanged."""
        outputs = list(texts)
        todo = [i for i, t in enumerate(texts) if _has_words(t)]
        if not todo:
            return outputs
        src_code, tgt_code = langs.to_flores(src), langs.to_flores(tgt)
        tokens = [[src_code] + self.sp.encode(texts[i].strip().translate(QUOTE_FOLD), out_type=str) + ["</s>"] for i in todo]
        with self._lock:
            results = self.translator.translate_batch(
                tokens, target_prefix=[[tgt_code]] * len(tokens), beam_size=BEAM_SIZE,
                max_decoding_length=MAX_DECODING_LENGTH, max_batch_size=MAX_BATCH_SIZE)
            self.calls += 1
            self.sentences += len(tokens)
        for i, r in zip(todo, results):
            pieces = r.hypotheses[0]
            if pieces and pieces[0] == tgt_code:  # drop the forced target-language token
                pieces = pieces[1:]
            outputs[i] = self.sp.decode(pieces)
        return outputs
