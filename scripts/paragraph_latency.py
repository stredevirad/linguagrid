"""Paragraph latency: the long paragraph of each direction in eval/hidden_like_2.jsonl (id ...-30), warm, uncached.

One untimed warm-up per paragraph (loads the model), then RUNS timed calls; reports median / min latency, model time,
sentences, words and ms per word, and the time to the first translated sentence in chunk mode (the paragraph fed in
pieces of ~40 characters). Also a "typical paragraph" case: TYPICAL below, 5 English paragraphs of 3-4 sentences and
60-90 words; the ml and hi sources for the reverse directions are the engine's own (untimed) translations of them.
Writes evidence/<out>.md + .json (default paragraph_latency; `--out NAME` keeps earlier runs).
    .venv\\Scripts\\python scripts/paragraph_latency.py [--out NAME]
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
TYPICAL = [  # (domain, text): 3-4 sentences, 60-90 words each
    ("solar", "The inverter at the school site stopped exporting power at 11:40 this morning. Our technician found a "
              "tripped DC isolator on string 3 and reset it after checking the cables for damage. Generation came "
              "back to 42 kW within ten minutes, which is normal for this time of year. Please keep the inverter room "
              "door closed so that dust does not collect on the cooling fans."),
    ("billing", "Your quarterly maintenance invoice INV-2027-014 for 18,450 rupees is now available in the customer "
                "portal. It covers two cleaning visits, one thermal inspection and the replacement of a damaged "
                "connector. A late fee of 2% applies if the amount is not paid by 31 January 2027. If you have already "
                "paid, please ignore this reminder and accept our sincere thanks."),
    ("battery_management", "The battery bank dropped to 22% charge last night because the evening load was higher "
                           "than usual. The system did not shut down, but the reserve for a grid outage was smaller "
                           "than planned. We have changed the settings so that the battery stops discharging at 30%. "
                           "Do not switch off the battery breaker yourself unless our support team asks you to."),
    ("service", "Our team will visit your plant on Monday between 9 AM and 1 PM for the annual inspection. The "
                "engineer will test the earthing, tighten the terminals and clean all 128 panels. Power from the "
                "solar system may be off for about forty minutes during the work. Please make sure someone can open "
                "the roof access door and the electrical room."),
    ("general", "Thank you for attending the community meeting on Saturday evening. More than sixty families came, "
                "and many of them asked good questions about saving electricity at home. We will share the slides "
                "and a short summary by email before the end of the week. The next meeting will be held in the "
                "school hall on the first Sunday of February."),
]


def timed(api, backend, req: dict) -> tuple[list[float], list[float], dict]:
    """One untimed warm-up, then RUNS timed uncached calls: (latencies, model times, last metrics)."""
    api.translate(req, backend=backend)
    lat, model = [], []
    for _ in range(RUNS):
        m = api.translate(req, backend=backend)["metrics"]
        assert m["cached"] is False and not m.get("coldStart")
        lat.append(m["latencyMs"])
        model.append(m["inferenceMs"])
    return lat, model, m


def typical(api, chunks, backend) -> list[dict]:
    """The typical-paragraph case: per direction the median over the 5 paragraphs of each paragraph's median."""
    sources = {"en": [(d, t) for d, t in TYPICAL]}
    for loc in ("ml", "hi"):  # reverse-direction sources: the engine's own translation (not timed)
        sources[loc] = [(d, api.translate({"text": t, "sourceLanguage": "en", "targetLanguage": loc,
                                           "context": {"domain": d}}, backend=backend)["text"]) for d, t in TYPICAL]
    res = []
    for src, tgt in (("en", "ml"), ("en", "hi"), ("ml", "en"), ("hi", "en")):
        meds, model_meds, words, firsts = [], [], [], []
        for dom, text in sources[src]:
            req = {"text": text, "sourceLanguage": src, "targetLanguage": tgt, "context": {"domain": dom}}
            lat, model, _ = timed(api, backend, req)
            meds.append(statistics.median(lat))
            model_meds.append(statistics.median(model))
            words.append(len(text.split()))
            pieces = [text[i:i + 40] for i in range(0, len(text), 40)]
            ch = chunks.run({"chunks": pieces, "sourceLanguage": src, "targetLanguage": tgt,
                             "context": {"domain": dom}}, backend=backend)
            firsts.append(ch["metrics"].get("timeToFirstSegmentMs"))
        res.append({"direction": f"{src}-{tgt}", "paragraphs": len(meds), "words": f"{min(words)}-{max(words)}",
                    "medianMs": round(statistics.median(meds), 1), "maxMs": round(max(meds), 1),
                    "modelMedianMs": round(statistics.median(model_meds), 1),
                    "chunkFirstSentenceMedianMs": round(statistics.median([f for f in firsts if f is not None]), 1)})
        print(res[-1])
    return res


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="paragraph_latency")
    name = ap.parse_args().out
    from engine import api, chunks, pipeline
    rows = {r["id"]: r for r in (json.loads(x) for x in (ROOT / "eval" / "hidden_like_2.jsonl").read_text(
        encoding="utf-8").splitlines() if x.strip())}
    backend = pipeline.get_backend()
    out = []
    for rid in ("r2-en-ml-30", "r2-en-hi-30", "r2-ml-en-30", "r2-hi-en-30"):
        r = rows[rid]
        req = {"text": r["text"], "sourceLanguage": r["src"], "targetLanguage": r["tgt"], "context": r["context"]}
        lat, model, m = timed(api, backend, req)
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
    typ = typical(api, chunks, backend)
    L += ["", "## Typical paragraph (3-4 sentences, 60-90 English words; 5 per direction)", "",
          "TYPICAL in the script. The ml / hi sources are the engine's own translations of the English paragraphs "
          "(Indic word counts are lower: words join). Median over the 5 paragraphs of each one's median.", "",
          "| direction | paragraphs | words | median ms | slowest paragraph ms | model ms | chunk mode: first sentence ms |",
          "|---|---|---|---|---|---|---|"]
    L += [f"| {o['direction']} | {o['paragraphs']} | {o['words']} | {o['medianMs']} | {o['maxMs']} | "
          f"{o['modelMedianMs']} | {o['chunkFirstSentenceMedianMs']} |" for o in typ]
    (ROOT / "evidence" / f"{name}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (ROOT / "evidence" / f"{name}.json").write_text(json.dumps({"long": out, "typical": typ}, indent=1) + "\n",
                                                    encoding="utf-8")


if __name__ == "__main__":
    main()
