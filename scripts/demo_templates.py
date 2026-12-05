"""Localize the three sample templates once (real model, shared TM and glossary), then fill them in all six
languages with the Kochi example values. Writes evidence/p4_templates/<template>.<lang>.<md|html> and
evidence/p4_templates/timings.txt.

Run: .venv\\Scripts\\python scripts\\demo_templates.py            (localizes only what is not localized yet)
     .venv\\Scripts\\python scripts\\demo_templates.py --relocalize (translate every template again)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import langs  # noqa: E402
from engine.templates import get_template_store  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "evidence" / "p4_templates"
EXT = {"markdown": "md", "html": "html", "form": "html"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    store = get_template_store()
    lines = []
    for t in store.list():
        if t.kind == "docx":
            continue
        todo = [lang for lang in langs.CODES if lang != t.src and ("--relocalize" in sys.argv or lang not in t.localized)]
        start = time.perf_counter()
        results = store.localize(t.id, todo) if todo else {}
        localize_s = time.perf_counter() - start
        issues = {lang: len(r["issues"]) for lang, r in results.items()}

        start = time.perf_counter()
        rendered = {lang: store.render(t.id, lang) for lang in langs.CODES}
        render_s = time.perf_counter() - start
        slug = t.name.lower().replace(" ", "_")
        for lang, r in rendered.items():
            (OUT / f"{slug}.{lang}.{EXT[t.kind]}").write_text(r["body"], encoding="utf-8")
        lines.append(f"{t.name}: localized {todo or 'nothing (already done)'} in {localize_s:.1f} s, issues {issues}; "
                     f"rendered 6 languages in {render_s * 1000:.0f} ms; missing values: "
                     f"{sorted({m for r in rendered.values() for m in r['missing']})}")
    (OUT / "timings.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"written to {OUT}")


if __name__ == "__main__":
    main()
