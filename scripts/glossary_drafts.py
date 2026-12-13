"""Fill the empty preferredTranslations of packs/<locale>/glossary.json with DRAFTS made by the engine (offline),
mark them reviewStatus "draft", and write evidence/glossary_review_pending.md for a native speaker to check.

Never overwrites a non-empty preferredTranslation (a reviewed term stays as it is). preserveExact terms (kW, kWh, SOC)
are copied unchanged. Then rebuilds the pack manifests (SHA-256) and re-imports the packs into data/packs/installed.

    .venv\\Scripts\\python scripts\\glossary_drafts.py [ml hi ta]
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import api  # noqa: E402
from engine.packs import manager  # noqa: E402


def main(locales: list[str]) -> int:
    report = ["# Glossary drafts awaiting native review", "",
              "Made offline by IndicTrans2 200M through engine/api.translate_texts (context: the term's first domain).",
              "Status `draft` in packs/<locale>/glossary.json (`reviewStatus`). Edit them in the Packs tab "
              "(glossary.json) or in the file, then set the status to `approved`.", ""]
    for loc in locales:
        path = ROOT / "packs" / loc / "glossary.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        todo = [t for t in data["terms"] if not (t.get("preferredTranslations") or {}).get(loc)]
        texts = [t["term"] for t in todo if not t.get("preserveExact")]
        out = api.translate_texts(texts, "en", loc, {"domain": "solar"}, packs=manager())["items"] if texts else []
        drafts = iter(out)
        report += [f"## {loc}", "", "| term | definition | draft |", "|---|---|---|"]
        for t in todo:
            value = t["term"] if t.get("preserveExact") else next(drafts)["text"].rstrip(".।")
            t.setdefault("preferredTranslations", {})[loc] = value
            t.setdefault("reviewStatus", {})[loc] = "draft"
            report.append(f"| {t['term']} | {t.get('definition', '')} | {value} |")
        report.append("")
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"{loc}: {len(todo)} drafts")
    (ROOT / "evidence" / "glossary_review_pending.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    py = sys.executable
    subprocess.run([py, str(ROOT / "scripts" / "build_packs.py")], check=True)
    for loc in locales:
        subprocess.run([py, "-m", "engine.packs", "import", str(ROOT / "packs" / loc)], check=True, cwd=ROOT,
                       stdout=subprocess.DEVNULL)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["ml", "hi", "ta"]))
