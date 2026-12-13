"""Paragraph latency: the long paragraph of each direction in eval/hidden_like_2.jsonl (id ...-30), warm, uncached.

One untimed warm-up per paragraph (loads the model), then RUNS timed calls; reports median / min latency, model time,
sentences, words and ms per word, and the time to the first translated sentence in chunk mode (the paragraph fed in
pieces of ~40 characters). Writes evidence/paragraph_latency.md + .json.
    .venv\\Scripts\\python scripts/paragraph_latency.py
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
RUNS = 5


def main() -> None:
    from engine import api, chunks, pipeline
    rows = {r["id"]: r for r in (json.loads(x) for x in (ROOT / "eval" / "hidden_like_2.jsonl").read_text(
        encoding="utf-8").splitlines() if x.strip())}
    backend = pipeline.get_backend()
    out = []
    for rid in ("r2-en-ml-30", "r2-en-hi-30", "r2-ml-en-30", "r2-hi-en-30"):
        r = rows[rid]
        req = {"text": r["text"], "sourceLanguage": r["src"], "targetLanguage": r["tgt"], "context": r["context"]}
        api.translate(req, backend=backend)  # warm-up (model load), not timed
        lat, model = [], []
        for _ in range(RUNS):
            m = api.translate(req, backend=backend)["metrics"]
            assert m["cached"] is False and not m.get("coldStart")
            lat.append(m["latencyMs"])
            model.append(m["inferenceMs"])
        pieces = [r["text"][i:i + 40] for i in range(0, len(r["text"]), 40)]
        ch = chunks.run({"chunks": pieces, "sourceLanguage": r["src"],
                         "targetLanguage": r["tgt"], "context": r["context"]}, backend=backend)
        words = len(r["text"].split())
        out.append({"id": rid, "direction": f"{r['src']}-{r['tgt']}", "words": words,
                    "sentences": m["segments"], "medianMs": round(statistics.median(lat), 1),
                    "minMs": round(min(lat), 1), "modelMedianMs": round(statistics.median(model), 1),
                    "msPerWord": round(statistics.median(lat) / words, 2),
                    "chunkTimeToFirstSegmentMs": ch["metrics"].get("timeToFirstSegmentMs")})
        print(out[-1])
    L = ["# Paragraph latency (one long paragraph per direction)", "",
         f"`scripts/paragraph_latency.py`, {time.strftime('%Y-%m-%d %H:%M')}, real IndicTrans2 200M, beam 2, warm, "
         f"uncached, {RUNS} timed runs each. Inputs: the ...-30 paragraphs of eval/hidden_like_2.jsonl. Target from "
         "the brief owner: < 500 ms.", "",
         "| direction | words | sentences | median ms | min ms | model ms | ms / word | chunk mode: first sentence ms |",
         "|---|---|---|---|---|---|---|---|"]
    L += [f"| {o['direction']} | {o['words']} | {o['sentences']} | {o['medianMs']} | {o['minMs']} | "
          f"{o['modelMedianMs']} | {o['msPerWord']} | {o['chunkTimeToFirstSegmentMs']} |" for o in out]
    (ROOT / "evidence" / "paragraph_latency.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (ROOT / "evidence" / "paragraph_latency.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
