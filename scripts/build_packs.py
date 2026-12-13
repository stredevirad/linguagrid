"""Build the distributable language packs in packs/ (run after changing a pack's glossary or categories).

For each locale (ml, hi, ta) it writes packs/<locale>/pack.json: language, directions, version, dependencies (model
asset ids), the glossary and categories files with their size and SHA-256, the model/tokenizer paths per direction
and the licences. packs/assets.json lists the two shared IndicTrans2 model assets ONCE (sizes, SHA-256, URLs,
revisions, licence) - straight from scripts/setup_models.py, so there is one source of truth.

First run only (--from-kit <starter kit folder>): copies the starter kit's packs/<locale>/glossary.json and
categories.json into packs/<locale>/ (the kit files themselves are never modified).

    python scripts/build_packs.py
    python scripts/build_packs.py --from-kit event_docs/starter_kit/SolYield_Two_Phase_Translation_Starter_Kit
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.domain_seed import domains_file  # noqa: E402
from scripts.setup_models import ASSETS  # noqa: E402

PACKS = ROOT / "packs"
LOCALES = {
    "ml": ("Malayalam", "മലയാളം", "mal_Mlym"),
    "hi": ("Hindi", "हिन्दी", "hin_Deva"),
    "ta": ("Tamil", "தமிழ்", "tam_Taml"),
}
PACK_VERSION = "1.0.0"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def assets_manifest() -> dict:
    out = []
    for asset_id, a in ASSETS.items():
        files = [{"path": f"{a['dir']}/{name}", "sizeBytes": size, "sha256": digest,
                  "url": f"https://huggingface.co/{a['repo']}/resolve/{a['revision']}/{a['subdir']}/{name}"}
                 for name, (size, digest) in a["files"].items()]
        out.append({
            "id": asset_id,
            "name": f"IndicTrans2 distilled 200M ({asset_id}), CTranslate2",
            "upstream": "ai4bharat/indictrans2-" + asset_id + "-dist-200M",
            "repo": f"https://huggingface.co/{a['repo']}",
            "revision": a["revision"],
            "licence": a["licence"],
            "format": "CTranslate2 (float weights on disk; int8 quantisation applied in memory at load time)",
            "installDir": f"models/{a['dir']}",
            "model": f"models/{a['dir']}/model.bin",
            "tokenizer": {"source": f"models/{a['dir']}/vocab/model.SRC", "target": f"models/{a['dir']}/vocab/model.TGT"},
            "sizeBytes": sum(f["sizeBytes"] for f in files),
            "files": files,
        })
    return {"schemaVersion": 1, "note": "Shared model assets, installed once and reused by every Indic pack. "
            "A pack lists the asset ids it needs in 'dependencies'.", "assets": out}


def pack_manifest(locale: str) -> dict:
    name, native, tag = LOCALES[locale]
    folder = PACKS / locale
    resources = {}
    for fname in ("glossary.json", "categories.json", "domains.json"):
        p = folder / fname
        resources[fname] = {"sizeBytes": p.stat().st_size, "sha256": sha256(p)}
    assets = {a["id"]: a for a in assets_manifest()["assets"]}

    def model(direction: str, asset_id: str, src_tag: str, tgt_tag: str) -> dict:
        a = assets[asset_id]
        return {"asset": asset_id, "model": a["model"], "tokenizer": a["tokenizer"], "sourceTag": src_tag,
                "targetTag": tgt_tag, "scriptUnification": locale != "hi"}

    return {
        "schemaVersion": 1,
        "locale": locale,
        "name": name,
        "nativeName": native,
        "version": PACK_VERSION,
        "directions": [f"en-{locale}", f"{locale}-en"],
        "dependencies": ["en-indic", "indic-en"],
        "glossary": "glossary.json",
        "categories": "categories.json",
        "domains": "domains.json",
        "resources": resources,
        "models": {f"en-{locale}": model(f"en-{locale}", "en-indic", "eng_Latn", tag),
                   f"{locale}-en": model(f"{locale}-en", "indic-en", tag, "eng_Latn")},
        "sizes": {"packFilesBytes": sum(r["sizeBytes"] for r in resources.values()),
                  "sharedModelAssetsBytes": sum(assets[i]["sizeBytes"] for i in ("en-indic", "indic-en"))},
        "licences": {"pack data": "Starter-kit seed terms + LinguaGrid drafts (fictional sample data)",
                     "models": "MIT (IndicTrans2, AI4Bharat; CTranslate2 conversion by adalat-ai)"},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-kit", type=Path, help="copy glossary.json + categories.json from the starter kit first")
    args = ap.parse_args()
    PACKS.mkdir(exist_ok=True)
    for locale in LOCALES:
        (PACKS / locale).mkdir(exist_ok=True)
        if args.from_kit:
            for fname in ("glossary.json", "categories.json"):
                shutil.copyfile(args.from_kit / "packs" / locale / fname, PACKS / locale / fname)
        dom = PACKS / locale / "domains.json"
        if not dom.exists():  # seed once; later edits in the pack are kept
            dom.write_bytes((json.dumps(domains_file(locale), ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        (PACKS / locale / "pack.json").write_text(json.dumps(pack_manifest(locale), ensure_ascii=False, indent=2)
                                                  + "\n", encoding="utf-8")
        print(f"packs/{locale}/pack.json written")
    (PACKS / "assets.json").write_text(json.dumps(assets_manifest(), indent=2) + "\n", encoding="utf-8")
    print("packs/assets.json written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
