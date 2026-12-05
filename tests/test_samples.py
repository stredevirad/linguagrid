"""The web UI's "Load sample" buttons read sample_content/ directly, so these files must stay in step with the
sentences the human seed TM (data/seed_tm.csv) was written for."""
from pathlib import Path

from scripts.compare_modes import SENTENCES

ROOT = Path(__file__).resolve().parent.parent


def test_translate_demo_matches_compare_modes():
    """sample_content/translate_demo.txt (Translate tab sample) = scripts/compare_modes.py SENTENCES, one per line."""
    lines = (ROOT / "sample_content" / "translate_demo.txt").read_text(encoding="utf-8").splitlines()
    assert lines == SENTENCES
