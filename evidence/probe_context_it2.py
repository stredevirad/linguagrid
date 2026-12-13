"""Which English pre-edits make IndicTrans2 pick the right sense? (event day, 13 Dec 2026)
For each ambiguous sentence (brief section 9 + T04) and each candidate rewrite, translate en->ml/hi/ta and back to
English, so the sense the model chose is readable. Output: evidence/context_probe_it2.txt"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine.backends.indictrans2_ct2 import IndicTrans2Backend

CASES = [
    ("The string is damaged.", ["The string is damaged.", "The solar panel string is damaged.",
                                "The PV string is damaged.", "The PV module string is damaged.",
                                "The thread is damaged.", "The sewing thread is damaged."]),
    ("The charge is too high.", ["The charge is too high.", "The battery charge level is too high.",
                                 "The state of charge is too high.", "The fee is too high.",
                                 "The service fee is too high."]),
    ("The plant stopped operating.", ["The plant stopped operating.", "The solar power plant stopped operating.",
                                      "The solar plant stopped operating."]),
    ("Grid export was 125.4 kWh.", ["Grid export was 125.4 kWh.",
                                    "Energy exported to the electricity grid was 125.4 kWh.",
                                    "Electricity supplied to the grid was 125.4 kWh.",
                                    "Grid export (electricity supplied to the grid) was 125.4 kWh."]),
    ("The breaker tripped.", ["The breaker tripped.", "The circuit breaker tripped.",
                              "The circuit breaker switched off due to a protective trip."]),
    ("Generation dropped today.", ["Generation dropped today.", "Electricity generation dropped today.",
                                   "Solar power generation dropped today."]),
]

b = IndicTrans2Backend()
lines = []
for original, variants in CASES:
    lines.append(f"## {original}")
    for tgt in ("ml", "hi", "ta"):
        outs = b.translate_batch(variants, "en", tgt)
        backs = b.translate_batch(outs, tgt, "en")
        for v, o, bk in zip(variants, outs, backs):
            lines.append(f"  {tgt} | {v}\n       -> {o}\n       <- {bk}")
    print("\n".join(lines[-1:]), flush=True)
Path(__file__).with_name("context_probe_it2.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written")
