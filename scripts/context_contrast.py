"""Context ON vs OFF on the brief's section-9 sentences and the starter kit's T04, through engine/api.translate.
Writes evidence/context_contrast.md (outputs + back-translations to English, so the chosen sense is readable by a
non-speaker, + safeguard warnings). Real model, no translation memory. Run: .venv\\Scripts\\python scripts\\context_contrast.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import api, pipeline  # noqa: E402

CASES = [
    ("The string is damaged. Inspect it before continuing.",
     [("no context", {}), ("solar", {"domain": "solar"}), ("general + sewing hint",
                                                            {"domain": "general", "hint": "sewing instructions"}),
      ("general", {"domain": "general"})]),
    ("The charge is too high.", [("no context", {}), ("battery", {"domain": "battery_management"}),
                                 ("billing", {"domain": "billing"})]),
    ("The plant stopped operating.", [("no context", {}), ("solar", {"domain": "solar"})]),
    ("Grid export was 125.4 kWh.", [("no context", {}), ("solar", {"domain": "solar"})]),
    ("Do not restart until the fault is resolved.", [("no context", {}), ("solar", {"domain": "solar"})]),
    ("Generation dropped today.", [("no context", {}), ("solar", {"domain": "solar"}),
                                   ("general", {"domain": "general"})]),
]


def main(targets=("ml", "hi", "ta")) -> int:
    backend = pipeline.get_backend()
    lines = ["# Context ON vs OFF (engine/api.translate, real IndicTrans2 200M, no translation memory)", "",
             "Back-translation (xx -> en with the same engine) is shown only so a non-speaker can see which sense was "
             "chosen; it is not part of the output.", ""]
    for text, contexts in CASES:
        lines.append(f"## {text}")
        for tgt in targets:
            lines.append(f"### en -> {tgt}")
            lines.append("| context | sent to the model | output | back to English | notes |")
            lines.append("|---|---|---|---|---|")
            for label, ctx in contexts:
                r = api.translate({"text": text, "sourceLanguage": "en", "targetLanguage": tgt, "context": ctx},
                                  backend=backend)
                back = api.translate({"text": r["text"], "sourceLanguage": tgt, "targetLanguage": "en",
                                      "context": {}}, backend=backend)["text"]
                prepared = " ".join(s["prepared"] for s in r["segments"])
                notes = "; ".join(f"{w['type']}" for w in r["warnings"]) or "-"
                lines.append(f"| {label} | {prepared} | {r['text']} | {back} | {notes} |")
            lines.append("")
        print(f"done: {text}", flush=True)
    (ROOT / "evidence" / "context_contrast.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("evidence/context_contrast.md written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
