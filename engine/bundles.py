"""The latest localized app-string bundle per (bundle_name, lang), kept in SQLite (data/linguagrid.db).

A bundle is an i18next / React Native JSON object, e.g. field_app in Malayalam. With each target bundle we keep a
hash of the English text every key was translated from ("source hashes"). Next time the English file is synced, a
key whose English did not change keeps its translation (including a person's edit), and only new or changed keys go
to the model (engine/formats/i18n_json.py). The source-language bundle is stored too, so an edit knows which English
sentence it corrects.

Keys are written with dots: "dashboard.greeting" (list items use their index, "steps.0").
"""
from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import threading
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from engine.tm import DEFAULT_DB, TranslationMemory

SCHEMA = """
CREATE TABLE IF NOT EXISTS bundles (
    bundle_name   TEXT NOT NULL,
    lang          TEXT NOT NULL,
    src           TEXT NOT NULL,          -- language the bundle was translated from
    data          TEXT NOT NULL,          -- the JSON bundle
    source_hashes TEXT NOT NULL,          -- {"dashboard.greeting": "<hash of the English text>", ...}
    updated_at    TEXT NOT NULL,
    PRIMARY KEY (bundle_name, lang)
);
"""


# ---- JSON paths --------------------------------------------------------------------------------------------------
def flatten_strings(data, prefix: tuple = ()) -> list[tuple[tuple, str]]:
    """All string values with their path, in file order: [(("dashboard", "greeting"), "Good morning, {{name}}")].
    Numbers, booleans and null are not text, so they are left out (and copied unchanged)."""
    if isinstance(data, dict):
        return [item for k, v in data.items() for item in flatten_strings(v, prefix + (k,))]
    if isinstance(data, list):
        return [item for i, v in enumerate(data) for item in flatten_strings(v, prefix + (i,))]
    return [(prefix, data)] if isinstance(data, str) else []


def key_of(path: tuple) -> str:
    return ".".join(str(p) for p in path)


def path_of(data, key: str) -> tuple:
    """'steps.0' -> ('steps', 0) when data["steps"] is a list."""
    path, node = [], data
    for part in key.split("."):
        if isinstance(node, list):
            if not part.isdigit() or int(part) >= len(node):
                raise KeyError(key)
            part = int(part)
        elif not isinstance(node, dict) or part not in node:
            raise KeyError(key)
        path.append(part)
        node = node[part]
    return tuple(path)


def get_at(data, path: tuple):
    """Value at path, or None if it is not there."""
    node = data
    for part in path:
        try:
            node = node[part]
        except (KeyError, IndexError, TypeError):
            return None
    return node


def set_at(data, path: tuple, value) -> None:
    node = data
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = value


def source_hash(text: str) -> str:
    """Short fingerprint of an English string; it changes whenever the text changes."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def hashes_of(data) -> dict[str, str]:
    return {key_of(path): source_hash(text) for path, text in flatten_strings(data)}


# ---- the store -----------------------------------------------------------------------------------------------------
@dataclass
class Bundle:
    bundle_name: str
    lang: str
    src: str
    data: dict
    source_hashes: dict[str, str]
    updated_at: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class BundleStore:
    """Read and write bundles. Uses the same SQLite file as the translation memory unless told otherwise."""

    def __init__(self, db_path: Path | str = DEFAULT_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as con:
            con.executescript(SCHEMA)

    def _connect(self) -> closing[sqlite3.Connection]:
        con = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10)
        con.row_factory = sqlite3.Row
        con.isolation_level = None
        return closing(con)

    def save(self, bundle_name: str, lang: str, data: dict, source_hashes: dict[str, str], src: str) -> None:
        """Store (or replace) the latest bundle for (bundle_name, lang)."""
        with self._lock, self._connect() as con:
            con.execute(
                "INSERT INTO bundles (bundle_name, lang, src, data, source_hashes, updated_at) VALUES (?,?,?,?,?,?) "
                "ON CONFLICT (bundle_name, lang) DO UPDATE SET src=excluded.src, data=excluded.data, "
                "source_hashes=excluded.source_hashes, updated_at=excluded.updated_at",
                (bundle_name, lang, src, json.dumps(data, ensure_ascii=False), json.dumps(source_hashes), _now()))

    def get(self, bundle_name: str, lang: str) -> Bundle | None:
        with self._connect() as con:
            row = con.execute("SELECT * FROM bundles WHERE bundle_name=? AND lang=?", (bundle_name, lang)).fetchone()
        if row is None:
            return None
        return Bundle(row["bundle_name"], row["lang"], row["src"], json.loads(row["data"]),
                      json.loads(row["source_hashes"]), row["updated_at"])

    def list(self) -> list[dict]:
        """[{bundle_name, lang, updated_at}] for GET /api/bundles."""
        with self._connect() as con:
            rows = con.execute("SELECT bundle_name, lang, src, updated_at FROM bundles "
                               "ORDER BY bundle_name, lang").fetchall()
        return [dict(r) for r in rows]

    def edit_key(self, bundle_name: str, lang: str, key: str, value: str,
                 tm: TranslationMemory | None = None) -> Bundle:
        """A person corrects one string (inline edit in the App UI strings grid, PUT /api/bundles/{lang}).

        Updates the stored bundle and writes a human TM entry for the English text of that key, so the correction
        is also used everywhere else that sentence appears. The source hash is kept: the edit belongs to the
        current English text, so the next sync keeps it. Raises KeyError for an unknown bundle or key.
        """
        bundle = self.get(bundle_name, lang)
        if bundle is None:
            raise KeyError(f"no bundle {bundle_name!r} for {lang!r}")
        path = path_of(bundle.data, key)
        if not isinstance(get_at(bundle.data, path), str):
            raise KeyError(key)
        data = copy.deepcopy(bundle.data)
        set_at(data, path, value)
        self.save(bundle_name, lang, data, bundle.source_hashes, bundle.src)

        source = self.get(bundle_name, bundle.src) if lang != bundle.src else None
        source_text = get_at(source.data, path) if source else None
        if isinstance(source_text, str):
            if tm is None:
                from engine.pipeline import get_tm
                tm = get_tm()
            remember_human(tm, bundle.src, lang, source_text, value)
        return self.get(bundle_name, lang)


def remember_human(tm: TranslationMemory, src: str, tgt: str, source_text: str, target_text: str,
                   glossary=None) -> dict:
    """Store a person's translation (PUT /api/tm and inline edits in the App UI grid). Three kinds of entry:

    1. exact, for the whole string (always);
    2. exact, for each sentence, when both sides have the same number of sentences (the pipeline looks sentences
       up one by one);
    3. pattern, for each such sentence that has protected tokens: "Generated 412.5 kWh today." also teaches
       "Generated [0] today.", so "Generated 518.2 kWh today." gets the person's wording with 518.2 and no model
       call. The pattern key is built exactly like the pipeline builds it (glossary rewrite, then mask with the
       glossary's do-not-translate terms). It is skipped, with a note, when a token cannot be found exactly once
       in the translation - a wrong pattern would be worse than none.

    Returns {"stored": [{tier, source_text, target_text}], "notes": [str]}.
    """
    from engine import protect
    from engine.formats.text import pieces
    from engine.glossary import get_glossary

    stored, notes = [], []

    def put(tier: str, s: str, t: str) -> None:
        tm.put_human(src, tgt, s, t, tier=tier)
        stored.append({"tier": tier, "source_text": s, "target_text": t})

    put("exact", source_text, target_text)
    src_parts = [p for p, translate in pieces(source_text, src) if translate]
    tgt_parts = [p for p, translate in pieces(target_text, tgt) if translate]
    pairs = list(zip(src_parts, tgt_parts)) if src_parts and len(src_parts) == len(tgt_parts) else []
    if not pairs and len(src_parts) > 1:
        notes.append(f"{len(src_parts)} sentences in the source but {len(tgt_parts)} in the translation: "
                     "stored for the whole text only")
    if len(pairs) > 1:
        for s, t in pairs:
            put("exact", s, t)

    gloss = glossary or get_glossary()
    for s, t in pairs:
        masked = protect.mask(gloss.rewrite(s, src, tgt), gloss.dnt_patterns(tgt))
        if not masked.tokens:
            continue
        pattern_target = protect.mask_like(t, masked.tokens)
        if pattern_target is None:
            notes.append(f"no pattern for {s!r}: each of {masked.tokens} must appear exactly once in the "
                         "translation")
            continue
        put("pattern", masked.text, pattern_target)
    return {"stored": stored, "notes": notes}


_store: BundleStore | None = None
_store_lock = threading.Lock()


def get_store() -> BundleStore:
    """The shared bundle store in data/linguagrid.db."""
    global _store
    with _store_lock:
        if _store is None:
            _store = BundleStore()
        return _store
