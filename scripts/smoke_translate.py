"""Smoke test + thread tuning for the shipped model (MADLAD-400 3B MT, CTranslate2, CPU, int8).

Usage:
    .venv\\Scripts\\python scripts\\smoke_translate.py "Hello {{customer}}, SolYield detected a fault."
    .venv\\Scripts\\python scripts\\smoke_translate.py --bench            # tries intra_threads 4, 6, 8
    .venv\\Scripts\\python scripts\\smoke_translate.py --bench-one 6      # one setting (used by --bench)

This is the RAW model (no masking, no glossary) - it shows what the bare model does. The pipeline in engine/ fixes
placeholders and jargon. --bench runs every setting in a fresh process, so each peak-RAM number is clean, and writes
evidence/madlad_tuning.txt.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.memory import peak_rss_mb, rss_mb  # noqa: E402

TARGETS = ["hi", "ml", "ta", "ar", "sw"]
DEFAULT_TEXT = "Hello {{customer}}, SolYield detected a fault on your Sungrow inverter."
BENCH_SENTENCES = [
    "Your site generated 412.5 kWh today, 8% below the expected output.",
    "A technician will visit on Monday to clean the solar panels.",
    "The inverter reported error E-21 at 10:42 this morning.",
    "Please approve the maintenance quote before Friday.",
    "Your annual maintenance contract renews next month.",
    "Dust on the panels reduced electricity production by 6%.",
    "Raise a service request if the display shows a red light.",
    "The weekly solar health report is ready to download.",
]


def smoke(text: str, threads: int) -> None:
    from engine.backends.indictrans2_ct2 import IndicTrans2Backend as MadladCt2Backend
    t0 = time.perf_counter()
    b = MadladCt2Backend(intra_threads=threads)
    print(f"Model loaded + warmed up in {time.perf_counter() - t0:.1f}s (intra_threads={threads}), "
          f"RAM now {rss_mb():.0f} MB, peak {peak_rss_mb():.0f} MB")
    print(f"\nEN: {text}\n")
    for lang in TARGETS:
        t = time.perf_counter()
        out = b.translate_batch([text], "en", lang)[0]
        print(f"{lang} ({time.perf_counter() - t:.2f}s): {out}")
        print(f"   code points: {' '.join(f'{ord(c):04X}' for c in out[:40])}" if lang == "ar" else "", end="")
        print()


def bench_one(threads: int, inter: int = 1) -> dict:
    """Load with one setting, then time single sentences and one batch per language. Returns a dict."""
    from engine.backends.indictrans2_ct2 import IndicTrans2Backend as MadladCt2Backend
    t0 = time.perf_counter()
    b = MadladCt2Backend(intra_threads=threads, inter_threads=inter, warm_up=False)
    load_s = time.perf_counter() - t0
    load_peak = peak_rss_mb()
    b.translate_batch(["Warm-up sentence."], "en", "hi")
    singles = []
    for s in BENCH_SENTENCES[:3]:
        t = time.perf_counter()
        b.translate_batch([s], "en", "ml")
        singles.append(time.perf_counter() - t)
    batch_times = []
    for lang in TARGETS:
        t = time.perf_counter()
        b.translate_batch(BENCH_SENTENCES, "en", lang)
        batch_times.append(time.perf_counter() - t)
    n = len(BENCH_SENTENCES) * len(TARGETS)
    return {"intra_threads": threads, "inter_threads": inter, "load_s": round(load_s, 1),
            "single_s": round(sum(singles) / len(singles), 2),
            "batched_s_per_sentence": round(sum(batch_times) / n, 3),
            "peak_rss_load_mb": round(load_peak), "peak_rss_mb": round(peak_rss_mb()),
            "steady_rss_mb": round(rss_mb())}


def bench(settings: list[int]) -> None:
    rows = []
    for threads in settings:
        print(f"intra_threads={threads} ...", flush=True)
        out = subprocess.run([sys.executable, __file__, "--bench-one", str(threads)], capture_output=True,
                             text=True, encoding="utf-8", cwd=ROOT)
        line = [l for l in out.stdout.splitlines() if l.startswith("{")]
        if out.returncode or not line:
            print(out.stdout, out.stderr)
            raise SystemExit(f"bench failed for {threads} threads")
        rows.append(json.loads(line[-1]))
        print("  ", rows[-1], flush=True)
    best = min(rows, key=lambda r: r["batched_s_per_sentence"])
    lines = ["MADLAD-400 3B MT int8 (CTranslate2 4.x, CPU) - thread tuning on the Intel Core Ultra 5 125H, 16 GB",
             f"Made by scripts/smoke_translate.py --bench on {time.strftime('%Y-%m-%d %H:%M')}.",
             f"{len(BENCH_SENTENCES)} solar sentences x {len(TARGETS)} languages per batch; single = one sentence en->ml.",
             "", "intra | load s | single s | batched s/sentence | peak RSS load MB | peak RSS MB | steady RSS MB",
             "------|--------|----------|--------------------|------------------|-------------|--------------"]
    for r in rows:
        lines.append(f"{r['intra_threads']:>5} | {r['load_s']:>6} | {r['single_s']:>8} | "
                     f"{r['batched_s_per_sentence']:>18} | {r['peak_rss_load_mb']:>16} | {r['peak_rss_mb']:>11} | "
                     f"{r['steady_rss_mb']:>12}")
    lines += ["", f"Chosen default: intra_threads={best['intra_threads']} (fastest batched). "
              "Override with the LINGUAGRID_THREADS environment variable."]
    (ROOT / "evidence" / "madlad_tuning.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?", default=DEFAULT_TEXT)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--bench", action="store_true")
    ap.add_argument("--bench-one", type=int, default=None)
    args = ap.parse_args()
    if args.bench_one is not None:
        print(json.dumps(bench_one(args.bench_one)))
    elif args.bench:
        bench([4, 6, 8])
    else:
        smoke(args.text, args.threads)
    return 0


if __name__ == "__main__":
    sys.exit(main())
