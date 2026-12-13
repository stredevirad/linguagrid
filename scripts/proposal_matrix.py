"""I4: every starter-kit template x every customer x en/ml/hi with the REAL model, plus the fuzz variations.

Localizes the 5 templates into ml and hi in a temporary store (one batched model call per template and language),
then renders 5 x 10 x 3 = 150 proposals with the model forbidden, and checks each one: no {{...}} left, literals
unchanged, totals recomputed independently (Decimal, HALF-UP, 2 places) equal to the numbers and to the formatted
strings, battery_inspection rows only with a battery. Then renders the fuzzed inputs of tests/test_i4_*.py and lists
the issues each one shows. Writes evidence/proposal_matrix.md.
    .venv\\Scripts\\python scripts/proposal_matrix.py
"""
from __future__ import annotations

import os

import copy
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import pipeline, proposals  # noqa: E402
from engine.packs import manager  # noqa: E402
from tests.test_i4_proposal_robustness import FUZZ, all_text, amount, base, expected  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    packs = manager()
    store = proposals.ProposalStore(root=Path(tempfile.mkdtemp()) / "proposals")
    templates, customers = store.templates(), store.customers()
    L = ["# Proposal robustness (I4, real model)", "",
         f"`scripts/proposal_matrix.py`, {time.strftime('%Y-%m-%d %H:%M')}. Temporary store (no personal data).", "",
         "## Localize (real IndicTrans2 200M, one batched call per template and language)", "",
         "| template | lang | strings | drafted labels | model ms |", "|---|---|---|---|---|"]
    for t in templates.values():
        for loc in ("ml", "hi"):
            r = proposals.localize(t, loc, store, packs=packs)
            L.append(f"| {t['templateId']} | {loc} | {len(r['translated'])} | {len(r['draftedLabels'])} | "
                     f"{r['metrics']['inferenceMs'] if r['metrics'] else 0} |")
    real_get = pipeline.get_backend
    pipeline.get_backend = lambda *a, **k: (_ for _ in ()).throw(AssertionError("render used the model"))
    fails, n, t0 = [], 0, time.perf_counter()
    for t in templates.values():
        literals = {v["source"] for k, v in t["variables"].items() if v.get("type") == "literal"
                    and any(f"{{{{{k}}}}}" in s for s in proposals.source_strings(t).values())}
        for c in customers.values():
            exp = expected(c)
            for loc in ("en", "ml", "hi"):
                variant = None if loc == "en" else store.variant(t["templateId"], loc, proposals.source_version(t))
                out = proposals.render(t, c, loc, variant, {} if loc == "en" else store.dictionary(loc, packs),
                                       store.english_labels())
                text, n = all_text(out), n + 1
                tot = next(b for b in out["blocks"] if b["type"] == "totals")
                table = next((b for b in out["blocks"] if b["type"] == "table"), None)
                problems = (["{{ left"] if "{{" in text else []) + \
                    [f"literal {x} changed" for x in literals if str(c[x]) not in text] + \
                    [f"{x['key']} {x['value']} != {exp[x['key']]}" for x in tot["lines"]
                     if amount(x["value"]) != exp[x["key"]]] + \
                    (["table rows"] if table and [amount(r[-1]) for r in table["rows"]] != exp["lines"] else [])
                if problems:
                    fails.append(f"{t['templateId']} / {c['customerId']} / {loc}: {', '.join(problems)}")
    ms = (time.perf_counter() - t0) * 1000
    L += ["", f"## Render matrix: {n - len(fails)}/{n} pass (5 templates x 10 customers x en/ml/hi)", "",
          f"Model forbidden during rendering (0 model calls); {ms:.0f} ms for all {n} renders "
          f"({ms / n:.1f} ms each)."]
    L += [f"- FAIL {f}" for f in fails]
    L += ["", "## Fuzzed inputs (annual_maintenance + DEMO-C-006 base): none crashed", "",
          "| variation | lang | issues shown | total |", "|---|---|---|---|"]
    for name, (mutate, _) in FUZZ.items():
        t, c = base(store)
        mutate(t, c)
        for loc in ("en", "ml", "hi"):
            variant = None if loc == "en" else store.variant(t["templateId"], loc, proposals.source_version(t))
            out = proposals.render(t, c, loc, variant, {} if loc == "en" else store.dictionary(loc, packs),
                                   store.english_labels())
            total = next(x["value"] for b in out["blocks"] if b["type"] == "totals" for x in b["lines"]
                         if x["key"] == "total")
            kinds = sorted({i["type"] for i in out["issues"]}) or ["(none - nothing is wrong)"]
            L.append(f"| {name} | {loc} | {', '.join(kinds)} | {total} |")
    pipeline.get_backend = real_get
    out = ROOT / "evidence" / f"{os.environ.get('PROPOSAL_MATRIX_OUT', 'proposal_matrix')}.md"  # a re-run gets a new name
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{n - len(fails)}/{n} renders pass; {out.relative_to(ROOT)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
