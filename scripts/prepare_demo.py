"""Make a fresh clone demo-ready in one command, offline, straight through engine/ (no server needed).

data/linguagrid.db is not in git, so a new clone has no translated app bundle and no translated templates. This
script fills them in:

  1. imports data/seed_tm.csv into the translation memory (insert-only: a sentence a person already corrected in
     the UI is never overwritten)
  2. syncs the field_app bundle into hi, ml, ta, ar and sw (incremental: only keys with no saved translation for
     their current English text go to the model; corrected cells keep their human text)
  3. adds the three sample templates (insert-only) and localizes each into every language it is missing

Running it again is safe and cheap: everything already done is skipped, and when nothing is missing the model is
not even loaded (the summary says "model calls: 0").

English source for step 2: the saved English field_app bundle if there is one (so keys added in the App UI strings
tab survive), otherwise sample_content/field_app.en.json. --from-sample always uses the file (keys that are not in
the file are then dropped from every language, like a sync in the UI).

--relocalize re-translates the bundle and every template even if they are already done (use it after changing the
model): human translations still win, because they come back from the translation memory (exact human entries,
including whole strings edited in the UI), and machine memory made by another model is never reused.

Usage: .venv\\Scripts\\python scripts\\prepare_demo.py                 (data/linguagrid.db)
       .venv\\Scripts\\python scripts\\prepare_demo.py --db C:\\tmp\\x.db (any other database file)
       .venv\\Scripts\\python scripts\\prepare_demo.py --from-sample
Stop the server first if it is running on the same database (SQLite copes, but the UI would show half-done work).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import langs  # noqa: E402
from engine.backends import indictrans2_ct2  # noqa: E402  (cheap: models load on first translation)
from engine.bundles import BundleStore  # noqa: E402
from engine.formats import i18n_json  # noqa: E402
from engine.paths import data_file  # noqa: E402
from engine.templates import TemplateStore, seed_samples  # noqa: E402
from engine.tm import DEFAULT_DB, TranslationMemory  # noqa: E402

BUNDLE = "field_app"
SAMPLE_BUNDLE = ROOT / "sample_content" / "field_app.en.json"
TARGETS = [code for code in langs.CODES if code != "en"]


class LazyBackend:
    """Loads the model (IndicTrans2) on the first translation, so a run with nothing left to translate never loads the model."""

    name = "IndicTrans2 200M (loaded on first use)"
    cache_id = indictrans2_ct2.CACHE_ID  # same machine-TM key before and after the model is loaded

    def __init__(self) -> None:
        self.inner = None
        self.calls = 0

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        if self.inner is None:
            self.inner = indictrans2_ct2.IndicTrans2Backend()
            self.name = self.inner.name
        self.calls += 1
        return self.inner.translate_batch(texts, src, tgt)


def prepare(db_path: Path | str = DEFAULT_DB, backend=None, *, seed_csv: Path | None = None,
            from_sample: bool = False, relocalize: bool = False, log=print) -> dict:
    """Do the three steps on db_path and return a summary dict. backend: anything with translate_batch (tests pass
    a fake); None = the real model, loaded only if something needs translating."""
    backend = backend or LazyBackend()
    engine = {"backend": backend, "tm": TranslationMemory(db_path)}
    summary: dict = {}

    # 1. human translations (insert-only)
    summary["seeds_added"] = engine["tm"].import_csv(seed_csv or data_file("seed_tm.csv"))
    log(f"1. seed translations: {summary['seeds_added']} new (existing ones and UI edits left alone)")

    # 2. the field_app bundle
    bundles = BundleStore(db_path)
    saved_en = bundles.get(BUNDLE, "en")
    if saved_en is not None and not from_sample:
        data, origin = saved_en.data, "saved English bundle"
    else:
        data, origin = json.loads(SAMPLE_BUNDLE.read_text(encoding="utf-8")), SAMPLE_BUNDLE.name
    start = time.perf_counter()
    # relocalize: pretend nothing is translated yet (empty existing targets), so every key goes through the pipeline
    existing = {lang: {} for lang in TARGETS} if relocalize else None
    out = i18n_json.localize_json(data, "en", TARGETS, bundle_name=BUNDLE, store=bundles,
                                  existing_targets=existing, **engine)
    summary["bundle"] = {lang: {"translated": len(r["translated_keys"]), "reused": len(r["reused_keys"]),
                                "issues": len(r["issues"])} for lang, r in out.items()}
    log(f"2. {BUNDLE} from {origin} ({time.perf_counter() - start:.1f} s):")
    for lang, r in summary["bundle"].items():
        log(f"     {lang}: {r['translated']} translated, {r['reused']} reused, {r['issues']} issues")

    # 3. templates
    store = TemplateStore(db_path)
    seed_samples(store)
    summary["templates"] = {}
    log("3. templates:")
    for t in store.list():
        todo = [lang for lang in langs.CODES if lang != t.src and (relocalize or lang not in t.localized)]
        start = time.perf_counter()
        results = store.localize(t.id, todo, **engine) if todo else {}
        issues = sum(len(r["issues"]) for r in results.values())
        summary["templates"][t.name] = {"localized": todo, "issues": issues}
        done = f"localized {', '.join(todo)}" if todo else "already localized in every language"
        log(f"     {t.name}: {done} ({time.perf_counter() - start:.1f} s, {issues} issues)")

    summary["model_calls"] = getattr(backend, "calls", None)
    log(f"Done. model calls: {summary['model_calls']}. Start the app with LinguaGrid.bat.")
    return summary


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Make the database demo-ready (offline, no server).")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database file (default data/linguagrid.db)")
    parser.add_argument("--from-sample", action="store_true",
                        help="sync the bundle from sample_content/field_app.en.json even if an English bundle is saved")
    parser.add_argument("--relocalize", action="store_true",
                        help="re-translate the bundle and all templates (after a model change); human edits still win")
    args = parser.parse_args()
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    summary = prepare(args.db, from_sample=args.from_sample, relocalize=args.relocalize)
    problems = sum(r["issues"] for r in summary["bundle"].values()) + \
        sum(r["issues"] for r in summary["templates"].values())
    if problems:
        print(f"{problems} segment(s) need review: see the App UI strings and Templates tabs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
