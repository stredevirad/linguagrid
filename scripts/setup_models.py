"""Download (or copy) the offline model LinguaGrid needs. Run once, while online. Safe to run again.

What it does, in plain words:
1. For each file of MADLAD-400 3B MT (int8 CTranslate2 conversion, Hugging Face repo
   SoybeanMilk/madlad400-3b-mt-ct2-int8_float16, pinned to one commit so the files can never change):
   skip it if it is already there with the right SHA-256; otherwise download it (resumes a broken download) or copy
   it from a folder you name with --offline-models (a USB stick, another clone), then check its SHA-256.
2. Puts everything in models/madlad400-3b-mt-ct2-int8/ (about 2.97 GB).

Usage:
  python scripts/setup_models.py                         # download from Hugging Face
  python scripts/setup_models.py --offline-models D:\\madlad400-3b-mt-ct2-int8   # copy, no network
  python scripts/setup_models.py --verify                # only check what is on disk

Only the Python standard library is used, so it works before the virtualenv exists.
Licences: MADLAD-400 weights Apache-2.0 (Google); this CTranslate2 conversion is tagged MIT. Both allow commercial use
and redistribution (THIRD_PARTY_LICENSES.md).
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
MADLAD_DIR = MODELS / "madlad400-3b-mt-ct2-int8"
HF_REPO = "SoybeanMilk/madlad400-3b-mt-ct2-int8_float16"
HF_REVISION = "9e4271d719749689f9b5e885f8206de8727be126"
BASE_URL = f"https://huggingface.co/{HF_REPO}/resolve/{HF_REVISION}/"

# name -> (size in bytes, sha256). model.bin and spiece.model hashes are the Hugging Face LFS ids (= sha256);
# the small files were hashed after download (13 Dec 2026). Only these four files are needed at runtime.
FILES: dict[str, tuple[int, str]] = {
    "model.bin": (2_949_874_427, "df0eb5ec1b781e7d979493715d81ab5ddc5afc86ed4ea6b010658a10bf8227bf"),
    "spiece.model": (4_427_844, "ef11ac9a22c7503492f56d48dce53be20e339b63605983e9f27d2cd0e0f3922c"),
    "config.json": (190, "a428c51cd35517554523b3c6b6974a5928bc35e82b130869a543566a34a83b93"),
    "shared_vocabulary.json": (5_477_099, "c327551ce3ca6efc7b437e11a267f79979893332dda8a1d146e2c950815193f8"),
}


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


def setup(offline_dir: Path | None = None, verify_only: bool = False) -> bool:
    """Make sure every model file is present and verified. Returns True when all are OK."""
    MADLAD_DIR.mkdir(parents=True, exist_ok=True)
    all_ok = True
    for name, (size, digest) in FILES.items():
        dest = MADLAD_DIR / name
        print(f"{name}: checking...", flush=True)
        if is_ok(dest, size, digest):
            print(f"{name}: OK (sha256 verified)")
            continue
        if verify_only:
            print(f"{name}: MISSING or WRONG")
            all_ok = False
            continue
        if offline_dir is not None:
            src = offline_dir / name
            if not src.exists():
                raise FileNotFoundError(f"{src} not found (--offline-models must point at the model folder)")
            print(f"{name}: copying from {offline_dir} ...", flush=True)
            shutil.copyfile(src, dest)
        else:
            print(f"{name}: downloading ({size / 1e6:,.1f} MB)...", flush=True)
            download(BASE_URL + name, dest, size)
        if not is_ok(dest, size, digest):
            bad = dest.with_name(dest.name + ".bad")
            dest.replace(bad)
            raise RuntimeError(f"{name}: checksum mismatch; moved to {bad.name}. Run again.")
        print(f"{name}: OK (sha256 verified)")
    return all_ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline-models", type=Path, default=None,
                    help="copy the model files from this folder instead of downloading")
    ap.add_argument("--verify", action="store_true", help="only check the files on disk; never download")
    args = ap.parse_args()
    ok = setup(args.offline_models, args.verify)
    if ok:
        print(f"Model ready in {MADLAD_DIR.relative_to(ROOT)}. Nothing else needs downloading at runtime.")
        return 0
    print("Model files missing or wrong: run without --verify (online) or with --offline-models <folder>.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
