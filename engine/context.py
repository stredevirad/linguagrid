"""Domain context for one translation request: it must really change how an ambiguous sentence is understood.

build(context, src, tgt, packs) -> ContextPlan. The data comes from the active language pack's editable files:
  packs/<locale>/domains.json   per domain: English "senses" (pre-edits), hint senses (e.g. sewing), ambiguous words,
                                target-side fixes, and the cue lists the safeguards use
  packs/<locale>/glossary.json  starter-kit terms; preserveExact terms (kW, kWh, SOC, MPPT, DC, AC) are protected

What the plan does (engine/api.py calls these):
  prepare_source(s)    English -> xx only: rewrite each ambiguous word into the phrase the model translates in the
                       chosen sense ("The string is damaged." + solar -> "The PV string is damaged."; + sewing hint ->
                       "The thread is damaged."). Never inside a protected value. General text: no rewrites at all.
  protect_patterns     request protectedTerms + the pack's preserveExact terms -> hidden behind markers
  finish_target(t, s)  target-side fixes that apply ONLY when the matching English sense was used for sentence s
                       (Tamil: சரம் -> ஸ்ட்ரிங் for a PV string)
  notes_for(s)         without a domain (or general text without a hint) an ambiguous word gets an info note
                       ("'string' can mean ...; choose a domain") - the brief's "neutral or warning when ambiguous"

Why pre-edits and not word replacement after translation: Malayalam, Hindi and Tamil attach case endings to nouns,
so swapping a target word after the fact breaks grammar. Telling the model the sense in English keeps it fluent.
Which phrase works was measured, not guessed: evidence/context_probe_it2.txt.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from engine import protect
from engine.glossary import word_pattern

TECHNICAL_DOMAINS = ("solar", "battery_management", "service", "billing")
DOMAINS = TECHNICAL_DOMAINS + ("general",)


@dataclass
class Sense:
    term: str
    pattern: re.Pattern
    rewrite: str
    sense: str
    origin: str  # "domain:solar" or "hint:sewing"


def _load_pack_file(packs, locale: str, key: str, default_name: str) -> dict:
    try:
        folder = packs.install_dir / locale
        name = packs.manifest(locale).get(key, default_name)
        return json.loads((folder / name).read_text(encoding="utf-8"))
    except Exception:  # a missing/broken file must not stop translation; api.py already checked the pack
        return {}


def _match_case(original: str, replacement: str) -> str:
    return replacement[:1].upper() + replacement[1:] if original[:1].isupper() else replacement


@dataclass
class ContextPlan:
    domain: str | None
    hint: str | None
    src: str
    tgt: str
    senses: list[Sense] = field(default_factory=list)
    protect_patterns: tuple = ()
    protected_terms: list[str] = field(default_factory=list)
    target_replace: list[dict] = field(default_factory=list)
    ambiguous: dict = field(default_factory=dict)
    cues: dict = field(default_factory=dict)     # negation / conditional / direction / months for the safeguards
    terms: list = field(default_factory=list)    # glossary.json terms (the safeguards check preferred translations)
    glossary = None                               # Phase 2 does not use the legacy data/glossary.csv
    _applied: dict = field(default_factory=dict)  # original sentence -> list of applied senses

    @property
    def active(self) -> bool:
        return bool(self.domain or self.protected_terms)

    def prepare_source(self, original: str) -> str:
        """English -> xx: rewrite ambiguous words into the chosen sense (see the module docstring)."""
        applied: list[dict] = []
        sentence = original
        if self.src == "en" and self.senses:
            spans = protect.protected_spans(sentence, self.protect_patterns)
            for sense in self.senses:
                out, cursor = [], 0
                for m in sense.pattern.finditer(sentence):
                    if any(s < m.end() and m.start() < e for s, e in spans):
                        continue  # never rewrite inside a protected value
                    out.append(sentence[cursor:m.start()])
                    new = _match_case(m.group(0), sense.rewrite)
                    out.append(new)
                    applied.append({"term": sense.term, "from": m.group(0), "to": new, "sense": sense.sense,
                                    "origin": sense.origin})
                    cursor = m.end()
                if out:
                    sentence = "".join(out) + sentence[cursor:]
                    spans = protect.protected_spans(sentence, self.protect_patterns)
        self._applied[original] = applied
        return sentence

    def applied_for(self, original: str) -> list[dict]:
        """The senses prepare_source applied to this (original) sentence."""
        return self._applied.get(original, [])

    def finish_target(self, text: str, original: str) -> str:
        terms = {a["term"] for a in self.applied_for(original)}
        for rule in self.target_replace:
            if rule.get("domain") in (None, self.domain) and rule.get("whenSense") in terms:
                text = text.replace(rule["find"], rule["replace"])
        return text

    def notes_for(self, original: str) -> list[dict]:
        if self.src != "en" or (self.domain not in (None, "general")) or any(s.origin.startswith("hint")
                                                                               for s in self.senses):
            return []
        notes = []
        for word, meaning in self.ambiguous.items():
            if re.search(rf"\b{re.escape(word)}(?:s|ed|ing)?\b", original, re.I):
                notes.append({"type": "ambiguous_term", "severity": "info", "value": word,
                              "message": f"'{word}' can mean {meaning}. Choose a domain (or a hint) to fix the sense."})
        return notes

    def describe(self) -> dict:
        return {"domain": self.domain, "hint": self.hint, "protectedTerms": self.protected_terms,
                "senses": [{"term": s.term, "rewrite": s.rewrite, "sense": s.sense, "origin": s.origin}
                           for s in self.senses]}


def build(context: dict | None, src: str, tgt: str, packs) -> ContextPlan:
    """Read the request context and the pack's dictionaries into a plan for this request."""
    context = context or {}
    domain = context.get("domain") or None
    if domain is not None and domain not in DOMAINS:
        raise ValueError(f"Unknown domain {domain!r}; use one of {', '.join(DOMAINS)}")
    hint = (context.get("hint") or "").strip() or None
    locale = tgt if src == "en" else src
    domains = _load_pack_file(packs, locale, "domains", "domains.json")
    terms = _load_pack_file(packs, locale, "glossary", "glossary.json").get("terms", [])

    senses: list[Sense] = []
    if hint:  # hint senses first: "sewing instructions" decides "string" before any domain rule could
        for name, h in (domains.get("hints") or {}).items():
            if any(k in hint.lower() for k in h.get("keywords", [])):
                senses += [Sense(s["term"], re.compile(s["pattern"], re.I), s["rewrite"], s.get("sense", ""),
                                 f"hint:{name}") for s in h.get("senses", [])]
    if domain:
        hinted = {s.term for s in senses}
        senses += [Sense(s["term"], re.compile(s["pattern"], re.I), s["rewrite"], s.get("sense", ""),
                         f"domain:{domain}")
                   for s in (domains.get("domains", {}).get(domain, {}).get("senses") or []) if s["term"] not in hinted]

    protected = [t.strip() for t in context.get("protectedTerms") or [] if t and t.strip()]
    # English -> xx only: in an Indic sentence these Latin terms are copied as they are (pipeline mask_values)
    exact = [t["term"] for t in terms if t.get("preserveExact")] if src == "en" else []
    patterns = [re.compile(re.escape(t)) for t in sorted(set(protected), key=len, reverse=True)]
    patterns += [re.compile(word_pattern(t, case_sensitive=True)) for t in sorted(set(exact), key=len, reverse=True)]
    cues = {k: domains.get(k) for k in ("negation", "conditional", "direction", "months")}
    return ContextPlan(domain, hint, src, tgt, senses, tuple(patterns), protected,
                       list(domains.get("targetReplace") or []), dict(domains.get("ambiguous") or {}), cues,
                       terms=list(terms))
