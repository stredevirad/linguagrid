"""I5: the kit's optional chunk-mode file into ml / hi / ta, and Tamil in both directions -> evidence/chunks_tamil.md.

The model is loaded (one untimed warm-up) before the timed runs, so timeToFirstSegmentMs is warm and uncached.
    .venv\\Scripts\\python scripts/chunk_demo.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import api, chunks  # noqa: E402
from engine.backends.indictrans2_ct2 import IndicTrans2Backend  # noqa: E402
from engine.packs import manager  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    kit = json.loads((ROOT / "sample_content" / "evaluation" / "optional_chunks.json").read_text(encoding="utf-8"))
    backend, packs = IndicTrans2Backend(), manager()
    for a in ("en-indic", "indic-en"):
        backend.load(a)
    api.translate({"text": "Warm up.", "sourceLanguage": "en", "targetLanguage": "ta"}, backend=backend, packs=packs)
    L = ["# Chunk mode and Tamil (I5)", "", f"`scripts/chunk_demo.py`, {time.strftime('%Y-%m-%d %H:%M')}, warm model, "
         "uncached. Input: the kit's `optional_chunks.json` (6 fragments, 400 ms apart, battery_management context, "
         "protected terms 125.4 kWh / -2.5 kW / INV-03).", "",
         "| lang | segments | time to first segment (fed back to back) | first segment ready with 400 ms gaps | "
         "errors | output |", "|---|---|---|---|---|---|"]
    for tgt in ("ml", "hi", "ta"):
        r = chunks.run({**kit, "targetLanguage": tgt}, backend=backend, packs=packs)
        m = r["metrics"]
        errs = sum(w["severity"] == "error" for s in r["segments"] for w in s["warnings"])
        L.append(f"| {tgt} | {m['segments']} (after fragments {[s['completedByFragment'] for s in r['segments']]}) | "
                 f"{m['timeToFirstSegmentMs']} ms | {m['simulatedFirstSegmentAtMs']} ms | {errs} | {r['text']} |")
    L += ["", "## Tamil both directions (solar context)", "", "| direction | source | output | warnings |",
          "|---|---|---|---|"]
    for src, tgt, text in (("en", "ta", "Do not export power to the grid unless the battery is above 20%."),
                           ("en", "ta", "The string is damaged. Inspect it before continuing."),
                           ("ta", "en", "இன்வெர்ட்டர் E-21 பிழையைக் காட்டுகிறது; 15/01/2027 அன்று ₹2,450 செலுத்தவும்.")):
        r = api.translate({"text": text, "sourceLanguage": src, "targetLanguage": tgt, "context": {"domain": "solar"}},
                          backend=backend, packs=packs)
        L.append(f"| {src}->{tgt} | {text} | {r['text']} | "
                 f"{', '.join(w['type'] + '/' + w['severity'] for w in r['warnings']) or 'none'} |")
    L += ["", "Removing the ta pack leaves ml and hi working and gives a clear `pack_missing` for ta "
          "(tests/test_i5_chunks_tamil.py::test_removing_tamil_does_not_touch_malayalam_or_hindi)."]
    (ROOT / "evidence" / "chunks_tamil.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
