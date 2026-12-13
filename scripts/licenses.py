"""Write THIRD_PARTY_LICENSES.md: every model, font, Python package and npm package LinguaGrid ships or runs with.

Reads only local metadata (installed .venv packages via importlib.metadata, web/node_modules/*/package.json), so it
works offline. Python packages: everything in requirements-lock.txt. npm: the production dependencies of
web/package.json and everything they pull in (devDependencies such as Vite are build tools, not shipped; they are
listed separately with their licence).

A licence is flagged "CHECK" when it is not one of the known permissive / weak-copyleft licences that allow
commercial use and redistribution.

Run: .venv\\Scripts\\python scripts\\licenses.py
"""
from __future__ import annotations

import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
OK_PATTERNS = ["MIT", "BSD", "Apache", "ISC", "PSF", "Python Software Foundation", "MPL", "Mozilla Public License",
               "Unlicense", "0BSD", "CC0", "OFL", "Zlib", "HPND", "LGPL", "Public Domain", "BlueOak"]

# Hand-checked rows: things that are not pip/npm packages, or whose metadata is missing/unclear.
MANUAL = [
    ("Model", "IndicTrans2 distilled 200M en-indic + indic-en (AI4Bharat) - weights", "MIT",
     "https://github.com/AI4Bharat/IndicTrans2"),
    ("Model", "CTranslate2 conversions: adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M @ ee04de9, "
              "adalat-ai/ct2-rotary-indictrans2-indic-en-dist-200M @ 524aade", "MIT",
     "https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M"),
    ("Font", "Noto Sans, Noto Sans Arabic/Devanagari/Malayalam/Tamil (@fontsource packages)", "OFL-1.1",
     "https://github.com/notofonts"),
    ("Web asset", "Swagger UI copy in server/static/swagger (dev-only /docs page)", "Apache-2.0",
     "https://github.com/swagger-api/swagger-ui"),
    ("Code ideas", "ymoslem/DesktopTranslator (CTranslate2 + SentencePiece loading, Indic splitting ideas)", "MIT",
     "https://github.com/ymoslem/DesktopTranslator"),
    ("Runtime", "Microsoft Edge WebView2 Runtime (preinstalled on Windows 11; used by pywebview)",
     "Microsoft software licence - free to use and redistribute with apps",
     "https://developer.microsoft.com/microsoft-edge/webview2/"),
    ("Data", "indic-nlp-library resources (sentence splitting rules, bundled in the package)", "MIT",
     "https://github.com/anoopkunchukuttan/indic_nlp_library"),
]
# Packages whose metadata has no usable licence string; checked by hand on PyPI / GitHub.
PY_OVERRIDES = {
    "pythonnet": "MIT", "clr_loader": "MIT", "ctranslate2": "MIT", "sentencepiece": "Apache-2.0",
    "indic-nlp-library": "MIT", "morfessor": "BSD-2-Clause", "numpy": "BSD-3-Clause", "regex": "Apache-2.0",
    "proxy_tools": "MIT",
    # docutils: the package is public domain; a few optional extras carry BSD / GPL notices. It only arrives as a
    # documentation-build dependency of indic-nlp-library (via Sphinx) and LinguaGrid never imports it.
    "docutils": "Public Domain (optional extras BSD/GPL; never imported by LinguaGrid - Sphinx dep of indic-nlp)", "pywebview": "BSD-3-Clause", "typing_extensions": "PSF-2.0", "certifi": "MPL-2.0",
}


def ok(lic: str) -> bool:
    return any(p.lower() in lic.lower() for p in OK_PATTERNS) and not re.search(r"\bNC\b|NonCommercial|\bND\b|\bGPL",
                                                                                lic.replace("LGPL", ""))


def py_license(dist: metadata.Distribution) -> str:
    name = dist.metadata["Name"]
    if name in PY_OVERRIDES or name.lower() in PY_OVERRIDES:
        return PY_OVERRIDES.get(name, PY_OVERRIDES.get(name.lower()))
    expr = dist.metadata.get("License-Expression")
    if expr:
        return expr
    lic = (dist.metadata.get("License") or "").strip()
    if lic and len(lic) < 80 and "\n" not in lic:
        return lic
    classifiers = [c.split("::")[-1].strip() for c in dist.metadata.get_all("Classifier") or []
                   if c.startswith("License ::")]
    return "; ".join(classifiers) or (lic.splitlines()[0][:80] if lic else "UNKNOWN")


def python_rows() -> list[tuple[str, str, str]]:
    wanted = [line.split("==")[0].strip() for line in (ROOT / "requirements-lock.txt").read_text().splitlines()
              if "==" in line]
    rows = []
    for name in sorted(wanted, key=str.lower):
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            rows.append((name, "?", "NOT INSTALLED"))
            continue
        rows.append((dist.metadata["Name"], dist.version, py_license(dist)))
    return rows


def npm_tree(names: list[str]) -> dict[str, tuple[str, str]]:
    """name -> (version, licence) for names and all their dependencies (from web/node_modules)."""
    seen: dict[str, tuple[str, str]] = {}
    todo = list(names)
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        pj = WEB / "node_modules" / name / "package.json"
        if not pj.exists():
            continue
        data = json.loads(pj.read_text(encoding="utf-8"))
        lic = data.get("license") or data.get("licenses") or "UNKNOWN"
        if isinstance(lic, dict):
            lic = lic.get("type", "UNKNOWN")
        if isinstance(lic, list):
            lic = " OR ".join(x.get("type", "?") if isinstance(x, dict) else str(x) for x in lic)
        seen[name] = (data.get("version", "?"), str(lic))
        todo.extend((data.get("dependencies") or {}).keys())
    return seen


def main() -> int:
    pkg = json.loads((WEB / "package.json").read_text(encoding="utf-8"))
    prod = npm_tree(list(pkg.get("dependencies", {})))
    dev = {n: v for n, v in npm_tree(list(pkg.get("devDependencies", {}))).items() if n not in prod}
    py = python_rows()

    flagged = []
    out = ["# Third-party licences", "",
           "Generated by `scripts/licenses.py` from local package metadata (offline), plus hand-checked rows for",
           "models, fonts and assets. Rule we must meet: \"Models, voice assets and dependencies must permit the",
           "intended commercial use and redistribution.\" ✓ = permissive or weak-copyleft licence that allows both.", "",
           "## Models, fonts, assets, code ideas (hand-checked)", "",
           "| Kind | What | Licence | Commercial use | Redistribution | Link |", "|---|---|---|---|---|---|"]
    for kind, what, lic, link in MANUAL:
        out.append(f"| {kind} | {what} | {lic} | ✓ | ✓ | {link} |")
    out += ["", "Removed on 13 Dec 2026 because they failed this rule: NLLB-200 distilled 600M (CC-BY-NC 4.0, "
            "non-commercial) and fastText lid.176.ftz (CC-BY-SA 3.0, share-alike). MADLAD-400 3B (Apache-2.0) was "
            "replaced by IndicTrans2 200M on event day for size and speed, not for licence reasons.", "",
            f"## Python packages ({len(py)}, everything in requirements-lock.txt)", "",
            "| Package | Version | Licence | OK |", "|---|---|---|---|"]
    for name, ver, lic in py:
        good = ok(lic)
        if not good:
            flagged.append(f"python {name} ({lic})")
        out.append(f"| {name} | {ver} | {lic} | {'✓' if good else 'CHECK'} |")
    out += ["", "Note: pytest, sacrebleu and the FastAPI/uvicorn dev server run on the laptop only; all are permissive. DEV-ONLY, not shipped and not in requirements.txt: Playwright for Python 1.66.0 (Apache-2.0, https://github.com/microsoft/playwright-python) drives the installed Microsoft Edge in scripts/ui_smoke.py (no browser download).",
            "", f"## npm packages shipped in the web UI ({len(prod)}: production dependencies and what they pull in)",
            "", "| Package | Version | Licence | OK |", "|---|---|---|---|"]
    for name, (ver, lic) in sorted(prod.items()):
        good = ok(lic)
        if not good:
            flagged.append(f"npm {name} ({lic})")
        out.append(f"| {name} | {ver} | {lic} | {'✓' if good else 'CHECK'} |")
    dev_bad = sorted(f"{n} ({l})" for n, (v, l) in dev.items() if not ok(l))
    out += ["", f"## npm build tools (not shipped): {len(dev)} packages (Vite, TypeScript, Tailwind, Workbox, ...)",
            "", "Not part of the built app; listed for completeness. Licences other than the permissive set: "
            + (", ".join(dev_bad) if dev_bad else "none") + ".", ""]
    out += ["## Flagged for a human check", ""] + ([f"- {f}" for f in flagged] or ["- none"]) + [""]
    (ROOT / "THIRD_PARTY_LICENSES.md").write_text("\n".join(out), encoding="utf-8")
    print(f"THIRD_PARTY_LICENSES.md: {len(py)} Python, {len(prod)} npm shipped, {len(dev)} npm build tools; "
          f"flagged: {flagged or 'none'}; build-tool licences to check: {dev_bad or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
