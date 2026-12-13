"""Tune IndicTrans2 decoding on this laptop: beam 1/2/4 x intra_threads 2/4/6/8. Writes evidence/it2_tuning.md.

For each thread count the two models are loaded once; for each beam we time (warm, uncached, model only):
  short  - 5 short messages per direction, one call each (median, P95)
  para   - 2 multi-sentence passages per direction, sentences batched in one call (median)
and we count how many outputs differ from beam 4 (the quality reference: IndicTrans2's default) so a faster beam is
picked only if its outputs are not worse. Run: .venv\\Scripts\\python scripts\\tune_it2.py
"""
from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import segment  # noqa: E402
from engine.backends.indictrans2_ct2 import IndicTrans2Backend  # noqa: E402

SHORT_EN = ["Inverter offline since 9:40 AM.", "Battery charge is low.", "Please clean the panels this week.",
            "The technician will arrive tomorrow.", "Do not open the junction box."]
PASSAGES_EN = [
    "Why did generation drop today? The inverter reported an insulation fault. Check the string before restart.",
    "If the delivery arrives late, leave it at reception. Do not open the package. The recipient will collect it.",
]


def p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(0.95 * (len(xs) - 1)))]


def main() -> int:
    rows, ref_outputs, diffs = [], {}, {}
    # regional inputs for xx->en: the model's own beam-4 translations of the English (made once, below)
    for threads in (2, 4, 6, 8):
        b = IndicTrans2Backend(beam_size=4, intra_threads=threads)
        t0 = time.perf_counter()
        b.load("en-indic")
        b.load("indic-en")
        load_s = time.perf_counter() - t0
        if not ref_outputs:
            for tgt in ("ml", "hi"):
                ref_outputs[("en", tgt, "short")] = b.translate_batch(SHORT_EN, "en", tgt)
                ref_outputs[("en", tgt, "para")] = b.translate_batch(PASSAGES_EN, "en", tgt)
        inputs = {("en", "ml"): (SHORT_EN, PASSAGES_EN), ("en", "hi"): (SHORT_EN, PASSAGES_EN),
                  ("ml", "en"): (ref_outputs[("en", "ml", "short")], ref_outputs[("en", "ml", "para")]),
                  ("hi", "en"): (ref_outputs[("en", "hi", "short")], ref_outputs[("en", "hi", "para")])}
        b.translate_batch(["Warm up."], "en", "ml")
        b.translate_batch(["गर्म।"], "hi", "en")
        for beam in (1, 2, 4):
            b.beam_size = beam
            short_ms, para_ms, outs = [], [], {}
            for (src, tgt), (shorts, paras) in inputs.items():
                for _ in range(2):
                    for s in shorts:
                        t = time.perf_counter()
                        o = b.translate_batch([s], src, tgt)
                        short_ms.append((time.perf_counter() - t) * 1000)
                        outs.setdefault((src, tgt, s), o[0])
                for p in paras:
                    sents = [c.text for c in segment.split(p, src) if c.is_sentence]
                    t = time.perf_counter()
                    b.translate_batch(sents, src, tgt)
                    para_ms.append((time.perf_counter() - t) * 1000)
            if beam == 4 and threads == 2:
                diffs["ref"] = outs
            ref = diffs.get("ref")
            changed = sum(outs[k] != ref[k] for k in outs) if ref else 0
            rows.append((threads, beam, statistics.median(short_ms), p95(short_ms), statistics.median(para_ms),
                         changed, len(outs), load_s))
            print(rows[-1], flush=True)
        b.unload()
    lines = ["# IndicTrans2 tuning on this laptop (event day, 13 Dec 2026)", "",
             "Intel Core Ultra 5 125H (14 cores), 16 GB RAM, Windows 11, CTranslate2 int8 on CPU. Model time only "
             "(`translate_batch`), warm, uncached. Short = one message per call (5 per direction x 4 directions x 2 "
             "runs); paragraph = one passage, its sentences batched in one call (2 per direction). 'Outputs changed' "
             "= short outputs that differ from beam 4 (IndicTrans2's default), out of 20.", "",
             "| threads | beam | short median ms | short P95 ms | paragraph median ms | outputs changed vs beam 4 | "
             "load both models s |", "|---|---|---|---|---|---|---|"]
    for t, bm, sm, sp, pm, ch, n, ld in rows:
        lines.append(f"| {t} | {bm} | {sm:.0f} | {sp:.0f} | {pm:.0f} | {ch}/{n} | {ld:.2f} |")
    lines += ["", "Beam-4 reference outputs vs other beams (where they differ) are printed by the script; the choice "
              "and why is in DECISIONS.md."]
    (ROOT / "evidence" / "it2_tuning.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    ref = diffs["ref"]
    return 0


if __name__ == "__main__":
    sys.exit(main())
