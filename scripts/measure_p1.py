"""Measure the P1 pipeline on the 10 probe sentences of evidence/probe_markers.py, for all five languages.

The {N} slots of the probe are filled with real tokens that each mask to ONE marker, so the text the model sees is
exactly the probe's "[N]" sentence. Reports per language:
  - token survival on the primary [N] attempt alone (compare evidence/marker_survival.txt: 82/85),
  - token survival after the full retry ladder,
  - which rung produced each segment, and seconds per sentence.
Uses mode=no_glossary (never reads or writes the TM), so every run measures the model, not the cache.

Usage: .venv\\Scripts\\python scripts\\measure_p1.py     (writes evidence/p1_pipeline_measure.txt)
"""
from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import protect  # noqa: E402
from engine.backends.indictrans2_ct2 import IndicTrans2Backend as MadladCt2Backend  # noqa: E402
from engine.pipeline import localize_batch  # noqa: E402

TARGETS = ["hi", "ml", "ta", "ar", "sw"]
SENTENCES = [  # evidence/probe_markers.py SENTS with real tokens in the slots
    "Your site {site_name} generated 412.5 kWh today, 8% below the expected output.",
    "Hello {{customer}}, a technician will visit on {{visit_date}}.",
    "{{icon}} Clean the solar panels to recover lost output.",
    "Inverter INV-02 at {site_name} is offline since 11:40 AM.",
    "You saved ₹1,250 on electricity this week.",
    "Download language pack ({{size}}) to use offline.",
    "{{count}} open service requests need attention.",
    "Dust on the panels is reducing output by 2.5% per day.",
    "Your weekly report for {site_name} is ready. Open it in the {{app_name}} app.",
    "Call {{support_phone}} if the inverter shows error E-21.",
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    backend = MadladCt2Backend()
    masked = [protect.mask(s) for s in SENTENCES]
    lines = [f"P1 pipeline measurement: {len(SENTENCES)} probe sentences x {len(TARGETS)} languages, "
             f"{sum(len(m.tokens) for m in masked)} tokens per language, intra_threads=4, beam 2", "",
             f"{'lang':4} {'primary [N]':>12} {'after ladder':>13} {'primary':>8} {'zz_retry':>9} {'split':>6} "
             f"{'review':>7} {'s/sentence':>11}"]
    totals = Counter()
    for lang in TARGETS:
        # primary attempt only: how many tokens does the bare [N] pass keep?
        outs = backend.translate_batch([m.text for m in masked], "en", lang)
        primary_ok = 0
        for m, out in zip(masked, outs):
            _, counts = protect.canonicalize(out, "bracket")
            primary_ok += sum(counts.get(i, 0) == 1 for i in range(len(m.tokens)))
        # full ladder, timed
        t0 = time.perf_counter()
        results = localize_batch(SENTENCES, "en", lang, "no_glossary", backend=backend)
        dt = time.perf_counter() - t0
        n_tokens = sum(len(m.tokens) for m in masked)
        final_ok = sum(r["text"].count(tok) >= 1 for r, m in zip(results, masked) for tok in m.tokens)
        rungs = Counter(r["rung"] for r in results)
        totals.update({"primary_ok": primary_ok, "final_ok": final_ok, "tokens": n_tokens, "time": dt, **rungs})
        lines.append(f"{lang:4} {primary_ok:>8}/{n_tokens:<3} {final_ok:>9}/{n_tokens:<3} {rungs['primary']:>8} "
                     f"{rungs['zz_retry']:>9} {rungs['split']:>6} {rungs['needs_review']:>7} "
                     f"{dt / len(SENTENCES):>10.2f}s")
        for r in results:
            if r["rung"] != "primary":
                lines.append(f"     {r['rung']}: {r['source']}  ->  {r['text']}")
    n = len(SENTENCES) * len(TARGETS)
    lines.append(f"{'all':4} {totals['primary_ok']:>8}/{totals['tokens']:<3} {totals['final_ok']:>9}/"
                 f"{totals['tokens']:<3} {totals['primary']:>8} {totals['zz_retry']:>9} {totals['split']:>6} "
                 f"{totals['needs_review']:>7} {totals['time'] / n:>10.2f}s")
    report = "\n".join(lines)
    print(report)
    (ROOT / "evidence" / "p1_pipeline_measure.txt").write_text(report + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
