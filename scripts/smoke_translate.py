"""Smoke test: load NLLB-200 600M (CTranslate2, CPU, int8) and translate one English text into hi/ml/ta/ar/sw.

Usage:
    .venv\\Scripts\\python scripts\\smoke_translate.py "Hello {{customer}}, SolYield detected a fault."
    .venv\\Scripts\\python scripts\\smoke_translate.py --bench      # compare intra_threads settings

This is the RAW model (no masking, no glossary) - it shows what the bare model does. The pipeline in engine/ fixes
placeholders and jargon. Loading code adapted from ymoslem/DesktopTranslator (MIT).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import ctranslate2
import sentencepiece as spm

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "models" / "nllb-200-distilled-600M-int8"
TARGETS = {"hi": "hin_Deva", "ml": "mal_Mlym", "ta": "tam_Taml", "ar": "arb_Arab", "sw": "swh_Latn"}
DEFAULT_TEXT = "Hello {{customer}}, SolYield detected a fault on your Sungrow inverter."
# The Core Ultra 5 125H has 14 cores (4 P + 8 E + 2 LP-E). Measured with --bench: 4 threads = 0.25 s/sentence,
# 8 threads = 0.31-0.52 s, 14 threads = 0.49 s (extra threads land on the slower E-cores). See PROGRESS.md.
DEFAULT_INTRA_THREADS = 4

BENCH_SENTENCES = [
    "Your site generated 412.5 kWh today, 8% below the expected output.",
    "A technician will visit on Monday to clean the solar panels.",
    "The inverter reported error E-21 at 10:42 this morning.",
    "Please approve the maintenance quote before Friday.",
]


def load(intra_threads: int) -> tuple[ctranslate2.Translator, spm.SentencePieceProcessor]:
    """Load the CTranslate2 model and its SentencePiece tokenizer on the CPU in int8."""
    translator = ctranslate2.Translator(str(MODEL_DIR), device="cpu", compute_type="int8",
                                        inter_threads=1, intra_threads=intra_threads)
    sp = spm.SentencePieceProcessor(model_file=str(MODEL_DIR / "sentencepiece.model"))
    return translator, sp


def translate(tr, sp, texts: list[str], tgt: str, src: str = "eng_Latn") -> list[str]:
    """NLLB format: source tokens are [src_lang] + pieces + </s>; the target starts with the target language code."""
    tokens = [[src] + sp.encode(t, out_type=str) + ["</s>"] for t in texts]
    results = tr.translate_batch(tokens, target_prefix=[[tgt]] * len(texts), beam_size=2,
                                 max_decoding_length=256)
    return [sp.decode(r.hypotheses[0][1:]) for r in results]


def smoke(text: str, threads: int) -> None:
    t0 = time.perf_counter()
    tr, sp = load(threads)
    print(f"Model loaded in {time.perf_counter() - t0:.1f}s (intra_threads={threads})")
    translate(tr, sp, ["Warm-up."], "hin_Deva")  # first call is slower; keep it out of the timings
    print(f"\nEN: {text}\n")
    total = 0.0
    for code, flores in TARGETS.items():
        t = time.perf_counter()
        out = translate(tr, sp, [text], flores)[0]
        dt = time.perf_counter() - t
        total += dt
        print(f"{code} ({dt:.2f}s): {out}")
    print(f"\nTotal {total:.2f}s for 5 languages ({total / 5:.2f}s per sentence)")


def bench() -> None:
    """Translate 4 sentences x 5 languages (batched per language) for several thread counts."""
    for threads in (4, 6, 8, 10, 14):
        tr, sp = load(threads)
        translate(tr, sp, ["Warm-up."], "hin_Deva")
        t = time.perf_counter()
        for flores in TARGETS.values():
            translate(tr, sp, BENCH_SENTENCES, flores)
        dt = time.perf_counter() - t
        n = len(BENCH_SENTENCES) * len(TARGETS)
        print(f"intra_threads={threads:2d}: {dt:5.2f}s for {n} sentences = {dt / n:.3f}s per sentence")
        del tr


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?", default=DEFAULT_TEXT)
    ap.add_argument("--threads", type=int, default=DEFAULT_INTRA_THREADS)
    ap.add_argument("--bench", action="store_true", help="compare intra_threads settings")
    args = ap.parse_args()
    if not (MODEL_DIR / "model.bin").exists():
        print(f"Model missing in {MODEL_DIR}. Run: python scripts/setup_models.py")
        return 1
    bench() if args.bench else smoke(args.text, args.threads)
    return 0


if __name__ == "__main__":
    sys.exit(main())
