"""Download (or copy) the offline models LinguaGrid needs. Run once, while online. Safe to run again.

What it does, in plain words:
1. LinguaGrid uses IndicTrans2 distilled 200M (AI4Bharat, MIT licence) in CTranslate2 format, two models that are
   shared by every language pack (packs/assets.json):
     en-indic  English -> Malayalam / Hindi / Tamil   https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M
     indic-en  Malayalam / Hindi / Tamil -> English   https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-indic-en-dist-200M
   Each is pinned to one commit, so the files can never change.
2. For each file: skip it if it is already there with the right SHA-256; otherwise download it (resumes a broken
   download) or copy it from a folder you name with --offline-models, then check its SHA-256.
3. Puts them in models/indictrans2-en-indic-dist-200M-ct2/ and models/indictrans2-indic-en-dist-200M-ct2/
   (about 0.85 GB each, float weights; LinguaGrid quantises them to int8 in memory when loading - nothing on disk
   is modified, so no custom model artifact exists).

Usage:
  python scripts/setup_models.py                         # download from Hugging Face
  python scripts/setup_models.py --offline-models D:\\models   # copy, no network: D:\\models\\<asset folder>\\...
  python scripts/setup_models.py --verify                # only check what is on disk

Only the Python standard library is used, so it works before the virtualenv exists.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"

# asset id -> (local folder, HF repo, pinned revision, sub-folder in the repo, {file: (size, sha256)})
# Sizes and SHA-256 are the Hugging Face LFS metadata of the pinned revisions (checked 13 Dec 2026).
ASSETS: dict[str, dict] = {
    "en-indic": {
        "dir": "indictrans2-en-indic-dist-200M-ct2",
        "repo": "adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M",
        "revision": "ee04de9a86e42920ac310a0fe5a1505c85671b68",
        "subdir": "en-indic-200m-ct2/ctranslate2_model",
        "licence": "MIT",
        "files": {
            "config.json": (197, "10874b31f398169314575b99a04560b6d8944fba1c7a0d96eb89f7676bf08979"),
            "model.bin": (847_151_318, "2b4b4c195008f27e97f39be503f470b583c22fd670e67a9a886431df61348eba"),
            "source_vocabulary.json": (543_560, "66919522447d51be41250cc780c656e2ef495c403f96a7e4294dc36472524b8d"),
            "target_vocabulary.json": (4_531_604, "7f28e3f24fcd0a203eb307e8c56ac0b99350a6a1562c25b6e8ffd97d6016878c"),
            "vocab/model.SRC": (759_425, "3cedc5cbcc740369b76201942a0f096fec7287fee039b55bdb956f301235b914"),
            "vocab/model.TGT": (3_256_903, "ac9257c8e76b8b607705b959cc3d075656ea33032f7a974e467b8941df6e98d4"),
        },
    },
    "indic-en": {
        "dir": "indictrans2-indic-en-dist-200M-ct2",
        "repo": "adalat-ai/ct2-rotary-indictrans2-indic-en-dist-200M",
        "revision": "524aade4f724dccbc6cd5ffb5e3c5c832a2baee4",
        "subdir": "indic-en-200m-ct2/ctranslate2_model",
        "licence": "MIT",
        "files": {
            "config.json": (197, "10874b31f398169314575b99a04560b6d8944fba1c7a0d96eb89f7676bf08979"),
            "model.bin": (847_167_702, "a88c1c56918d267c4003279b2b3d4ed47f7e18a859d38ebb8491da6c422e4de8"),
            "source_vocabulary.json": (4_532_115, "26d1ba4b6e918bef2bdccf1e0370130a3d641d30f7a945898a00f56043a9d8ad"),
            "target_vocabulary.json": (543_196, "debadde275c3afb460bf97913d02959537a4e24350376b93f1cba878e3661453"),
            "vocab/model.SRC": (3_256_903, "ac9257c8e76b8b607705b959cc3d075656ea33032f7a974e467b8941df6e98d4"),
            "vocab/model.TGT": (759_425, "3cedc5cbcc740369b76201942a0f096fec7287fee039b55bdb956f301235b914"),
        },
    },
}


def asset_dir(asset_id: str) -> Path:
    return MODELS / ASSETS[asset_id]["dir"]


def asset_url(asset_id: str, name: str) -> str:
    a = ASSETS[asset_id]
    return f"https://huggingface.co/{a['repo']}/resolve/{a['revision']}/{a['subdir']}/{name}"


def sha256(path: Path) -> str:
    """Return the hex SHA-256 of a file, read in 1 MB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def is_ok(path: Path, size: int, digest: str, check_hash: bool = True) -> bool:
    """True if the file exists with the expected size (and SHA-256)."""
    if not path.exists() or path.stat().st_size != size:
        return False
    return not check_hash or sha256(path) == digest


def download(url: str, dest: Path, size: int) -> None:
    """Stream `url` to `dest` with a progress bar. Resumes from a .part file left by a broken download."""
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "linguagrid-setup"}
    if 0 < have < size:
        headers["Range"] = f"bytes={have}-"
    elif have >= size:
        part.unlink()
        have = 0
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        if have and resp.status != 206:  # the server ignored the Range header: start again
            have = 0
        with open(part, "ab" if have else "wb") as out:
            done, start, last = have, time.time(), 0.0
            while chunk := resp.read(1 << 20):
                out.write(chunk)
                done += len(chunk)
                now = time.time()
                if now - last > 0.5 or done == size:
                    last = now
                    pct = done / size
                    speed = (done - have) / 1e6 / max(now - start, 1e-6)
                    print(f"\r  [{'#' * int(pct * 30):<30}] {pct:6.1%} {done / 1e6:8.1f} MB  {speed:5.1f} MB/s",
                          end="", flush=True)
    print()
    if part.stat().st_size != size:
        raise RuntimeError(f"{dest.name}: got {part.stat().st_size} bytes, expected {size}; run again to resume")
    part.replace(dest)


def setup(offline_dir: Path | None = None, verify_only: bool = False, assets: list[str] | None = None) -> bool:
    """Make sure every model file of the chosen assets (default: all) is present and verified."""
    all_ok = True
    for asset_id in assets or list(ASSETS):
        base = asset_dir(asset_id)
        for name, (size, digest) in ASSETS[asset_id]["files"].items():
            dest = base / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            label = f"{asset_id}/{name}"
            print(f"{label}: checking...", flush=True)
            if is_ok(dest, size, digest):
                print(f"{label}: OK (sha256 verified)")
                continue
            if verify_only:
                print(f"{label}: MISSING or WRONG")
                all_ok = False
                continue
            if offline_dir is not None:
                src = offline_dir / ASSETS[asset_id]["dir"] / name
                if not src.exists():
                    raise FileNotFoundError(f"{src} not found (--offline-models must contain the asset folders)")
                print(f"{label}: copying from {offline_dir} ...", flush=True)
                shutil.copyfile(src, dest)
            else:
                print(f"{label}: downloading ({size / 1e6:,.1f} MB)...", flush=True)
                download(asset_url(asset_id, name), dest, size)
            if not is_ok(dest, size, digest):
                bad = dest.with_name(dest.name + ".bad")
                dest.replace(bad)
                raise RuntimeError(f"{label}: checksum mismatch; moved to {bad.name}. Run again.")
            print(f"{label}: OK (sha256 verified)")
    return all_ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline-models", type=Path, default=None,
                    help="copy the model folders from this folder (it contains the asset folders) instead of downloading")
    ap.add_argument("--verify", action="store_true", help="only check the files on disk; never download")
    ap.add_argument("--asset", action="append", choices=list(ASSETS), help="only this asset (repeatable)")
    args = ap.parse_args()
    ok = setup(args.offline_models, args.verify, args.asset)
    if ok:
        print("Models ready in models/. Nothing else needs downloading at runtime.")
        return 0
    print("Model files missing or wrong: run without --verify (online) or with --offline-models <folder>.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
