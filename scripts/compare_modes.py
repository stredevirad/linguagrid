"""Raw model (MADLAD) vs no_glossary vs full LinguaGrid, side by side, for the solar-jargon sentences.

For every target language and sentence it prints three rows:
  raw          what the bare model does (mode=raw)
  no_glossary  masking + quirk fixes + retry ladder, but no glossary and no memory
  full         everything: glossary rewrites / do-not-translate / replace rules + translation memory
               ([rung, confidence] after the text; confidence = back-translation chrF, see engine/quality.py)

The full column uses a FRESH temporary translation memory with data/seed_tm.csv loaded, so it shows the human
corrections from the native review and never a stale cached machine answer.

A last section lists every Hindi line that ends in an ASCII "." instead of the danda "।", per mode (input for a
possible post-fix rule; see PROGRESS.md).

Usage: .venv\\Scripts\\python scripts\\compare_modes.py      (writes evidence/compare_modes.txt)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import langs  # noqa: E402
from engine.backends.indictrans2_ct2 import IndicTrans2Backend as MadladCt2Backend  # noqa: E402
from engine.glossary import get_glossary  # noqa: E402
from engine.paths import data_file  # noqa: E402
from engine.pipeline import MODES, localize_batch  # noqa: E402
from engine.tm import TranslationMemory  # noqa: E402
from scripts.measure_p1 import SENTENCES as PROBE_SENTENCES  # noqa: E402

TARGETS = ["hi", "ml", "ta", "ar", "sw"]
# One sentence per row, so a correction from the review can be stored as an exact TM entry for that sentence.
SENTENCES = [
    # evidence/probe_jargon.py (the 2nd and 4th are the hand-rewritten English from the evidence run)
    "Your plant yield dropped because of soiling on string 3.",
    "Your plant energy output dropped because of dust on the panels of panel string 3.",
    "Raise a ticket under your AMC.",
    "Raise a service request under your annual maintenance contract.",
    # the {{customer}} sentence from the P1 tests, split into its two sentences
    "Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.",
    "A technician will visit on %s.",
    # the other two jargon lines from tests/test_pipeline.py ("generation" in hi/ar, brand name + inverter in ml/ar)
    "Clean the solar panels to recover lost generation.",
    "SolYield detected a fault on your inverter.",
    # control: a bare "generation" must NOT be rewritten
    "Weekly report generation is scheduled for Monday.",
]


def flags(r: dict) -> str:
    """Short note after a row: where the answer came from, and anything the UI would colour."""
    bits = []
    if r["rung"] not in ("raw", "primary"):
        bits.append(r["rung"])
    if r.get("memory_origin") == "human":
        bits.append("human")
    if r["confidence"] is not None:
        bits.append(f"conf {r['confidence']}")
    bits += [i["type"] for i in r["issues"] if i["type"] != "fallback_split"]
    return f"   [{', '.join(bits)}]" if bits else ""


def run_all(backend, sentences: list[str], tm: TranslationMemory, lang: str) -> dict[str, list[dict]]:
    return {mode: localize_batch(sentences, "en", lang, mode, backend=backend, tm=tm, confidence=mode == "full")
            for mode in MODES}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    backend = MadladCt2Backend()
    glossary = get_glossary()
    with tempfile.TemporaryDirectory() as tmp:
        tm = TranslationMemory(Path(tmp) / "compare.db")
        seeded = tm.import_csv(data_file("seed_tm.csv"))
        lines = [f"Raw model vs no_glossary vs full LinguaGrid. Model: {backend.name}. "
                 f"Glossary {glossary.version} ({len(glossary.rules)} rules). Seed TM: {seeded} human entries.", ""]
        hindi = {}
        for lang in TARGETS:
            results = run_all(backend, SENTENCES, tm, lang)
            lines.append(f"== {lang} ({langs.get(lang).name}) " + "=" * 80)
            for i, sentence in enumerate(SENTENCES):
                lines.append(f"[{i + 1}] {sentence}")
                for mode in MODES[::-1]:  # raw, no_glossary, full
                    r = results[mode][i]
                    lines.append(f"    {mode:<12} {r['text']}{flags(r)}")
                lines.append("")
            if lang == "hi":
                hindi = {mode: list(zip(SENTENCES, rs)) for mode, rs in results.items()}

        # Hindi sentence endings: the review sentences plus the 10 P1 probe sentences, every mode
        extra = run_all(backend, PROBE_SENTENCES, tm, "hi")
        lines.append("== Hindi lines ending in ASCII '.' instead of the danda '।' " + "=" * 50)
        for mode in MODES[::-1]:
            rows = hindi[mode] + list(zip(PROBE_SENTENCES, extra[mode]))
            dot = [(s, r["text"]) for s, r in rows if r["text"].rstrip().endswith(".")]
            danda = sum(r["text"].rstrip().endswith("।") for _, r in rows)
            lines.append(f"-- {mode}: {len(dot)} of {len(rows)} end in '.', {danda} in '।', "
                         f"{len(rows) - len(dot) - danda} in something else")
            lines += [f"    {text}\n        <- {s}" for s, text in dot]
        lines.append("")

    report = "\n".join(lines)
    print(report)
    (ROOT / "evidence" / "compare_modes.txt").write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
