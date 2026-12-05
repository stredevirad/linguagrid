"""Translation memory (TM): remember good translations in SQLite so the same text is never translated twice.

Two tiers:
- exact:   key = (source text, src, tgt, glossary_version). "Your site is online." -> stored answer.
- pattern: key = (MASKED source, src, tgt, glossary_version). "Generated [0] today." -> "आज [0] उत्पन्न ..."
           so "Generated 518.2 kWh today" reuses the answer for "Generated 412.5 kWh today" with no model call.
Human entries (origin='human': seed file, edits in the UI) are keyed WITHOUT glossary_version and always win.
Machine entries carry glossary_version, so editing the glossary makes old machine answers stale automatically.
Only clean results are stored (no fallback_split / needs_review). mode=raw and mode=no_glossary never use the TM.
"""
from __future__ import annotations

import csv
import re
import sqlite3
import threading
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "linguagrid.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tm (
    id               INTEGER PRIMARY KEY,
    tier             TEXT NOT NULL CHECK (tier IN ('exact', 'pattern')),
    src              TEXT NOT NULL,
    tgt              TEXT NOT NULL,
    source_text      TEXT NOT NULL,
    target_text      TEXT NOT NULL,
    glossary_version TEXT NOT NULL DEFAULT '',   -- '' for human entries
    origin           TEXT NOT NULL CHECK (origin IN ('machine', 'human')),
    hits             INTEGER NOT NULL DEFAULT 0,
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL,
    UNIQUE (tier, src, tgt, source_text, glossary_version, origin)
);
CREATE INDEX IF NOT EXISTS tm_lookup ON tm (tier, src, tgt, source_text);
"""


def normalize_key(text: str) -> str:
    """Keys ignore leading/trailing spaces and runs of whitespace."""
    return re.sub(r"\s+", " ", text).strip()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class TmEntry:
    tier: str
    src: str
    tgt: str
    source_text: str
    target_text: str
    origin: str
    glossary_version: str = ""


class TranslationMemory:
    """All TM reads and writes. Safe to share between threads (one short-lived connection per call)."""

    def __init__(self, db_path: Path | str = DEFAULT_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as con:
            con.executescript(SCHEMA)

    def _connect(self) -> closing[sqlite3.Connection]:
        con = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10)
        con.row_factory = sqlite3.Row
        con.isolation_level = None  # autocommit; every statement here is a single write
        return closing(con)

    # ---- lookups -------------------------------------------------------------------------------------------
    def lookup(self, tier: str, source_text: str, src: str, tgt: str, glossary_version: str) -> TmEntry | None:
        """Human entry first; otherwise a machine entry made with the same glossary_version."""
        key = normalize_key(source_text)
        sql = ("SELECT * FROM tm WHERE tier=? AND src=? AND tgt=? AND source_text=? AND "
               "(origin='human' OR glossary_version=?) "
               "ORDER BY origin='human' DESC, updated_at DESC LIMIT 1")
        with self._connect() as con:
            row = con.execute(sql, (tier, src, tgt, key, glossary_version)).fetchone()
            if row is None:
                return None
            con.execute("UPDATE tm SET hits = hits + 1 WHERE id = ?", (row["id"],))
        return TmEntry(row["tier"], row["src"], row["tgt"], row["source_text"], row["target_text"], row["origin"],
                       row["glossary_version"])

    def lookup_exact(self, source_text: str, src: str, tgt: str, glossary_version: str) -> TmEntry | None:
        return self.lookup("exact", source_text, src, tgt, glossary_version)

    def lookup_pattern(self, masked_text: str, src: str, tgt: str, glossary_version: str) -> TmEntry | None:
        return self.lookup("pattern", masked_text, src, tgt, glossary_version)

    def lookup_human(self, source_text: str, src: str, tgt: str) -> TmEntry | None:
        """Exact human entry only (used for whole multi-sentence strings a person edited, engine/formats/text.py)."""
        hit = self.lookup("exact", source_text, src, tgt, glossary_version="\x00human-only")
        return hit if hit and hit.origin == "human" else None

    # ---- writes --------------------------------------------------------------------------------------------
    def store(self, tier: str, source_text: str, target_text: str, src: str, tgt: str, *,
              origin: str = "machine", glossary_version: str = "") -> None:
        """Insert or update one entry. Human entries ignore glossary_version."""
        gv = "" if origin == "human" else glossary_version
        now = _now()
        with self._lock, self._connect() as con:
            con.execute(
                "INSERT INTO tm (tier, src, tgt, source_text, target_text, glossary_version, origin, created_at, "
                "updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (tier, src, tgt, source_text, glossary_version, origin) "
                "DO UPDATE SET target_text = excluded.target_text, updated_at = excluded.updated_at",
                (tier, src, tgt, normalize_key(source_text), target_text, gv, origin, now, now))

    def put_human(self, src: str, tgt: str, source_text: str, target_text: str, tier: str = "exact") -> None:
        """A person approved or corrected this translation (PUT /api/tm, inline edits). Replaces an older human
        entry for the same source. tier="pattern" stores a masked sentence ("Generated [0] today.")."""
        self.store(tier, source_text, target_text, src, tgt, origin="human")

    def insert_human(self, src: str, tgt: str, source_text: str, target_text: str) -> bool:
        """Add a human exact entry ONLY if there is none for this source yet (the seed file). Returns True if added.

        Insert-only on purpose: the seed file is loaded every time the server starts, and it must never overwrite a
        correction a person made later in the UI (PUT /api/tm or an inline edit of the same sentence)."""
        now = _now()
        with self._lock, self._connect() as con:
            cur = con.execute(
                "INSERT INTO tm (tier, src, tgt, source_text, target_text, glossary_version, origin, created_at, "
                "updated_at) VALUES ('exact', ?, ?, ?, ?, '', 'human', ?, ?) "
                "ON CONFLICT (tier, src, tgt, source_text, glossary_version, origin) DO NOTHING",
                (src, tgt, normalize_key(source_text), target_text, now, now))
            return cur.rowcount == 1

    def import_csv(self, path: Path | str) -> int:
        """Load human translations from a CSV with columns src,tgt,source_text,target_text (data/seed_tm.csv).

        Insert-only (see insert_human): a row whose source is already in the TM as a human entry is skipped, so
        a UI edit always wins, and changing an EXISTING row of the CSV does not reach a database that already has
        it (correct it in the UI, or with PUT /api/tm). Returns how many rows were added."""
        path = Path(path)
        if not path.exists():
            return 0
        n = 0
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("source_text") and row.get("target_text"):
                    n += self.insert_human(row["src"].strip(), row["tgt"].strip(), row["source_text"],
                                           row["target_text"])
        return n

    def search(self, q: str = "", src: str | None = None, tgt: str | None = None, limit: int = 200) -> list[dict]:
        """List entries for the Glossary & Memory tab, newest first."""
        sql, args = "SELECT * FROM tm WHERE 1=1", []
        if q:
            sql += " AND (source_text LIKE ? OR target_text LIKE ?)"
            args += [f"%{q}%", f"%{q}%"]
        if src:
            sql += " AND src = ?"
            args.append(src)
        if tgt:
            sql += " AND tgt = ?"
            args.append(tgt)
        sql += " ORDER BY updated_at DESC, id DESC LIMIT ?"
        args.append(limit)
        with self._connect() as con:
            return [dict(r) for r in con.execute(sql, args).fetchall()]

    def count(self) -> int:
        with self._connect() as con:
            return con.execute("SELECT COUNT(*) FROM tm").fetchone()[0]
