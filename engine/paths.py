"""Where LinguaGrid keeps its files.

data/ holds everything a user can change (glossary.csv, seed_tm.csv, linguagrid.db). The repo root has starter copies
of glossary.csv and seed_tm.csv; the first time a file is needed and data/ does not have it, the starter is copied in.
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def data_file(name: str) -> Path:
    """Path of data/<name>; copies the starter file from the repo root first if data/ does not have it yet."""
    path = DATA_DIR / name
    starter = ROOT / name
    if not path.exists() and starter.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(starter, path)
    return path
