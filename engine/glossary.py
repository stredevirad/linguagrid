"""The solar glossary: rules from data/glossary.csv that fix what the bare model gets wrong.

Columns: rule,source_term,replacement,languages,match,condition,note

Three kinds of rule, used at three steps of the pipeline (mode="full" only):
- dnt      (step 3) never translate this term: brand names (SolYield, Sungrow), units, ID codes. The term is
           protected behind a [N] marker exactly like a placeholder.
- rewrite  (step 2) English pre-edit of ambiguous jargon BEFORE the model sees it:
           "plant yield" -> "solar site energy output" (the model read it as a crop harvest in ml/ar/sw, measured).
           Longest term first, one pass, so a rewrite is never rewritten again. Text inside protected tokens
           ({{soiling}}, URLs) is never touched. Only for English sources.
- replace  (step 5) target-language post-edit of the model output: Arabic "محول" (transformer) -> "عاكس"
           (inverter). Only for the listed languages, only when `condition` holds for the English source.

match:     word    = whole word, any case ("Soiling", "soiling")
           word_cs = whole word, exact case (acronyms: "SMA" must not match "sma" in another word)
           regex   = a Python regular expression, used as written (the replacement is inserted literally)
languages: "all" or codes separated by spaces, ";" or "|" (e.g. "ar" or "hi;ml"). For rewrite and dnt rules this
           is the TARGET language of the translation.
condition: replace rules only. Space-separated English words: each plain word must appear in the source sentence,
           each "!word" must NOT appear. "inverter !transformer" = the source talks about an inverter and not
           about a transformer (the model uses the same Arabic word for both).

glossary_version is a short hash of the file. It is part of every machine TM key, so editing the glossary makes
old machine translations stale automatically (human entries are kept).
"""
from __future__ import annotations

import csv
import hashlib
import re
import threading
from dataclasses import dataclass
from pathlib import Path

from engine import protect
from engine.paths import data_file

RULE_TYPES = ("dnt", "rewrite", "replace")
MATCH_TYPES = ("word", "word_cs", "regex")

# A "word character" for whole-word matching. Python's \b treats Indic vowel signs and viramas as non-word
# characters, so "\bword\b" would match in the middle of a Hindi, Malayalam or Tamil word. We count every letter
# of our scripts (Arabic, Devanagari, Tamil, Malayalam) and zero-width joiners as part of a word.
_WORD_CHAR = r"[\w؀-ۿऀ-ॿ஀-௿ഀ-ൿ‌‍]"


def word_pattern(term: str, case_sensitive: bool) -> str:
    """Regex text for `term` as a whole word; spaces in the term match any run of whitespace."""
    body = r"\s+".join(re.escape(part) for part in term.split())
    pattern = rf"(?<!{_WORD_CHAR}){body}(?!{_WORD_CHAR})"
    return pattern if case_sensitive else f"(?i:{pattern})"


def _has_word(text: str, word: str) -> bool:
    return re.search(word_pattern(word, case_sensitive=False), text) is not None


@dataclass(frozen=True)
class Rule:
    rule: str
    source_term: str
    replacement: str
    languages: tuple[str, ...]  # empty tuple = all languages
    match: str
    condition: str
    note: str
    pattern: re.Pattern

    def applies_to(self, lang: str) -> bool:
        return not self.languages or lang in self.languages

    def condition_holds(self, english_source: str) -> bool:
        """True if every plain word of `condition` is in the source and no "!word" is."""
        for word in self.condition.split():
            if word.startswith("!"):
                if _has_word(english_source, word[1:]):
                    return False
            elif not _has_word(english_source, word):
                return False
        return True


def _pattern_text(term: str, match: str) -> str:
    if match == "regex":
        return term
    return word_pattern(term, case_sensitive=match == "word_cs")


def parse_rule(row: dict) -> Rule:
    """Turn one CSV row into a Rule, with a clear error for a bad row."""
    rule = (row.get("rule") or "").strip().lower()
    term = (row.get("source_term") or "").strip()
    match = (row.get("match") or "word").strip().lower()
    if rule not in RULE_TYPES:
        raise ValueError(f"glossary: unknown rule {rule!r} (use {', '.join(RULE_TYPES)})")
    if match not in MATCH_TYPES:
        raise ValueError(f"glossary: unknown match {match!r} for {term!r} (use {', '.join(MATCH_TYPES)})")
    if not term:
        raise ValueError("glossary: a rule has an empty source_term")
    langs_text = (row.get("languages") or "all").strip().lower()
    languages = () if langs_text in ("", "all") else tuple(re.split(r"[\s;|,]+", langs_text))
    return Rule(rule, term, (row.get("replacement") or "").strip(), languages, match,
                (row.get("condition") or "").strip(), (row.get("note") or "").strip(),
                re.compile(_pattern_text(term, match)))


class Glossary:
    """All rules of one glossary file, compiled once."""

    def __init__(self, rules: list[Rule], version: str, path: Path | None = None) -> None:
        self.rules = rules
        self.version = version
        self.path = path
        self.rewrites = sorted((r for r in rules if r.rule == "rewrite"), key=lambda r: -len(r.source_term))
        self.dnts = [r for r in rules if r.rule == "dnt"]
        self.replaces = [r for r in rules if r.rule == "replace"]
        # All rewrites in ONE regex, longest term first, so each piece of text is rewritten at most once.
        self._rewrite_re = re.compile("|".join(f"(?P<r{i}>{r.pattern.pattern})" for i, r in enumerate(self.rewrites))) \
            if self.rewrites else None

    @classmethod
    def from_csv(cls, path: Path | str) -> "Glossary":
        """Load a glossary file. version = first 10 hex digits of the SHA-256 of the file's bytes."""
        path = Path(path)
        raw = path.read_bytes()
        rows = csv.DictReader(raw.decode("utf-8-sig").splitlines())
        rules = [parse_rule(row) for row in rows if (row.get("rule") or "").strip()]
        return cls(rules, hashlib.sha256(raw).hexdigest()[:10], path)

    # ---- step 2: English pre-edit ------------------------------------------------------------------------------
    def rewrite(self, text: str, src: str, tgt: str) -> str:
        """Rewrite ambiguous English jargon. Leaves protected tokens (placeholders, URLs, ...) untouched."""
        if src != "en" or self._rewrite_re is None:
            return text
        spans = protect.protected_spans(text, self.dnt_patterns(tgt))
        out, cursor = [], 0
        for m in self._rewrite_re.finditer(text):
            if any(m.start() < end and start < m.end() for start, end in spans):
                continue  # inside {{soiling}} or https://.../soiling-report: not ours to change
            rule = self.rewrites[int(m.lastgroup[1:])]
            if not rule.applies_to(tgt):
                continue
            out.append(text[cursor:m.start()])
            out.append(_match_case(m.group(0), rule.replacement, at_sentence_start=_starts_sentence(text, m.start())))
            cursor = m.end()
        out.append(text[cursor:])
        return "".join(out)

    # ---- step 3: do-not-translate terms ------------------------------------------------------------------------
    def dnt_patterns(self, tgt: str) -> tuple[re.Pattern, ...]:
        """Regexes for the terms protect.mask must hide behind markers."""
        return tuple(r.pattern for r in self.dnts if r.applies_to(tgt))

    # ---- step 5: target post-edit ------------------------------------------------------------------------------
    def replace(self, target: str, english_source: str, src: str, tgt: str) -> str:
        """Apply replace rules to the model output (call it on the masked text, so tokens cannot be touched)."""
        if src != "en":
            return target  # conditions are English words; we cannot check them for other sources
        for r in self.replaces:
            if r.applies_to(tgt) and r.condition_holds(english_source):
                target = r.pattern.sub(lambda _m, rep=r.replacement: rep, target)
        return target


def _starts_sentence(text: str, pos: int) -> bool:
    before = text[:pos].rstrip(" \t\"'“‘(")
    return not before or before[-1] in ".!?\n"


def _match_case(found: str, replacement: str, at_sentence_start: bool) -> str:
    """"Soiling" -> "Dust on the panels"; "AMC" mid-sentence -> "annual maintenance contract"."""
    title_case = found[:1].isupper() and not found.isupper()
    if replacement and (title_case or (at_sentence_start and found[:1].isupper())):
        return replacement[0].upper() + replacement[1:]
    return replacement


# ---- the shared glossary used by the pipeline and (from P5a) the API -------------------------------------------
_glossary: Glossary | None = None
_lock = threading.Lock()


def default_path() -> Path:
    """data/glossary.csv (copied from the repo root the first time)."""
    return data_file("glossary.csv")


def get_glossary() -> Glossary:
    """The glossary loaded from data/glossary.csv, loaded once."""
    global _glossary
    with _lock:
        if _glossary is None:
            _glossary = Glossary.from_csv(default_path())
        return _glossary


def reload_glossary() -> Glossary:
    """Re-read data/glossary.csv after it was edited (the version changes, so stale machine TM is not reused)."""
    global _glossary
    with _lock:
        _glossary = Glossary.from_csv(default_path())
        return _glossary


# ---- editing the rules (GET/POST/PUT/DELETE /api/glossary) -------------------------------------------------------
COLUMNS = ["rule", "source_term", "replacement", "languages", "match", "condition", "note"]


def read_rows() -> list[dict]:
    """Every row of data/glossary.csv as {column: text}, in file order. A rule's id is its position in this list."""
    with default_path().open(encoding="utf-8-sig", newline="") as f:
        return [{c: (row.get(c) or "") for c in COLUMNS} for row in csv.DictReader(f)]


def clean_row(row: dict) -> dict:
    """Keep only the known columns, trimmed; raise ValueError (with a readable message) if the rule is invalid."""
    out = {c: str(row.get(c) or "").strip() for c in COLUMNS}
    out["rule"], out["match"] = out["rule"].lower(), (out["match"] or "word").lower()
    out["languages"] = out["languages"] or "all"
    try:
        parse_rule(out)
    except re.error as e:
        raise ValueError(f"glossary: bad regular expression {out['source_term']!r}: {e}") from None
    return out


def write_rows(rows: list[dict]) -> Glossary:
    """Check every rule, save data/glossary.csv and reload it. Nothing is written if any rule is invalid.

    The file gets a new version hash, so machine translations made with the old rules are not reused."""
    rows = [clean_row(r) for r in rows]
    path = default_path()
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    try:
        Glossary.from_csv(tmp)  # the rules must also work together (all rewrites are one regex)
    except (ValueError, re.error) as e:
        tmp.unlink()
        raise ValueError(f"glossary: {e}") from None
    tmp.replace(path)
    return reload_glossary()


_edit_lock = threading.Lock()  # two edits at once must not both read the old file and lose one change


def add_rule(row: dict) -> Glossary:
    with _edit_lock:
        return write_rows(read_rows() + [row])


def update_rule(rule_id: int, row: dict) -> Glossary:
    """Replace rule number rule_id (its position in read_rows()). IndexError if there is no such rule."""
    with _edit_lock:
        rows = read_rows()
        if not 0 <= rule_id < len(rows):
            raise IndexError(rule_id)
        rows[rule_id] = row
        return write_rows(rows)


def delete_rule(rule_id: int) -> Glossary:
    with _edit_lock:
        rows = read_rows()
        if not 0 <= rule_id < len(rows):
            raise IndexError(rule_id)
        del rows[rule_id]
        return write_rows(rows)
