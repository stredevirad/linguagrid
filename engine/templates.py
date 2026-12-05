"""Reusable templates: translate a document with {{variables}} ONCE per language, then fill it instantly.

A template has a name, a kind (markdown, html, form = an HTML form, docx), a source language, a body with
{{variables}}, a type for each variable (text, number, money, date, kwh, percent), a currency for its money values
and example values ("Fill" in the UI starts from them).

- localize(id) sends the body through the P3 format adapter for its kind (engine/formats/html_md.py or docx.py), so
  the same sentence splitting, protected tokens, glossary and translation memory apply as everywhere else. A
  {{variable}} is a protected token, so the model never sees its name. Each language's version is stored in SQLite
  with the issues found. Every version is checked: it must have exactly the same {{variables}} as the source.
- render(id, lang, values) fills the stored version with no model call: the values are written for that language by
  engine/locale_fmt.py (₹1,25,000 in en/hi/ml/ta, Arabic digits if asked, local dates) and returned with dir=rtl
  for Arabic. HTML values are escaped. A variable with no value stays visible as {{name}} and is listed in `missing`.
  Right-to-left (Arabic): every filled-in value is a bidi ISOLATE, so an English name or a number keeps its own
  direction and cannot pull the Arabic punctuation around it out of place ("Kakkanad Rooftop, Kochi" next to "—").
  HTML text -> <bdi>value</bdi>; inside a tag (an attribute) or a text-only element (<title>, <textarea>, <option>,
  <script>, <style>) a <bdi> tag would be wrong, so there and in Markdown the value is wrapped in the invisible
  Unicode marks FSI (U+2068) ... PDI (U+2069) instead. See isolate_values().
- Changing a template's body, kind or source language deletes its versions (they would no longer match).

Tables (in data/linguagrid.db): templates, template_versions. A docx body is stored as base64 text.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import sqlite3
import threading
from collections import Counter
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from engine import langs, locale_fmt
from engine.formats import docx as docx_fmt
from engine.formats import html_md
from engine.paths import ROOT
from engine.tm import DEFAULT_DB

KINDS = ("markdown", "html", "form", "docx")
PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")

# Bidi isolation of filled-in values in right-to-left output (see the module docstring).
FSI, PDI = "\u2068", "\u2069"  # FIRST STRONG ISOLATE ... POP DIRECTIONAL ISOLATE
TEXT_ONLY_ELEMENTS = ("title", "textarea", "option", "script", "style")  # their content is never parsed as tags
_TEXT_ONLY_OPEN = re.compile(r"<(%s)\b" % "|".join(TEXT_ONLY_ELEMENTS), re.I)


def _html_markup_allowed(body: str, pos: int) -> bool:
    """True when position `pos` of an HTML body is ordinary text where a <bdi> element may be inserted: not inside a
    tag (attribute values, comments) and not inside a text-only element such as <title> or <textarea>."""
    before = body[:pos]
    if before.rfind("<") > before.rfind(">"):
        return False  # inside <tag ...> or <!-- ... -->
    for m in _TEXT_ONLY_OPEN.finditer(before):
        if not re.search(r"</%s\s*>" % m.group(1), before[m.end():], re.I):
            return False  # an unclosed <title>/<textarea>/... is still open here
    return True


def isolate_values(body: str, kind: str, fill) -> str:
    """Replace each {{variable}} with fill(match) wrapped as a bidi isolate: <bdi>…</bdi> in HTML text, FSI…PDI
    inside HTML tags / text-only elements and in Markdown. fill returns None for a missing value, which stays
    visible as {{name}}. The value must already be HTML-escaped for html/form."""
    def wrap(m: re.Match) -> str:
        value = fill(m)
        if value is None:
            return m.group(0)
        if kind in ("html", "form") and _html_markup_allowed(body, m.start()):
            return f"<bdi>{value}</bdi>"
        return f"{FSI}{value}{PDI}"
    return PLACEHOLDER.sub(wrap, body)

SCHEMA = """
CREATE TABLE IF NOT EXISTS templates (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE,
    kind          TEXT NOT NULL,              -- markdown | html | form | docx
    src           TEXT NOT NULL,              -- language the body is written in
    body          TEXT NOT NULL,              -- the text; base64 for docx
    variables     TEXT NOT NULL,              -- [{"name": "site_name", "type": "text"}, ...]
    currency      TEXT NOT NULL,              -- currency of every money variable (never converted)
    sample_values TEXT NOT NULL,              -- {"site_name": "Kakkanad Rooftop, Kochi", ...}
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS template_versions (
    template_id   INTEGER NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    lang          TEXT NOT NULL,
    body          TEXT NOT NULL,              -- translated body (base64 for docx)
    source_hash   TEXT NOT NULL,              -- hash of the body it was translated from
    issues        TEXT NOT NULL,              -- [{type, message, token}]
    summary       TEXT NOT NULL,              -- the adapter's summary (segments, from_memory, ...)
    localized_at  TEXT NOT NULL,
    PRIMARY KEY (template_id, lang)
);
"""


class TemplateError(ValueError):
    """A bad request: unknown template, unknown kind/type, or a language that was never localized (P5a: 4xx)."""


class NotLocalizedError(TemplateError):
    """render() was asked for a language this template has no translation for yet."""


class TemplateNotFoundError(TemplateError):
    """There is no template with this id (P5a: 404)."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def _encode(kind: str, body: str | bytes) -> str:
    if kind == "docx":
        if not isinstance(body, (bytes, bytearray)):
            raise TemplateError("a docx template body must be the .docx file's bytes")
        return base64.b64encode(bytes(body)).decode("ascii")
    if not isinstance(body, str):
        raise TemplateError(f"a {kind} template body must be text")
    return body


def _decode(kind: str, stored: str) -> str | bytes:
    return base64.b64decode(stored) if kind == "docx" else stored


def placeholders(kind: str, body: str | bytes) -> list[str]:
    """Every {{variable}} name in the body, in order, with repeats (so a lost or doubled one can be spotted)."""
    texts = docx_fmt.paragraph_texts(body) if kind == "docx" else [body]
    return [m.group(1) for text in texts for m in PLACEHOLDER.finditer(text)]


@dataclass
class Template:
    id: int
    name: str
    kind: str
    src: str
    body: str | bytes
    variables: list[dict]
    currency: str
    sample_values: dict
    created_at: str
    updated_at: str
    localized: list[str] = field(default_factory=list)  # languages with a stored version

    def types(self) -> dict[str, str]:
        return {v["name"]: v["type"] for v in self.variables}

    def to_dict(self) -> dict:
        """JSON-friendly (docx body as base64), for the API."""
        d = self.__dict__.copy()
        if self.kind == "docx":
            d["body"] = _encode("docx", self.body)
        return d


def normalize_variables(kind: str, body: str | bytes, variables) -> list[dict]:
    """Variables as [{name, type}] in order of first use. Accepts a list of dicts or {name: type}. A {{variable}}
    in the body with no declared type is "text"; a declared variable the body does not use is kept."""
    if isinstance(variables, dict):
        variables = [{"name": n, "type": t} for n, t in variables.items()]
    declared = {v["name"]: v.get("type", "text") for v in (variables or [])}
    for name, vtype in declared.items():
        if vtype not in locale_fmt.VALUE_TYPES:
            raise TemplateError(f"variable {name!r}: unknown type {vtype!r}; use one of "
                                f"{', '.join(locale_fmt.VALUE_TYPES)}")
    names = list(dict.fromkeys(placeholders(kind, body))) + list(declared)
    return [{"name": n, "type": declared.get(n, "text")} for n in dict.fromkeys(names)]


# ---- the store -------------------------------------------------------------------------------------------------
class TemplateStore:
    """Templates and their translated versions, in the same SQLite file as the TM unless told otherwise."""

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
        con.execute("PRAGMA foreign_keys = ON")
        return closing(con)

    def _row_to_template(self, con, row) -> Template:
        langs_done = [r["lang"] for r in con.execute(
            "SELECT lang FROM template_versions WHERE template_id=? ORDER BY lang", (row["id"],))]
        return Template(row["id"], row["name"], row["kind"], row["src"], _decode(row["kind"], row["body"]),
                        json.loads(row["variables"]), row["currency"], json.loads(row["sample_values"]),
                        row["created_at"], row["updated_at"], langs_done)

    # -- CRUD (GET/POST/PUT/DELETE /api/templates) --
    def list(self) -> list[Template]:
        with self._connect() as con:
            return [self._row_to_template(con, r) for r in con.execute("SELECT * FROM templates ORDER BY id")]

    def get(self, template_id: int) -> Template:
        with self._connect() as con:
            row = con.execute("SELECT * FROM templates WHERE id=?", (template_id,)).fetchone()
            if row is None:
                raise TemplateNotFoundError(f"no template with id {template_id}")
            return self._row_to_template(con, row)

    def get_by_name(self, name: str) -> Template | None:
        with self._connect() as con:
            row = con.execute("SELECT * FROM templates WHERE name=?", (name,)).fetchone()
            return self._row_to_template(con, row) if row else None

    def create(self, name: str, kind: str, body: str | bytes, *, src: str = "en", variables=None,
               currency: str = "INR", sample_values: dict | None = None) -> Template:
        if kind not in KINDS:
            raise TemplateError(f"unknown kind {kind!r}; use one of {', '.join(KINDS)}")
        langs.get(src)
        stored = _encode(kind, body)
        variables = normalize_variables(kind, body, variables)
        now = _now()
        with self._lock, self._connect() as con:
            try:
                cur = con.execute(
                    "INSERT INTO templates (name, kind, src, body, variables, currency, sample_values, created_at, "
                    "updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (name, kind, src, stored, json.dumps(variables), currency.upper(),
                     json.dumps(sample_values or {}, ensure_ascii=False), now, now))
            except sqlite3.IntegrityError:
                raise TemplateError(f"a template named {name!r} already exists") from None
        return self.get(cur.lastrowid)

    def update(self, template_id: int, **changes) -> Template:
        """Change name / kind / src / body / variables / currency / sample_values. A new body, kind or source
        language deletes the stored translations (localize again)."""
        t = self.get(template_id)
        allowed = {"name", "kind", "src", "body", "variables", "currency", "sample_values"}
        if unknown := set(changes) - allowed:
            raise TemplateError(f"cannot change {', '.join(sorted(unknown))}")
        kind = changes.get("kind", t.kind)
        if kind not in KINDS:
            raise TemplateError(f"unknown kind {kind!r}; use one of {', '.join(KINDS)}")
        src = changes.get("src", t.src)
        langs.get(src)
        body = changes.get("body", t.body)
        stored = _encode(kind, body)
        variables = normalize_variables(kind, body, changes.get("variables", t.variables))
        stale = stored != _encode(t.kind, t.body) or kind != t.kind or src != t.src
        with self._lock, self._connect() as con:
            try:
                con.execute(
                    "UPDATE templates SET name=?, kind=?, src=?, body=?, variables=?, currency=?, sample_values=?, "
                    "updated_at=? WHERE id=?",
                    (changes.get("name", t.name), kind, src, stored, json.dumps(variables),
                     changes.get("currency", t.currency).upper(),
                     json.dumps(changes.get("sample_values", t.sample_values), ensure_ascii=False), _now(),
                     template_id))
            except sqlite3.IntegrityError:
                raise TemplateError(f"a template named {changes['name']!r} already exists") from None
            if stale:
                con.execute("DELETE FROM template_versions WHERE template_id=?", (template_id,))
        return self.get(template_id)

    def delete(self, template_id: int) -> None:
        self.get(template_id)  # clear error if it does not exist
        with self._lock, self._connect() as con:
            con.execute("DELETE FROM template_versions WHERE template_id=?", (template_id,))
            con.execute("DELETE FROM templates WHERE id=?", (template_id,))

    # -- translate once (POST /api/templates/{id}/localize) --
    def localize(self, template_id: int, targets: list[str] | None = None, **engine) -> dict:
        """Translate the body into each target (default: every other language) through the format adapter for
        its kind, check the {{variables}} survived, and store each version. Returns {lang: {issues, summary,
        segments}} (segments = the pipeline results, for showing each sentence's translation).
        engine: backend / tm / glossary for the pipeline (tests pass fakes)."""
        t = self.get(template_id)
        targets = [lang for lang in (targets or langs.CODES) if lang != t.src]
        for lang in targets:
            langs.get(lang)
        if not targets:
            return {}
        if t.kind == "markdown":
            out = html_md.localize_markdown(t.body, t.src, targets, **engine)
            bodies = {lang: out[lang]["markdown"] for lang in targets}
        elif t.kind in ("html", "form"):
            out = html_md.localize_html(t.body, t.src, targets, **engine)
            bodies = {lang: out[lang]["html"] for lang in targets}
        else:
            out = docx_fmt.localize_docx(t.body, t.src, targets, **engine)
            bodies = {lang: out[lang]["docx"] for lang in targets}

        expected = Counter(placeholders(t.kind, t.body))
        source_hash = _hash(_encode(t.kind, t.body))
        results = {}
        for lang in targets:
            issues = list(out[lang]["summary"].get("issues", []))
            got = Counter(placeholders(t.kind, bodies[lang]))
            for name in sorted(set(expected) | set(got)):
                if expected[name] != got[name]:
                    issues.append({"type": "placeholder_mismatch", "token": "{{%s}}" % name,
                                   "message": f"{{{{{name}}}}} appears {got[name]} time(s), "
                                              f"the source has {expected[name]}"})
            results[lang] = {"issues": issues, "summary": out[lang]["summary"], "segments": out[lang]["segments"]}
            with self._lock, self._connect() as con:
                con.execute(
                    "INSERT INTO template_versions (template_id, lang, body, source_hash, issues, summary, "
                    "localized_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT (template_id, lang) DO UPDATE SET "
                    "body=excluded.body, source_hash=excluded.source_hash, issues=excluded.issues, "
                    "summary=excluded.summary, localized_at=excluded.localized_at",
                    (template_id, lang, _encode(t.kind, bodies[lang]), source_hash,
                     json.dumps(issues, ensure_ascii=False), json.dumps(out[lang]["summary"], ensure_ascii=False),
                     _now()))
        return results

    def version(self, template_id: int, lang: str) -> dict:
        """The stored translation for lang: {body, issues, summary, localized_at}. The source language is its own
        version."""
        t = self.get(template_id)
        if lang == t.src:
            return {"body": t.body, "issues": [], "summary": None, "localized_at": t.updated_at}
        with self._connect() as con:
            row = con.execute("SELECT * FROM template_versions WHERE template_id=? AND lang=?",
                              (template_id, lang)).fetchone()
        if row is None:
            raise NotLocalizedError(f"template {t.name!r} has not been localized into {lang!r} yet")
        return {"body": _decode(t.kind, row["body"]), "issues": json.loads(row["issues"]),
                "summary": json.loads(row["summary"]), "localized_at": row["localized_at"]}

    # -- fill (POST /api/templates/{id}/render) - no model call --
    def render(self, template_id: int, lang: str, values: dict | None = None, *,
               arabic_digits: bool = False) -> dict:
        """Fill the lang version with values formatted for lang. Returns {lang, locale, dir, kind, body, missing}
        (body = text, or the .docx bytes). values=None uses the template's example values."""
        langs.get(lang)
        t = self.get(template_id)
        body = self.version(template_id, lang)["body"]
        values = t.sample_values if values is None else values
        types = t.types()
        missing: list[str] = []

        def fill(m: re.Match) -> str | None:
            name = m.group(1)
            if values.get(name) in (None, ""):
                if name not in missing:
                    missing.append(name)
                return None
            text = locale_fmt.format_value(values[name], types.get(name, "text"), lang, currency=t.currency,
                                           arabic_digits=arabic_digits)
            return html.escape(text, quote=True) if t.kind in ("html", "form") else text

        if t.kind == "docx":
            filled = docx_fmt.fill_placeholders(body, PLACEHOLDER, fill)
        elif locale_fmt.direction(lang) == "rtl":
            filled = isolate_values(body, t.kind, fill)
        else:
            filled = PLACEHOLDER.sub(lambda m: (v if (v := fill(m)) is not None else m.group(0)), body)
        return {"lang": lang, "locale": locale_fmt.locale_of(lang), "dir": locale_fmt.direction(lang),
                "kind": t.kind, "body": filled, "missing": missing}


# ---- the three sample templates (a 250 kWp rooftop site in Kochi) -------------------------------------------------
SAMPLES = [
    {
        "name": "Weekly solar health report",
        "kind": "markdown",
        "file": "weekly_report.template.md",
        "variables": {"site_name": "text", "week_start": "date", "week_end": "date", "customer_name": "text",
                      "energy_kwh": "kwh", "performance_pct": "percent", "savings": "money",
                      "co2_tonnes": "number", "soiling_loss_kwh": "kwh", "inverter_id": "text",
                      "downtime_hours": "number", "inverter_loss_kwh": "kwh", "cleaning_date": "date"},
        "sample_values": {"site_name": "Kakkanad Rooftop, Kochi", "week_start": "2026-11-23",
                          "week_end": "2026-11-29", "customer_name": "Meera Nair", "energy_kwh": 7184.6,
                          "performance_pct": 92.3, "savings": 53884.5, "co2_tonnes": 5.1,
                          "soiling_loss_kwh": 312.4, "inverter_id": "INV-03", "downtime_hours": 6.5,
                          "inverter_loss_kwh": 148.2, "cleaning_date": "2026-12-08"},
    },
    {
        "name": "Maintenance quote",
        "kind": "html",
        "file": "maintenance_quote.template.html",
        "variables": {"customer_name": "text", "service_type": "text", "site_name": "text",
                      "capacity_kwp": "number", "panel_count": "number", "cleaning_price": "money",
                      "inspection_price": "money", "total_price": "money", "valid_until": "date"},
        # 460 panels x ₹210 + inspection of 4 inverters = ₹1,25,000 (shows lakh grouping)
        "sample_values": {"customer_name": "Thomas Kurian", "service_type": "SolarCare Plus",
                          "site_name": "Kakkanad Rooftop, Kochi", "capacity_kwp": 250, "panel_count": 460,
                          "cleaning_price": 96600, "inspection_price": 28400, "total_price": 125000,
                          "valid_until": "2026-12-31"},
    },
    {
        "name": "Service request form",
        "kind": "form",
        "file": "service_request_form.html",
        "variables": {},
        "sample_values": {},
    },
]


def seed_samples(store: TemplateStore, folder: Path | None = None) -> int:
    """Add the sample templates that are not there yet (insert-only: a user's edit is never overwritten).
    Returns how many were added."""
    folder = folder or ROOT / "sample_content"
    added = 0
    for s in SAMPLES:
        if store.get_by_name(s["name"]) is None and (folder / s["file"]).exists():
            store.create(s["name"], s["kind"], (folder / s["file"]).read_text(encoding="utf-8"), src="en",
                         variables=s["variables"], currency="INR", sample_values=s["sample_values"])
            added += 1
    return added


_store: TemplateStore | None = None
_store_lock = threading.Lock()


def get_template_store() -> TemplateStore:
    """The shared template store in data/linguagrid.db, with the sample templates added the first time."""
    global _store
    with _store_lock:
        if _store is None:
            _store = TemplateStore()
            seed_samples(_store)
        return _store
