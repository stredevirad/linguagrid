"""Marker survival on MADLAD-400 3B (the shipped model): same 10 sentences as probe_markers.py (the NLLB study).

Run: .venv\\Scripts\\python evidence\\probe_markers_madlad.py   -> evidence/marker_survival_madlad.txt
Counts, per language, how many protected-token markers come back exactly once (raw, and after normalising localized
digits). Styles: [N] (our primary marker) and ZZNZZ (our retry marker), plus {N} for comparison.
"""
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.backends.madlad_ct2 import MadladCt2Backend  # noqa: E402

LANGS = ["hi", "ml", "ta", "ar", "sw"]
SENTS = [
    "Your site {0} generated {1} today, {2} below the expected output.",
    "Hello {0}, a technician will visit on {1}.",
    "{0} Clean the solar panels to recover lost output.",
    "Inverter {0} at {1} is offline since {2}.",
    "You saved {0} on electricity this week.",
    "Download language pack ({0}) to use offline.",
    "{0} open service requests need attention.",
    "Dust on the panels is reducing output by {0} per day.",
    "Your weekly report for {0} is ready. Open it in the {1} app.",
    "Call {0} if the inverter shows error {1}.",
]
DIGITS = str.maketrans("०१२३४५६७८९٠١٢٣٤٥٦٧٨٩൦൧൨൩൪൫൬൭൮൯௦௧௨௩௪௫௬௭௮௯", "0123456789" * 4)
STYLES = {
    "[0]": lambda i: f"[{i}]",
    "ZZ0ZZ": lambda i: f"ZZ{i}ZZ",
    "{0}": lambda i: f"{{{i}}}",
}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    b = MadladCt2Backend()
    lines = [f"Marker survival, MADLAD-400 3B int8 ({time.strftime('%Y-%m-%d %H:%M')}), "
             f"{len(SENTS)} sentences per language; a marker counts when it appears exactly once.",
             f"{'style':8} " + " ".join(f"{c:>10}" for c in LANGS) + "   total raw / normalized", ""]
    failures = []
    for name, mk in STYLES.items():
        tot = totn = n = 0
        cells = []
        for lang in LANGS:
            srcs, want = [], []
            for s in SENTS:
                k = len(re.findall(r"\{\d\}", s))
                srcs.append(re.sub(r"\{(\d)\}", lambda m: mk(int(m.group(1))), s))
                want.append([mk(i) for i in range(k)])
            outs = b.translate_batch(srcs, "en", lang)
            ok = okn = cnt = 0
            for src, o, w in zip(srcs, outs, want):
                on = o.translate(DIGITS)
                for m in w:
                    cnt += 1
                    ok += o.count(m) == 1
                    okn += on.count(m) == 1
                    if on.count(m) != 1 and name == "[0]":
                        failures.append(f"  {lang}: {src!r} -> {o!r}")
            cells.append(f"{okn:>4}/{cnt:<5}")
            tot += ok
            totn += okn
            n += cnt
        lines.append(f"{name:8} " + " ".join(f"{c:>10}" for c in cells) + f"   {tot}/{n} / {totn}/{n}")
    lines += ["", "[N] failures (the retry ladder in engine/pipeline.py handles these):"] + (failures or ["  none"])
    out = "\n".join(lines) + "\n"
    (ROOT / "evidence" / "marker_survival_madlad.txt").write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
