"""Benchmarks for the brief's section 15 -> evidence/benchmark.md + evidence/benchmark.json.

What is measured (all on this laptop, one process, nothing cached, no artificial delays):
  - cold init: a NEW backend loads each model asset (seconds, RSS before/after)
  - warm, UNCACHED end-to-end latency of engine/api.translate per direction: median and P95
      short messages = every sentence of the T01-T05 SOURCE files of that language (sample_content/evaluation)
      passages      = the five T01-T05 source files whole
    for both the customized pipeline (context from free_text_samples.json) and the baseline (bare model), on the
    identical inputs. Every timed run must report coldStart=false and cached=false (asserted).
  - safeguard results: error / warning counts for baseline vs customized on the same inputs
  - context contrast: T04 solar vs sewing vs none, and the brief's section-9 sentences (pass/fail per check)
  - sizes: model assets on disk, language packs, Python runtime packages; peak incremental memory
Evaluation texts are used only as sources; the parallel target files and expectedChecks are never read.

    .venv\\Scripts\\python scripts\\benchmark.py [--repeats 3] [--langs ml hi ta]
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import api, segment  # noqa: E402
from engine.backends.indictrans2_ct2 import IndicTrans2Backend  # noqa: E402
from engine.packs import manager  # noqa: E402
from scripts.memory import peak_rss_mb, rss_mb  # noqa: E402

EVAL = ROOT / "sample_content" / "evaluation"


def pct(values: list[float], p: float) -> float:
    """Nearest-rank percentile (P95 of 20 values = the 19th smallest)."""
    s = sorted(values)
    k = max(0, min(len(s) - 1, int(round(p / 100 * len(s) + 0.5)) - 1))
    return s[k]


def dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) if path.exists() else 0


def hardware() -> dict:
    def ps(cmd: str) -> str:
        try:
            return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                                  timeout=30).stdout.strip()
        except Exception:
            return "?"
    return {"cpu": ps("(Get-CimInstance Win32_Processor).Name"),
            "logicalCores": ps("(Get-CimInstance Win32_Processor).NumberOfLogicalProcessors"),
            "ramGB": ps("[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)"),
            # platform.release() says "10" on Windows 11; build >= 22000 is Windows 11
            "os": (f"Windows 11 (build {platform.version()})" if platform.system() == "Windows"
                   and int(platform.version().split(".")[-1]) >= 22000
                   else f"{platform.system()} {platform.release()} ({platform.version()})"),
            "python": platform.python_version(),
            "packages": {p: metadata.version(p) for p in ("ctranslate2", "sentencepiece", "indic-nlp-library",
                                                           "pysbd", "Babel", "fastapi", "pywebview")
                         if _has(p)}}


def _has(p: str) -> bool:
    try:
        metadata.version(p)
        return True
    except metadata.PackageNotFoundError:
        return False


def sizes(packs) -> dict:
    assets = {a["id"]: dir_size(ROOT / a["installDir"]) if a.get("installDir") else a.get("sizeBytes", 0)
              for a in packs.assets().values()}
    pack_files = {loc: dir_size(ROOT / "packs" / loc) for loc in ("ml", "hi", "ta")}
    site = Path(sys.prefix) / "Lib" / "site-packages"
    runtime = {name: dir_size(site / name) for name in ("ctranslate2", "sentencepiece", "indicnlp", "pysbd", "babel")}
    return {"modelAssetsBytes": assets, "packFilesBytes": pack_files, "runtimePackagesBytes": runtime,
            "venvBytes": dir_size(Path(sys.prefix)), "webDistBytes": dir_size(ROOT / "web" / "dist")}


def load_samples() -> list[dict]:
    index = json.loads((EVAL / "free_text_samples.json").read_text(encoding="utf-8"))
    out = []
    for s in index["samples"]:  # only ids, contexts and SOURCE file paths are read; never expectedChecks
        out.append({"id": s["id"], "context": s.get("context") or {},
                    "texts": {lang: (EVAL / f).read_text(encoding="utf-8").strip() for lang, f in s["files"].items()
                              if lang in ("en", "ml", "hi", "ta")}})
    return out


def run_direction(src: str, tgt: str, samples: list[dict], backend, packs, repeats: int) -> dict:
    shorts, passages = [], []
    for s in samples:
        text = s["texts"][src]
        passages.append((s["id"], text, s["context"]))
        shorts += [(s["id"], c.text, s["context"]) for c in segment.split(text, src) if c.is_sentence]
    # warm-up: load this direction's model outside the timings
    api.translate({"text": passages[0][1], "sourceLanguage": src, "targetLanguage": tgt}, backend=backend, packs=packs)
    result = {}
    for kind, items in (("short", shorts), ("passage", passages)):
        for mode in ("baseline", "customized"):
            lat, inf, errors, warns, outputs, clean, repaired, attempts = [], [], 0, 0, [], [], 0, 0
            for rep in range(repeats):
                for sid, text, ctx in items:
                    r = api.translate({"text": text, "sourceLanguage": src, "targetLanguage": tgt, "context": ctx,
                                       "baseline": mode == "baseline"}, backend=backend, packs=packs)
                    m = r["metrics"]
                    assert not m.get("coldStart") and m["cached"] is False, m
                    lat.append(m["latencyMs"])
                    inf.append(m["inferenceMs"])
                    if not m.get("repairAttempts"):  # no sentence needed a repair: the clean-path latency
                        clean.append(m["latencyMs"])
                    if rep == 0:
                        repaired += m.get("autoRepaired", 0)
                        attempts += m.get("repairAttempts", 0)
                        errors += sum(w["severity"] == "error" for w in r["warnings"])
                        warns += sum(w["severity"] == "warning" for w in r["warnings"])
                        outputs.append({"id": sid, "source": text, "output": r["text"],
                                        "warnings": [w["type"] for w in r["warnings"]
                                                     if w["severity"] != "info"]})
            result[f"{kind}:{mode}"] = {"n": len(items), "runs": len(lat), "medianMs": round(statistics.median(lat), 1),
                                        "p95Ms": round(pct(lat, 95), 1),
                                        "modelMedianMs": round(statistics.median(inf), 1),
                                        "cleanMedianMs": round(statistics.median(clean), 1) if clean else None,
                                        "autoRepaired": repaired, "repairAttempts": attempts,
                                        "errors": errors, "warnings": warns, "outputs": outputs}
    return result


CONTRAST = [
    ("The string is damaged. Inspect it before continuing.",
     {"solar": {"domain": "solar"}, "sewing": {"domain": "general", "hint": "sewing instructions"}, "none": {}}),
    ("The charge is too high.", {"battery": {"domain": "battery_management"}, "billing": {"domain": "billing"}}),
    ("The plant stopped operating.", {"solar": {"domain": "solar"}, "none": {}}),
    ("Grid export was 125.4 kWh.", {"solar": {"domain": "solar"}, "none": {}}),
    ("Do not restart until the fault is resolved.", {"solar": {"domain": "solar"}}),
]
# what the output must contain (target side) - stems, so inflected forms count; measured in evidence/context_*.md
EXPECT = {
    ("string", "solar"): {"ml": ["സ്ട്രിങ"], "hi": ["स्ट्रिंग"], "ta": ["ஸ்ட்ரிங்"]},
    ("string", "sewing"): {"ml": ["നൂൽ", "നൂല"], "hi": ["धाग"], "ta": ["நூல்"]},
    ("charge", "battery"): {"ml": ["ബാറ്ററി"], "hi": ["बैटरी"], "ta": ["பேட்டரி"]},
    ("charge", "billing"): {"ml": ["ഫീസ്"], "hi": ["शुल्क"], "ta": ["கட்டண"]},
    ("plant", "solar"): {"ml": ["പവർ പ്ലാന്റ", "വൈദ്യുത"], "hi": ["ऊर्जा संयंत्र", "बिजली संयंत्र"],
                         "ta": ["மின்சக்தி நிலைய", "மின் நிலைய"]},
}


def contrast(langs: list[str], backend, packs) -> dict:
    rows, passed, total = [], 0, 0
    for text, ctxs in CONTRAST:
        word = text.split()[1].lower() if text.startswith("The ") else text.split()[0].lower()
        for tgt in langs:
            outs = {}
            for name, ctx in ctxs.items():
                r = api.translate({"text": text, "sourceLanguage": "en", "targetLanguage": tgt, "context": ctx},
                                  backend=backend, packs=packs)
                outs[name] = r
                checks = []
                exp = EXPECT.get((word, name), {}).get(tgt)
                if exp:
                    checks.append(("sense", any(e in r["text"] for e in exp)))
                if "125.4 kWh" in text:
                    checks.append(("value kept", "125.4" in r["text"] and "kWh" in r["text"]))
                if text.startswith("Do not"):
                    checks.append(("no safeguard error", not [w for w in r["warnings"] if w["severity"] == "error"]))
                if name == "none" and word in ("string", "plant"):
                    checks.append(("ambiguity note", any(w["type"] == "ambiguous_term" for w in r["warnings"])))
                for label, ok in checks:
                    total += 1
                    passed += ok
                rows.append({"text": text, "lang": tgt, "context": name, "output": r["text"],
                             "checks": [{"check": c, "ok": ok} for c, ok in checks]})
            if "solar" in outs and "sewing" in outs:
                total += 1
                passed += outs["solar"]["text"] != outs["sewing"]["text"]
                rows.append({"text": text, "lang": tgt, "context": "solar vs sewing", "output": "",
                             "checks": [{"check": "different", "ok": outs["solar"]["text"] != outs["sewing"]["text"]}]})
    return {"passed": passed, "total": total, "rows": rows}


REPAIR_INPUTS = [  # sentences the safeguards flag on the first translation (measured 13 Dec): the repair path runs
    ("en", "ml", "Do not export power to the grid unless the battery is above 20%.", {"domain": "solar"}),
    ("ml", "en", "ബ്രേക്കർ ട്രിപ്പ് ആയാൽ ഉടൻ ഞങ്ങളെ വിളിക്കുക.", {"domain": "solar"}),
]


def repair_path(backend, packs, repeats: int) -> dict:
    """Auto-repair (n-best at beam 4, rewrites, split) on sentences that need it: count, latency, final warnings."""
    rows = []
    for src, tgt, text, ctx in REPAIR_INPUTS:
        lat, rep_ms, repaired, out = [], [], 0, None
        for _ in range(repeats):
            r = api.translate({"text": text, "sourceLanguage": src, "targetLanguage": tgt, "context": ctx},
                              backend=backend, packs=packs)
            m = r["metrics"]
            lat.append(m["latencyMs"])
            rep_ms.append(m.get("repairMs", 0))
            repaired += m.get("autoRepaired", 0)
            out = r
        rows.append({"direction": f"{src}-{tgt}", "text": text, "output": out["text"], "runs": repeats,
                     "autoRepaired": repaired, "medianMs": round(statistics.median(lat), 1),
                     "repairMedianMs": round(statistics.median(rep_ms), 1),
                     "method": [s["repair"]["method"] for s in out["segments"] if s.get("repair")],
                     "finalWarnings": [w["type"] for w in out["warnings"] if w["severity"] != "info"]})
    return {"rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--langs", nargs="+", default=["ml", "hi", "ta"])
    ap.add_argument("--out", default="benchmark", help="evidence/<out>.md + .json (default: benchmark)")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    packs = manager()
    report = {"date": time.strftime("%Y-%m-%d %H:%M"), "hardware": hardware(), "sizes": sizes(packs)}

    rss0 = rss_mb()
    backend = IndicTrans2Backend()
    cold = {}
    for asset in ("en-indic", "indic-en"):
        t0 = time.perf_counter()
        backend.load(asset)
        cold[asset] = round(time.perf_counter() - t0, 2)
    report["coldInit"] = {"loadSeconds": cold, "rssBeforeMB": round(rss0, 0), "rssAfterLoadMB": round(rss_mb(), 0),
                          "incrementalMB": round(rss_mb() - rss0, 0), "beam": backend.beam_size,
                          "threads": getattr(backend, "intra_threads", None)}
    print("cold init", report["coldInit"], flush=True)

    samples = load_samples()
    report["directions"] = {}
    for loc in args.langs:
        for src, tgt in (("en", loc), (loc, "en")):
            t0 = time.perf_counter()
            report["directions"][f"{src}-{tgt}"] = run_direction(src, tgt, samples, backend, packs, args.repeats)
            d = report["directions"][f"{src}-{tgt}"]
            print(f"{src}->{tgt}: short {d['short:customized']['medianMs']} / P95 {d['short:customized']['p95Ms']} ms, "
                  f"passage {d['passage:customized']['medianMs']} ms; errors baseline "
                  f"{d['short:baseline']['errors'] + d['passage:baseline']['errors']} vs customized "
                  f"{d['short:customized']['errors'] + d['passage:customized']['errors']} "
                  f"({time.perf_counter() - t0:.0f} s)", flush=True)
    report["contextContrast"] = contrast(args.langs, backend, packs)
    report["repairPath"] = repair_path(backend, packs, args.repeats)
    report["memory"] = {"peakRssMB": round(peak_rss_mb(), 0), "peakIncrementalMB": round(peak_rss_mb() - rss0, 0)}
    (ROOT / "evidence" / f"{args.out}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                                        encoding="utf-8")
    (ROOT / "evidence" / f"{args.out}.md").write_text(to_markdown(report), encoding="utf-8")
    print(f"evidence/{args.out}.md written")
    return 0


def mb(n: int) -> str:
    return f"{n / 2**20:,.0f} MB" if n >= 2**20 else f"{n / 1024:,.0f} KB"


def to_markdown(r: dict) -> str:
    h, s = r["hardware"], r["sizes"]
    L = ["# LinguaGrid benchmarks (desktop, measured)", "",
         f"Run {r['date']} by `scripts/benchmark.py`. Raw data: `evidence/benchmark.json`.",
         "Desktop numbers only - they are NOT mobile benchmarks (see docs/MOBILE_INTEGRATION.md).", "",
         "## Hardware and runtime", "",
         f"- CPU: {h['cpu']} ({h['logicalCores']} logical cores), RAM {h['ramGB']} GB, {h['os']}",
         f"- Python {h['python']}; " + ", ".join(f"{k} {v}" for k, v in h["packages"].items()),
         f"- Model: IndicTrans2 distilled 200M (en-indic + indic-en), CTranslate2 int8 on CPU, beam "
         f"{r['coldInit']['beam']}, {r['coldInit']['threads']} threads", "",
         "## Method", "",
         "- Warm, **uncached** end-to-end latency of `engine/api.translate` (sentence split, context, protection, "
         "model, post-fixes, retry ladder, safeguards). No translation memory, no caching of any kind, no delays. "
         "Each timed run asserts `cached=false` and `coldStart=false`; one untimed warm-up call per direction loads "
         "the model first.",
         "- Short messages: every sentence of the starter kit's T01-T05 **source** files of the source language. "
         "Passages: the five T01-T05 source files whole. Context = the sample's suggested context. Baseline = the "
         "bare model on the identical inputs (no protection, context or post-fixes; the safeguards only report).",
         "- Parallel target files and expectedChecks are never read.",
         "- Auto-repair (engine/repair.py) runs only for a sentence the safeguards flagged; its time is inside the "
         "customized latency. 'auto-repaired (attempts)' counts sentences in the first run.", "",
         "## Size and memory", "",
         "| item | size |", "|---|---|"]
    for k, v in s["modelAssetsBytes"].items():
        L.append(f"| model asset `{k}` (download, on disk) | {mb(v)} |")
    for k, v in s["packFilesBytes"].items():
        L.append(f"| language pack `{k}` (manifest + dictionaries) | {mb(v)} |")
    L.append(f"| inference runtime (ctranslate2 + sentencepiece + indic-nlp + pysbd + babel) | "
             f"{mb(sum(s['runtimePackagesBytes'].values()))} |")
    L.append(f"| whole Python environment (.venv, incl. dev/test tools) | {mb(s['venvBytes'])} |")
    L.append(f"| web UI build (web/dist) | {mb(s['webDistBytes'])} |")
    c = r["coldInit"]
    L += ["", f"- Cold init: en-indic {c['loadSeconds']['en-indic']} s, indic-en {c['loadSeconds']['indic-en']} s; "
              f"RSS {c['rssBeforeMB']:.0f} MB -> {c['rssAfterLoadMB']:.0f} MB after loading both "
              f"(+{c['incrementalMB']:.0f} MB). This run had the model files in the OS file cache; the first "
              f"load after a reboot, reading ~1.7 GB from the SSD, measured 4.5-6.4 s for both "
              f"(evidence/it2_tuning.md).",
          f"- Peak process memory during the whole benchmark: {r['memory']['peakRssMB']:.0f} MB "
          f"(+{r['memory']['peakIncrementalMB']:.0f} MB over the process before the model loaded).", "",
          "## Latency per direction (warm, uncached, end-to-end)", "",
          "| direction | input | n (runs) | baseline median / P95 ms | customized median / P95 ms | model-only median ms "
          "(customized) | safeguard errors baseline -> customized | auto-repaired (attempts) |",
          "|---|---|---|---|---|---|---|---|"]
    for d, v in r["directions"].items():
        for kind in ("short", "passage"):
            b, cst = v[f"{kind}:baseline"], v[f"{kind}:customized"]
            L.append(f"| {d} | {kind} | {cst['n']} ({cst['runs']}) | {b['medianMs']} / {b['p95Ms']} | "
                     f"{cst['medianMs']} / {cst['p95Ms']} | {cst['modelMedianMs']} | {b['errors']} -> {cst['errors']} | "
                     f"{cst.get('autoRepaired', 0)} ({cst.get('repairAttempts', 0)}) |")
    cc = r["contextContrast"]
    L += ["", f"## Context contrast: {cc['passed']}/{cc['total']} checks pass", "",
          "| sentence | lang | context | output | checks |", "|---|---|---|---|---|"]
    for row in cc["rows"]:
        checks = ", ".join(f"{x['check']} {'✓' if x['ok'] else '✗'}" for x in row["checks"])
        L.append(f"| {row['text']} | {row['lang']} | {row['context']} | {row['output']} | {checks} |")
    if r.get("repairPath"):
        L += ["", "## Auto-repair path (sentences the safeguards flag on the first translation)", "",
              "Runs n-best at beam 4 (then rewrites, then a clause split) only for flagged sentences; the peak memory "
              "above includes these runs.", "",
              "| direction | input | repaired / runs | method | median ms (whole call) | median ms in repair | "
              "warnings left | output |", "|---|---|---|---|---|---|---|---|"]
        for row in r["repairPath"]["rows"]:
            L.append(f"| {row['direction']} | {row['text']} | {row['autoRepaired']} / {row['runs']} | "
                     f"{', '.join(row['method']) or '-'} | {row['medianMs']} | {row['repairMedianMs']} | "
                     f"{', '.join(row['finalWarnings']) or 'none'} | {row['output']} |")
    L += ["", "## Safeguard findings (first run, baseline vs customized)", ""]
    for d, v in r["directions"].items():
        for kind in ("passage",):
            for mode in ("baseline", "customized"):
                for o in v[f"{kind}:{mode}"]["outputs"]:
                    if o["warnings"]:
                        L.append(f"- {d} {o['id']} {mode}: {', '.join(o['warnings'])}")
    L += ["", "## Outputs (customized, passages)", ""]
    for d, v in r["directions"].items():
        for o in v["passage:customized"]["outputs"]:
            L.append(f"- **{d} {o['id']}**: {o['output']}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
