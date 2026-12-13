"""Export the "phone pack": everything the phone page (/m) shows, as plain static JSON files. No model call.

Why: the rules allow a local static file server but forbid it from running AI inference. So the phone never asks
the laptop to translate anything; it downloads files that were localized earlier on the laptop (desktop app or
scripts/prepare_demo.py) and keeps them in localStorage, so it works with the cable pulled.

Writes data/phone-pack/ (outside web/dist, so `npm run build` cannot wipe it; scripts/serve_phone.py serves it at
/phone-pack/):
  pack.json                 everything /m needs in one file: {build, savedAt, languages, bundles, templates}
  bundles/<lang>.json       the field_app bundle per language - i18next / React Native JSON, ready for an app
  manifest.json             build stamp, file list, counts

Usage: .venv\\Scripts\\python scripts\\export_phone_pack.py [--db data/linguagrid.db] [--out data/phone-pack]
The desktop app's App UI strings tab has an "Export phone pack" button that runs the same function.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import langs  # noqa: E402
from engine.bundles import BundleStore  # noqa: E402
from engine.templates import NotLocalizedError, TemplateStore  # noqa: E402
from engine.tm import DEFAULT_DB  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "phone-pack"
BUNDLE = "field_app"


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              timeout=5).stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def export(db_path: Path | str = DEFAULT_DB, out_dir: Path | str = DEFAULT_OUT) -> dict:
    """Write the phone pack and return {dir, bundles, templates, build}."""
    out = Path(out_dir)
    (out / "bundles").mkdir(parents=True, exist_ok=True)
    build = f"{time.strftime('%Y-%m-%d %H:%M')} · {_commit()}"

    bundles = {}
    store = BundleStore(db_path)
    for code in langs.CODES:
        b = store.get(BUNDLE, code)
        if b is not None:
            bundles[code] = b.data
            (out / "bundles" / f"{code}.json").write_text(json.dumps(b.data, ensure_ascii=False, indent=2),
                                                          encoding="utf-8")

    templates = []
    tstore = TemplateStore(db_path)
    for t in tstore.list():
        if t.kind == "docx":  # Word templates are files to download, not something to read on a phone screen
            continue
        renders = {}
        for code in [t.src, *t.localized]:
            try:
                r = tstore.render(t.id, code)  # the template's own example values; no model call
            except NotLocalizedError:
                continue
            renders[code] = {"dir": r["dir"], "body": r["body"]}
        templates.append({"id": t.id, "name": t.name, "kind": t.kind, "renders": renders})

    languages = [{"code": l.code, "name": l.name, "native": l.native, "rtl": l.rtl} for l in langs.LANGUAGES.values()]
    pack = {"build": build, "savedAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "languages": languages,
            "bundles": bundles, "templates": templates}
    (out / "pack.json").write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
    files = ["pack.json"] + [f"bundles/{c}.json" for c in bundles]
    (out / "manifest.json").write_text(json.dumps({"build": build, "files": files, "bundles": len(bundles),
                                                   "templates": len(templates)}, indent=2), encoding="utf-8")
    return {"dir": str(out), "bundles": len(bundles), "templates": len(templates), "build": build}


def main() -> int:
    ap = argparse.ArgumentParser(description="Export the static phone pack (no model call).")
    ap.add_argument("--db", default=str(DEFAULT_DB))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    r = export(args.db, args.out)
    print(f"Phone pack written to {r['dir']}: {r['bundles']} bundles, {r['templates']} templates (build {r['build']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
