"""Measure what LinguaGrid's pipeline adds on top of the bare model. Writes evidence/eval_report.md + eval/results.json.

Systems (translation memory DISABLED for all: every system starts from an empty memory, so we measure the
engineering, not remembered human answers):
  raw          the bare MADLAD-400 model
  no_glossary  LinguaGrid without the glossary: protection + post-fixes + retry ladder
  full         LinguaGrid: glossary + protection + post-fixes + retry ladder

Sets
  held-out (reference-free): eval/stress_set.jsonl (42 new SolYield-style sentences written on 13 Dec, never used
           for tuning) + the 19 field_app app strings.
  reference: data/seed_tm.csv - human translations (ml 40, hi 9, ta 7 natively reviewed; ar 2, sw 2 NOT reviewed by a
           native speaker). Caveat: these sentences also informed glossary rules, so chrF on them is optimistic.

Metrics: protected-token survival, brand/ID/unit survival, tag/Markdown balance, known wrong-sense words, Hindi
danda, Malayalam atomic chillus, chrF (sacrebleu) on the reference set, seconds per sentence, retry-ladder use.
Functions: eval/metrics.py (unit-tested). Run: .venv\\Scripts\\python eval\\run_eval.py   (~25-35 min, real model)
"""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import sacrebleu  # noqa: E402

from engine.backends.indictrans2_ct2 import IndicTrans2Backend as MadladCt2Backend  # noqa: E402  (legacy harness; bench/ replaces it)
from engine.bundles import flatten_strings, key_of  # noqa: E402
from engine.formats.text import localize_texts  # noqa: E402
from engine.paths import data_file  # noqa: E402
from engine.tm import TranslationMemory  # noqa: E402
from eval import metrics as M  # noqa: E402

LANGS = ["hi", "ml", "ta", "ar", "sw"]
SYSTEMS = ["raw", "no_glossary", "full"]
REVIEWED = {"hi", "ml", "ta"}


def load_items() -> list[dict]:
    items = [json.loads(line) for line in (ROOT / "eval" / "stress_set.jsonl").read_text(encoding="utf-8").splitlines()
             if line.strip()]
    app = json.loads((ROOT / "sample_content" / "field_app.en.json").read_text(encoding="utf-8"))
    items += [{"id": f"ui:{key_of(path)}", "kind": "ui", "text": text} for path, text in flatten_strings(app)]
    return items


def load_refs() -> dict[str, list[tuple[str, str]]]:
    refs = defaultdict(list)
    with data_file("seed_tm.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["src"] == "en" and row["source_text"] and row["target_text"]:
                refs[row["tgt"]].append((row["source_text"], row["target_text"]))
    return refs


def run_system(backend, texts: list[str], lang: str, system: str, tmp: Path) -> tuple[list[dict], float]:
    tm = TranslationMemory(tmp / f"{system}-{lang}-{time.time_ns()}.db")  # empty: memory disabled
    t0 = time.perf_counter()
    out = localize_texts(texts, "en", lang, system, backend=backend, tm=tm)
    return out, time.perf_counter() - t0


def score(items: list[dict], outs: list[dict], lang: str) -> dict:
    s = Counter()
    for item, out in zip(items, outs):
        src, hyp = item["text"], out["text"]
        k, n = M.tokens_kept(src, hyp)
        s["tok_kept"] += k
        s["tok_total"] += n
        s["items_with_tokens"] += n > 0
        s["items_all_tokens_kept"] += n > 0 and k == n
        k, n = M.brands_kept(src, hyp)
        s["brand_kept"] += k
        s["brand_total"] += n
        if "<" in src or "**" in src:
            s["struct_total"] += 1
            s["struct_ok"] += M.tags_balanced(src, hyp)
        s["known_errors"] += M.known_errors(src, hyp, lang)
        if lang == "hi":
            for seg in out["segments"]:
                ok = M.hindi_full_stop_ok(seg["source"], seg["text"])
                if ok is not None:
                    s["danda_total"] += 1
                    s["danda_ok"] += ok
        if lang == "ml":
            s["ml_total"] += 1
            s["ml_atomic"] += M.malayalam_atomic_chillus(hyp)
        for seg in out["segments"]:
            s["sentences"] += seg["rung"] != "unchanged"
            s[f"rung_{seg['rung']}"] += 1
    return dict(s)


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.1f}%" if b else "n/a"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    items, refs = load_items(), load_refs()
    backend = MadladCt2Backend()
    tmp = Path(tempfile.mkdtemp(prefix="linguagrid-eval-"))
    results: dict = {"items": len(items), "langs": {}, "examples": []}
    outputs: dict = defaultdict(dict)
    for lang in LANGS:
        results["langs"][lang] = {}
        for system in SYSTEMS:
            print(f"{lang} {system} ...", flush=True)
            outs, secs = run_system(backend, [i["text"] for i in items], lang, system, tmp)
            sc = score(items, outs, lang)
            sc["seconds"] = round(secs, 1)
            sc["s_per_sentence"] = round(secs / max(1, sc["sentences"]), 2)
            outputs[lang][system] = [o["text"] for o in outs]
            if refs.get(lang):
                ref_out, _ = run_system(backend, [s for s, _ in refs[lang]], lang, system, tmp)
                chrf = sacrebleu.corpus_chrf([o["text"] for o in ref_out], [[t for _, t in refs[lang]]])
                sc["chrf"] = round(chrf.score, 1)
                sc["chrf_n"] = len(refs[lang])
            results["langs"][lang][system] = sc
            print(f"   {sc}", flush=True)
    # examples: items where raw lost something and full kept everything
    for lang in LANGS:
        for i, item in enumerate(items):
            raw, full = outputs[lang]["raw"][i], outputs[lang]["full"][i]
            rk, n = M.tokens_kept(item["text"], raw)
            fk, _ = M.tokens_kept(item["text"], full)
            bk, bn = M.brands_kept(item["text"], raw)
            fbk, _ = M.brands_kept(item["text"], full)
            if (n and rk < n and fk == n) or (bn and bk < bn and fbk == bn):
                results["examples"].append({"lang": lang, "id": item["id"], "source": item["text"], "raw": raw,
                                            "full": full})
    (ROOT / "eval" / "results.json").write_text(json.dumps({"results": results, "outputs": outputs},
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
    write_report(results, items, refs)
    print("wrote evidence/eval_report.md")
    return 0


def write_report(results: dict, items: list[dict], refs: dict) -> None:
    L = results["langs"]

    def tot(system: str, key: str) -> int:
        return sum(L[lang][system].get(key, 0) for lang in LANGS)

    lines = ["# Evaluation: what the LinguaGrid pipeline adds to the bare model", "",
             f"Made by `eval/run_eval.py` on {time.strftime('%Y-%m-%d %H:%M')} with MADLAD-400 3B int8 on the laptop "
             "CPU. Translation memory was DISABLED for every system (each run starts from an empty memory), so the "
             "numbers measure the pipeline, not remembered human answers.", "",
             f"Held-out set: {len(items)} texts (42 new SolYield-style sentences in `eval/stress_set.jsonl`, written "
             "for this test and never used for tuning, + the 19 field_app UI strings) × 5 languages.", "",
             "## Headline (all five languages together)", "",
             "| Metric | Raw model | LinguaGrid no_glossary | LinguaGrid full |", "|---|---|---|---|"]

    def row(name, fn):
        lines.append(f"| {name} | " + " | ".join(fn(s) for s in SYSTEMS) + " |")

    row("Protected tokens kept (placeholders, tags, numbers, IDs)",
        lambda s: f"{pct(tot(s, 'tok_kept'), tot(s, 'tok_total'))} ({tot(s, 'tok_kept')}/{tot(s, 'tok_total')})")
    row("Texts with every token intact",
        lambda s: pct(tot(s, "items_all_tokens_kept"), tot(s, "items_with_tokens")))
    row("Brand names / IDs / units kept",
        lambda s: f"{pct(tot(s, 'brand_kept'), tot(s, 'brand_total'))} ({tot(s, 'brand_kept')}/{tot(s, 'brand_total')})")
    row("HTML/Markdown structure intact", lambda s: pct(tot(s, "struct_ok"), tot(s, "struct_total")))
    row("Known wrong-sense words (lower is better)", lambda s: str(tot(s, "known_errors")))
    row("Hindi sentences ending in । (danda)",
        lambda s: pct(L["hi"][s].get("danda_ok", 0), L["hi"][s].get("danda_total", 0)))
    row("Malayalam texts with atomic chillus",
        lambda s: pct(L["ml"][s].get("ml_atomic", 0), L["ml"][s].get("ml_total", 0)))
    row("Seconds per sentence (laptop CPU)",
        lambda s: f"{sum(L[l][s]['seconds'] for l in LANGS) / max(1, tot(s, 'sentences')):.2f}")
    lines += ["", "## chrF against human translations (data/seed_tm.csv, memory disabled)", "",
              "| Language | sentences | Raw | no_glossary | full | reviewed by a native speaker? |",
              "|---|---|---|---|---|---|"]
    for lang in LANGS:
        if "chrf" in L[lang]["full"]:
            lines.append(f"| {lang} | {L[lang]['full']['chrf_n']} | " +
                         " | ".join(str(L[lang][s]["chrf"]) for s in SYSTEMS) +
                         f" | {'yes' if lang in REVIEWED else 'NO'} |")
    lines += ["", "## Per language", "",
              "| Lang | System | Tokens kept | Brands kept | Structure | Wrong-sense | s/sentence | ZZ retries | "
              "Split (amber) | Needs review (red) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for lang in LANGS:
        for s in SYSTEMS:
            r = L[lang][s]
            lines.append(f"| {lang} | {s} | {pct(r.get('tok_kept', 0), r.get('tok_total', 0))} | "
                         f"{pct(r.get('brand_kept', 0), r.get('brand_total', 0))} | "
                         f"{pct(r.get('struct_ok', 0), r.get('struct_total', 0))} | {r.get('known_errors', 0)} | "
                         f"{r['s_per_sentence']} | {r.get('rung_zz_retry', 0)} | {r.get('rung_split', 0)} | "
                         f"{r.get('rung_needs_review', 0)} |")
    lines += ["", "## Before / after examples (raw model vs LinguaGrid full)", ""]
    seen_langs: Counter = Counter()
    for ex in results["examples"]:
        if seen_langs[ex["lang"]] >= 2 or sum(seen_langs.values()) >= 8:
            continue
        seen_langs[ex["lang"]] += 1
        lines += [f"- **{ex['lang']}** `{ex['id']}` — {ex['source']}",
                  f"  - raw: {ex['raw']}", f"  - full: {ex['full']}"]
    lines += ["", "## Method and caveats", "",
              "- Token / brand / structure checks are exact string checks on the output (eval/metrics.py). They show "
              "whether the localization engineering works; they do not grade fluency.",
              "- Known wrong-sense words are the specific mistakes we observed (crop/botanical \"plant\", human "
              "\"generation\", \"faeces\" for soiling, transformer for inverter). A low count is necessary, not "
              "sufficient, for a good translation.",
              "- chrF uses our own human translations as references. Those sentences also guided some glossary "
              "rules, so the full-mode chrF is optimistic; ar and sw references (2 each) were not checked by a "
              "native speaker.",
              "- Speed includes the retry ladder (full / no_glossary may call the model more than once).",
              "- Reproduce: `.venv\\Scripts\\python eval\\run_eval.py` (raw outputs in eval/results.json).", ""]
    (ROOT / "evidence" / "eval_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
