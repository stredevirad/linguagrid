"""Download the offline models LinguaGrid needs (run once, while online).

What it does, in plain words:
1. Downloads the NLLB-200 distilled 600M int8 CTranslate2 model (a ~582 MB zip) and checks its SHA-256.
2. Unzips it into models/nllb-200-distilled-600M-int8/ (the folder must hold model.bin and sentencepiece.model).
3. Downloads fastText's tiny language-ID model lid.176.ftz into models/.
Anything that is already present is skipped, so it is safe to run again.

Only the Python standard library is used, so it works before the virtualenv exists.
Model files come from ymoslem/DesktopTranslator (MIT); NLLB weights are CC-BY-NC 4.0, lid.176 is CC-BY-SA 3.0.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"

NLLB_URL = ("https://github.com/ymoslem/DesktopTranslator/releases/download/models/"
            "NLLB-200_distilled_600M_int8_ct2.zip")
NLLB_SIZE = 582_009_597
NLLB_SHA256 = "7200fafd17973779a0f8aaeb0e09dda96b0e89d3bf07b65c26cecab7e4a42f1f"
NLLB_DIR = MODELS / "nllb-200-distilled-600M-int8"

LID_URL = "https://raw.githubusercontent.com/ymoslem/DesktopTranslator/main/utils/lid.176.ftz"
LID_PATH = MODELS / "lid.176.ftz"


def download(url: str, dest: Path, expected_size: int | None = None) -> None:
    """Stream `url` to `dest` with a simple text progress bar. Writes to a .part file first."""
    part = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "linguagrid-setup"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(part, "wb") as out:
        total = int(resp.headers.get("Content-Length") or expected_size or 0)
        done, start, last = 0, time.time(), 0.0
        while chunk := resp.read(1 << 20):
            out.write(chunk)
            done += len(chunk)
            now = time.time()
            if now - last > 0.5 or done == total:
                last = now
                mb, speed = done / 1e6, done / 1e6 / max(now - start, 1e-6)
                if total:
                    pct = done / total
                    bar = "#" * int(pct * 30)
                    print(f"\r  [{bar:<30}] {pct:6.1%} {mb:7.1f} MB  {speed:5.1f} MB/s", end="", flush=True)
                else:
                    print(f"\r  {mb:7.1f} MB  {speed:5.1f} MB/s", end="", flush=True)
        print()
    if expected_size is not None and part.stat().st_size != expected_size:
        raise RuntimeError(f"{dest.name}: got {part.stat().st_size} bytes, expected {expected_size}")
    part.replace(dest)


def sha256(path: Path) -> str:
    """Return the hex SHA-256 of a file, read in 1 MB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def setup_nllb() -> None:
    """Download, verify and unzip the NLLB model unless model.bin is already in place."""
    if (NLLB_DIR / "model.bin").exists() and (NLLB_DIR / "sentencepiece.model").exists():
        print(f"NLLB: already present in {NLLB_DIR.relative_to(ROOT)}")
        return
    zip_path = MODELS / "NLLB-200_distilled_600M_int8_ct2.zip"
    if not zip_path.exists():
        print("NLLB: downloading (582 MB)...")
        download(NLLB_URL, zip_path, NLLB_SIZE)
    print("NLLB: verifying SHA-256...")
    digest = sha256(zip_path)
    if digest != NLLB_SHA256:
        zip_path.unlink()
        raise RuntimeError(f"NLLB zip checksum mismatch ({digest}); deleted it, run again")
    print("NLLB: checksum OK, unzipping...")
    tmp = MODELS / "_unzip_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
    # The zip may contain the files at its root or inside one folder: find the folder holding model.bin.
    model_bins = list(tmp.rglob("model.bin"))
    if not model_bins:
        raise RuntimeError("model.bin not found inside the NLLB zip")
    src_dir = model_bins[0].parent
    shutil.rmtree(NLLB_DIR, ignore_errors=True)
    shutil.move(str(src_dir), str(NLLB_DIR))
    shutil.rmtree(tmp, ignore_errors=True)
    # Our code expects the SentencePiece file to be called sentencepiece.model.
    if not (NLLB_DIR / "sentencepiece.model").exists():
        spm_files = list(NLLB_DIR.glob("*.model"))
        if not spm_files:
            raise RuntimeError("no SentencePiece *.model file inside the NLLB folder")
        shutil.copy(spm_files[0], NLLB_DIR / "sentencepiece.model")
    zip_path.unlink()  # 582 MB we no longer need; the unzipped folder is what we use
    print(f"NLLB: ready in {NLLB_DIR.relative_to(ROOT)}")


def setup_lid() -> None:
    """Download fastText's language-ID model unless it is already there."""
    if LID_PATH.exists() and LID_PATH.stat().st_size > 100_000:
        print(f"lid.176.ftz: already present")
        return
    print("lid.176.ftz: downloading (~0.9 MB)...")
    download(LID_URL, LID_PATH)
    print("lid.176.ftz: ready")


def main() -> int:
    MODELS.mkdir(exist_ok=True)
    setup_nllb()
    setup_lid()
    print("All models ready. Nothing else needs downloading at runtime.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
