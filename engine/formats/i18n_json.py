"""i18next / React Native JSON: translate the string values, never the keys.

- Nested objects (and lists) keep their shape; numbers, booleans and null are copied unchanged.
- Keys are never sent to the model, so plural keys (greeting_one / greeting_other) come back exactly as they were.
- {{placeholders}}, $t(nesting), <b>tags</b> and numbers+units are protected by the pipeline.
- Each string is split into sentences (engine/formats/text.py); all strings of one language go to the model in one
  localize_batch call.

Incremental sync (full mode): for each target we start from the existing translation - existing_targets[lang] if
the caller sends it, else the bundle saved last time (engine/bundles.py). A key keeps its existing translation when
its English text has the same hash as when it was translated (or, for a caller-supplied translation we have no hash
for, when it is simply there). New or changed keys are translated; keys deleted from the English are dropped.
Pass existing_targets={lang: {}} to translate everything again.
The result is saved as the latest bundle for (bundle_name, lang), plus the English source bundle.
"""
from __future__ import annotations

import copy

from engine import bundles
from engine.bundles import BundleStore, flatten_strings, get_at, key_of, set_at
from engine.formats.text import localize_texts, summarize


def localize_json(data: dict, source: str, targets: list[str], *, bundle_name: str = "field_app",
                  existing_targets: dict[str, dict] | None = None, mode: str = "full",
                  store: BundleStore | None = None, save: bool = True, **engine) -> dict:
    """Localize an app-string bundle into each target language.

    Returns {lang: {"json", "translated_keys", "reused_keys", "issues", "segments", "summary"}}:
    issues = [{key, type, message, token, source}], segments = {key: [pipeline segment results]} for the keys
    translated this time. engine: backend / tm / glossary / confidence for localize_batch.
    mode="no_glossary"/"raw" translate everything and never read or save bundles (like the TM).
    """
    full = mode == "full"
    store = store or (bundles.get_store() if full else None)
    strings = flatten_strings(data)
    hashes = {key_of(path): bundles.source_hash(text) for path, text in strings}
    if full and save:
        store.save(bundle_name, source, data, hashes, source)

    results = {}
    for tgt in targets:
        saved = store.get(bundle_name, tgt) if full else None
        supplied = bool(existing_targets) and tgt in existing_targets
        existing = existing_targets[tgt] if supplied else (saved.data if saved else None)
        old_hashes = saved.source_hashes if saved else {}

        out = copy.deepcopy(data)
        reused, todo = [], []
        for path, text in strings:
            key = key_of(path)
            old = get_at(existing, path) if full and existing else None
            same_source = old_hashes.get(key) == hashes[key] or (supplied and key not in old_hashes)
            if isinstance(old, str) and same_source:
                set_at(out, path, old)
                reused.append(key)
            else:
                todo.append((path, text))

        translated = localize_texts([text for _, text in todo], source, tgt, mode, **engine) if todo else []
        issues, segments = [], {}
        for (path, _), res in zip(todo, translated):
            key = key_of(path)
            set_at(out, path, res["text"])
            segments[key] = res["segments"]
            issues += [dict(issue, key=key) for issue in summarize(res["segments"])["issues"]]

        if full and save:
            store.save(bundle_name, tgt, out, hashes, source)
        all_segments = [s for segs in segments.values() for s in segs]
        results[tgt] = {"json": out, "translated_keys": [key_of(p) for p, _ in todo], "reused_keys": reused,
                        "issues": issues, "segments": segments, "summary": summarize(all_segments)}
    return results
