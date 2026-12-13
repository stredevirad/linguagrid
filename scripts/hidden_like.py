"""Run the hidden-text stress set (eval/hidden_like.jsonl) through engine/api.translate and report every safeguard
warning, every general-text output that picked up solar terms, and (en -> xx) a back-translation so a non-speaker
can read the output. Real model, uncached, sources only.

Run:  .venv\\Scripts\\python scripts\\hidden_like.py --tag before|after
      -> evidence/hidden_like_<tag>.json (raw) and evidence/hidden_like_<tag>.md (summary + every output)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SET = ROOT / "eval" / "hidden_like.jsonl"  # --set hidden_like_2 for round 2 (eval/hidden_like_2.jsonl)

# words that mean "solar" equipment in each output language; general text must not get them unless the source has them
SOLAR_WORDS = {"ml": ["സോളാർ", "സൗരോർജ", "സൌരോർജ", "പി. വി.", "ഇൻവെർട്ടർ", "ഗ്രിഡ്"],
               "hi": ["सौर", "सोलर", "पी. वी.", "इन्वर्टर", "ग्रिड"],
               "ta": ["சூரிய", "சோலார்", "பி. வி.", "இன்வெர்ட்டர்", "கிரிட்"],
               "en": ["solar", "photovoltaic", "pv ", "inverter", "grid", "power plant", "electricity production"]}
SOURCE_SOLAR = re.compile(r"solar|inverter|grid|\bPV\b|സോളാർ|ഇൻവെർട്ടർ|ഗ്രിഡ്|सोलर|सौर|इन्वर्टर|ग्रिड|power plant", re.I)


def run(tag: str, name: str = "hidden_like") -> dict:
    from engine import api, pipeline

    backend = pipeline.get_backend()
    rows = [json.loads(line) for line in (ROOT / "eval" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    out = []
    t0 = time.perf_counter()
    for r in rows:
        res = api.translate({"text": r["text"], "sourceLanguage": r["src"], "targetLanguage": r["tgt"],
                             "context": r["context"]}, backend=backend)
        back = None
        if r["tgt"] != "en":
            back = api.translate({"text": res["text"], "sourceLanguage": r["tgt"], "targetLanguage": "en"},
                                 backend=backend)["text"]
        leak = []
        if r["category"] == "general" and not SOURCE_SOLAR.search(r["text"]):
            low = res["text"].lower()
            leak = [w for w in SOLAR_WORDS[r["tgt"]] if w.lower() in low]
            leak += [a["to"] for s in res["segments"] for a in s.get("contextApplied") or []]
        out.append({**r, "output": res["text"], "back": back, "leak": leak,
                    "warnings": [{k: w.get(k) for k in ("type", "severity", "message", "segment")}
                                 for w in res["warnings"]],
                    "rungs": [s["rung"] for s in res["segments"]],
                    "autoRepaired": res["metrics"].get("autoRepaired", 0),
                    "latencyMs": res["metrics"]["latencyMs"]})
    report = {"tag": tag, "set": name, "run": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.perf_counter() - t0, 1),
              "rows": out}
    (ROOT / "evidence" / f"{name}_{tag}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                                                encoding="utf-8")
    (ROOT / "evidence" / f"{name}_{tag}.md").write_text(to_markdown(report), encoding="utf-8")
    return report


def summary(report: dict) -> dict:
    """Counts per direction: inputs, errors, warnings, info notes, general-text leaks, auto-repaired sentences."""
    s: dict = {}
    for r in report["rows"]:
        d = s.setdefault(f"{r['src']}-{r['tgt']}", Counter())
        d["inputs"] += 1
        for w in r["warnings"]:
            d[w["severity"]] += 1
        d["inputs with an error"] += any(w["severity"] == "error" for w in r["warnings"])
        d["general leaks"] += bool(r["leak"])
        d["auto-repaired"] += r.get("autoRepaired", 0)
    return {k: dict(v) for k, v in s.items()}


def to_markdown(report: dict) -> str:
    L = [f"# Hidden-like stress set: {report['tag']} ({report['run']}, {report['seconds']} s)", "",
         f"eval/{report.get('set', 'hidden_like')}.jsonl (written 13 Dec, none from the starter kit), engine/api.translate, real model, "
         "uncached. Back = the output translated back to English by the same engine (for a non-speaker only).", "",
         "| direction | inputs | inputs with an error | error | warning | info | general leaks | auto-repaired |",
         "|---|---|---|---|---|---|---|---|"]
    for k, v in summary(report).items():
        L.append(f"| {k} | {v.get('inputs', 0)} | {v.get('inputs with an error', 0)} | {v.get('error', 0)} | "
                 f"{v.get('warning', 0)} | {v.get('info', 0)} | {v.get('general leaks', 0)} | "
                 f"{v.get('auto-repaired', 0)} |")
    L += ["", "## Every input", "", "| id | domain | source | output | back | warnings |", "|---|---|---|---|---|---|"]
    for r in report["rows"]:
        ws = "; ".join(f"{w['severity']}: {w['type']}" for w in r["warnings"] if w["severity"] != "info")
        ws += (" · LEAK " + ", ".join(r["leak"])) if r["leak"] else ""
        cell = lambda x: (x or "").replace("|", "/").replace("\n", " ")  # noqa: E731
        L.append(f"| {r['id']} | {r['context'].get('domain')} | {cell(r['text'])} | {cell(r['output'])} | "
                 f"{cell(r['back'])} | {ws or '-'} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="run")
    ap.add_argument("--set", default="hidden_like", help="eval/<set>.jsonl")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rep = run(a.tag, a.set)
    for k, v in summary(rep).items():
        print(k, v)
