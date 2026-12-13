"""I3: run eval/context_terms.json with the real model - every case with its domain and with domain "general".

Writes evidence/context_terms.md + .json: for each term, language and direction, the two outputs, what the context
changed (contextApplied), and whether the checks pass (domain output has an expected stem; general output has no
context change and none of the general_not stems).
    .venv\\Scripts\\python scripts/context_terms.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import api  # noqa: E402


def run_case(c: dict, backend=None, packs=None) -> dict:
    def go(domain):
        return api.translate({"text": c["text"], "sourceLanguage": c["src"], "targetLanguage": c["tgt"],
                              "context": {"domain": domain}}, backend=backend, packs=packs)
    dom, gen = go(c["domain"]), go("general")
    low = lambda s: s.lower()  # noqa: E731
    checks = {
        "domain output has the domain sense": any(low(e) in low(dom["text"]) for e in c["expect"]),
        "general: no context change": not any(s["contextApplied"] for s in gen["segments"]),
        "general keeps the everyday word": not any(low(e) in low(gen["text"]) for e in c["general_not"]),
        "context changed the output": dom["text"] != gen["text"] or c.get("already_right", False),
    }
    return {**c, "domainOut": dom["text"], "generalOut": gen["text"], "checks": checks,
            "applied": [f"{a['from']} -> {a['to']}" for s in dom["segments"] for a in s["contextApplied"]],
            "pass": all(checks.values())}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cases = json.loads((ROOT / "eval" / "context_terms.json").read_text(encoding="utf-8"))
    rows = [run_case(c) for c in cases]
    passed = sum(r["pass"] for r in rows)
    L = ["# Context contrast per term (I3)", "",
         f"`scripts/context_terms.py` on `eval/context_terms.json`: {passed}/{len(rows)} cases pass. Real IndicTrans2 "
         "200M, uncached. Each sentence is translated with its domain and with domain `general`.",
         "Checks: the domain output has the expected stem; general has no context change and keeps the everyday "
         "word; the two outputs differ (except cases marked already right: the bare model already reads them in the "
         "domain sense, the rule only guards other wordings).", "",
         "| case | domain | source | with domain | general | applied | result |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        failed = [k for k, v in r["checks"].items() if not v]
        L.append(f"| {r['id']} | {r['domain']} | {r['text']} | {r['domainOut']} | {r['generalOut']} | "
                 f"{'; '.join(r['applied'])} | {'pass' if r['pass'] else 'FAIL: ' + ', '.join(failed)} |")
    (ROOT / "evidence" / "context_terms.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (ROOT / "evidence" / "context_terms.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n",
                                                          encoding="utf-8")
    for r in rows:
        if not r["pass"]:
            print("FAIL", r["id"], [k for k, v in r["checks"].items() if not v], "|", r["domainOut"], "|", r["generalOut"])
    print(f"{passed}/{len(rows)} pass -> evidence/context_terms.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
