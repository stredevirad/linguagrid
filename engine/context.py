"""Domain context for one translation request: what to protect, which domain vocabulary to use.

build(context, src, tgt, packs) -> ContextPlan, used by engine/api.py:
  plan.protect_patterns      regexes hidden behind [N] markers: the request's protectedTerms + the pack glossary's
                             preserveExact terms (kW, kWh, SOC, MPPT, ...)
  plan.glossary              the solar glossary (data/glossary.csv) for technical domains, None for "general"
                             (general text must never get solar terminology)
  plan.prepare_source(s)     English-side preparation of one sentence (domain sense choices - T2)
  plan.finish_target(t, s)   target-side preparation (preferred terms - T2)
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from engine.glossary import Glossary, get_glossary, word_pattern

TECHNICAL_DOMAINS = ("solar", "battery_management", "service", "billing")
DOMAINS = TECHNICAL_DOMAINS + ("general",)


@dataclass
class ContextPlan:
    domain: str | None
    hint: str | None
    src: str
    tgt: str
    glossary: Glossary | None
    protect_patterns: tuple = ()
    protected_terms: list[str] = field(default_factory=list)
    pack_terms: list[dict] = field(default_factory=list)

    def prepare_source(self, sentence: str) -> str:
        return sentence

    def finish_target(self, text: str, source: str) -> str:
        return text

    def applied_for(self, source: str) -> list[dict]:
        return []

    def describe(self) -> dict:
        return {"domain": self.domain, "hint": self.hint, "protectedTerms": self.protected_terms,
                "glossary": "solar glossary" if self.glossary else None}


def _pack_glossary_terms(packs, locale: str) -> list[dict]:
    try:
        folder = packs.install_dir / locale
        return json.loads((folder / packs.manifest(locale)["glossary"]).read_text(encoding="utf-8"))["terms"]
    except Exception:  # a missing/broken glossary file must not stop translation; api.py already checked the pack
        return []


def build(context: dict | None, src: str, tgt: str, packs) -> ContextPlan:
    context = context or {}
    domain = context.get("domain") or None
    if domain is not None and domain not in DOMAINS:
        raise ValueError(f"Unknown domain {domain!r}; use one of {', '.join(DOMAINS)}")
    locale = tgt if src == "en" else src
    terms = _pack_glossary_terms(packs, locale)
    protected = [t.strip() for t in context.get("protectedTerms") or [] if t and t.strip()]
    exact = [t["term"] for t in terms if t.get("preserveExact") and (domain is None or domain in t.get("domains", []))]
    patterns = [re.compile(re.escape(t)) for t in sorted(set(protected), key=len, reverse=True)]
    patterns += [re.compile(word_pattern(t, case_sensitive=True)) for t in sorted(set(exact), key=len, reverse=True)]
    glossary = get_glossary() if domain in TECHNICAL_DOMAINS else None
    return ContextPlan(domain, context.get("hint"), src, tgt, glossary, tuple(patterns), protected, terms)
