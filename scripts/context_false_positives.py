"""Precision check: eval/context_false_positives.jsonl with the real model - no context rule may fire.

Writes evidence/context_false_positives.md + .json (output, and what fired if anything). Exit code 1 on any fire.
    .venv\\Scripts\\python scripts/context_false_positives.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import api  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = [json.loads(x) for x in (ROOT / "eval" / "context_false_positives.jsonl").read_text(encoding="utf-8")
            .splitlines() if x.strip()]
    out = []
    for r in rows:
        dom = api.translate({"text": r["text"], "sourceLanguage": r["src"], "targetLanguage": r["tgt"],
                             "context": {"domain": r["domain"]}})
        bare = api.translate({"text": r["text"], "sourceLanguage": r["src"], "targetLanguage": r["tgt"],
                              "context": {"domain": "general"}})
        fired = [f"{a['from']} -> {a['to']}" for s in dom["segments"] for a in s["contextApplied"]]
        out.append({**r, "output": dom["text"], "generalOutput": bare["text"], "fired": fired})
    fires = [r for r in out if r["fired"]]
    L = ["# Context precision: sentences where no rule may fire", "",
         f"`scripts/context_false_positives.py` on `eval/context_false_positives.jsonl`: {len(out)} items, "
         f"**{len(fires)} false fires**. Real IndicTrans2 200M, uncached; each item uses the technical domain whose "
         "rules could misfire.", "", "| id | domain | source | output | fired |", "|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['domain']} | {r['text']} | {r['output']} | {'; '.join(r['fired']) or '-'} |" for r in out]
    (ROOT / "evidence" / "context_false_positives.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (ROOT / "evidence" / "context_false_positives.json").write_text(json.dumps(out, ensure_ascii=False, indent=1)
                                                                    + "\n", encoding="utf-8")
    for r in fires:
        print("FIRE", r["id"], r["text"], "|", r["fired"], "|", r["output"])
    print(f"{len(out)} items, {len(fires)} false fires -> evidence/context_false_positives.md")
    return 1 if fires else 0


if __name__ == "__main__":
    sys.exit(main())
