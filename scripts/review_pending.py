"""List the machine translations a native speaker has not reviewed yet, for the morning review.

Reads data/linguagrid.db (no model call):
  * every string of the field_app bundle in the language, unless every sentence of it has a HUMAN translation in
    the translation memory (seed_tm.csv or a UI edit);
  * every localized template (English and translated body side by side, as plain text lines).
Writes evidence/ml_review_pending.md (full) and evidence/hi_ta_review_pending.md (bundle strings only).
How to fix a line: App UI strings tab -> click the cell -> edit (saved as a human translation), or the
Glossary & Memory tab for a sentence; the fix wins over the model from then on.

Run: .venv\\Scripts\\python scripts\\review_pending.py [--db data/linguagrid.db]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import segment  # noqa: E402
from engine.bundles import BundleStore, flatten_strings, get_at, key_of  # noqa: E402
from engine.templates import NotLocalizedError, TemplateStore  # noqa: E402
from engine.tm import DEFAULT_DB, TranslationMemory  # noqa: E402

BUNDLE = "field_app"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ⏎ ")


def _human_reviewed(tm: TranslationMemory, text: str, lang: str) -> bool:
    if tm.lookup_human(text, "en", lang):
        return True
    sentences = [c.text for c in segment.split(text, "en") if c.is_sentence]
    return bool(sentences) and all(tm.lookup_human(s, "en", lang) for s in sentences)


def bundle_rows(db: Path, lang: str) -> list[tuple[str, str, str]]:
    tm, store = TranslationMemory(db), BundleStore(db)
    en, tgt = store.get(BUNDLE, "en"), store.get(BUNDLE, lang)
    if en is None or tgt is None:
        return []
    rows = []
    for path, text in flatten_strings(en.data):
        value = get_at(tgt.data, path)
        if isinstance(value, str) and not _human_reviewed(tm, text, lang):
            rows.append((key_of(path), text, value))
    return rows


def _plain(kind: str, body: str) -> list[str]:
    if kind in ("html", "form"):
        from bs4 import BeautifulSoup
        body = BeautifulSoup(body, "html.parser").get_text("\n")
    return [re.sub(r"\s+", " ", line).strip() for line in body.splitlines() if line.strip()]


def template_sections(db: Path, lang: str) -> list[str]:
    store = TemplateStore(db)
    out = []
    for t in store.list():
        if t.kind == "docx" or lang not in t.localized:
            continue
        try:
            body = store.version(t.id, lang)["body"]
        except NotLocalizedError:
            continue
        en_lines, tr_lines = _plain(t.kind, t.body), _plain(t.kind, body)
        out += [f"### Template: {t.name} ({t.kind})", "",
                "| # | English | Translation |", "|---|---|---|"]
        for i in range(max(len(en_lines), len(tr_lines))):
            e = en_lines[i] if i < len(en_lines) else ""
            r = tr_lines[i] if i < len(tr_lines) else ""
            out.append(f"| {i + 1} | {_cell(e)} | {_cell(r)} |")
        out.append("")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(DEFAULT_DB))
    args = ap.parse_args()
    db = Path(args.db)
    head = ["Machine translations made by MADLAD-400 (13 Dec 2026) that no human has reviewed yet. Lines with a human",
            "translation (data/seed_tm.csv or a UI edit) are left out. Fix a line in the App UI strings tab (click the",
            "cell) or in Glossary & Memory; a fix is stored as a human translation and wins from then on.", ""]

    ml = bundle_rows(db, "ml")
    lines = ["# Malayalam review pending", ""] + head + [f"## field_app strings ({len(ml)})", "",
                                                         "| # | key | English | Malayalam |", "|---|---|---|---|"]
    lines += [f"| {i} | `{k}` | {_cell(e)} | {_cell(m)} |" for i, (k, e, m) in enumerate(ml, 1)]
    lines += ["", "## Templates (line by line; the line pairing is approximate when the sentence count differs)",
              ""] + template_sections(db, "ml")
    (ROOT / "evidence" / "ml_review_pending.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    lines = ["# Hindi and Tamil review pending (field_app strings)", ""] + head
    counts = {}
    for lang, name in (("hi", "Hindi"), ("ta", "Tamil")):
        rows = bundle_rows(db, lang)
        counts[lang] = len(rows)
        lines += [f"## {name} ({len(rows)})", "", f"| # | key | English | {name} |", "|---|---|---|---|"]
        lines += [f"| {i} | `{k}` | {_cell(e)} | {_cell(m)} |" for i, (k, e, m) in enumerate(rows, 1)]
        lines.append("")
    (ROOT / "evidence" / "hi_ta_review_pending.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ml: {len(ml)} bundle strings pending; hi: {counts['hi']}; ta: {counts['ta']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
