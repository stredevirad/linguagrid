"""The reusable translation module: one function, plain dicts in and out, no web code.

    translate({"text": ..., "sourceLanguage": "en", "targetLanguage": "ml",
               "context": {"domain": "solar", "protectedTerms": ["INV-03"], "glossaryOverrides": {...}},
               "baseline": False})
    -> {"text": ..., "warnings": [...], "metrics": {...}, "segments": [...]}

What happens (engine/pipeline.py does steps 3-6 for every sentence):
  1. checks that the language pack for the non-English side is installed and active (engine/packs.py) - otherwise a
     "pack_missing" warning and no translation (never a network call);
  2. splits the text into sentences, keeping line breaks (engine/segment.py);
  3. cleans the input (engine/normalize.py: native digits -> 0-9, an ALL-CAPS English sentence -> sentence case)
     and builds the context (engine/context.py): domain sense choices, protected terms, preferred target terms;
  4. protect -> translate -> restore -> post-fix -> validate + retry ladder (pipeline.localize_batch, memory=False);
  5. critical-information safeguards compare every source sentence with its translation (engine/safeguards.py);
  6. auto-repair (engine/repair.py): a sentence with an error-level warning is tried again (n-best beam 4, then
     meaning-preserving rewrites, then a clause split); a candidate is kept only if every safeguard passes against
     the ORIGINAL source, and the sentence then carries an "auto_repaired" info note;
  7. anything still wrong keeps its warning, which the UI can act on (edit, or use the source text for that sentence).
For Indic -> English, step 3 also has English post-edits (domains.json "toEnglish": cue word in the source + domain).
baseline=True is the bare model on the same sentences (no protection, context, post-fix or safeguards repair) -
the "baseline vs customized" comparison of the brief.

NO translation memory is used here: scored inference must be uncached (metrics.cached is always false). Phase 1
(proposals) keeps its own store of approved variants instead.

metrics = {latencyMs, preprocessMs, inferenceMs, postprocessMs, segments, retries, model, cached, autoRepaired,
repairAttempts, repairMs}: latencyMs is the
whole call; inferenceMs is the time inside the model; preprocessMs is the time before the first model call;
postprocessMs is the rest (restore, post-fixes, validation, retries' non-model time, safeguards).
"""
from __future__ import annotations

import re
import time
from datetime import date

from engine import context as context_mod
from engine import locale_fmt
from engine import langs, normalize, pipeline, protect, repair, safeguards, segment
from engine.packs import PackError, manager


class _TimedBackend:
    """Wraps a backend to measure the time spent inside the model, and when the first model call started."""

    def __init__(self, inner) -> None:
        self.inner = inner
        self.name = inner.name
        self.cache_id = getattr(inner, "cache_id", None)
        self.marker_styles = getattr(inner, "marker_styles", ("bracket", "zz"))
        self.model_ms = 0.0
        self.first_call_at: float | None = None
        self.calls = 0
        self.cold_start = False  # True when this request had to load the model first (included in inferenceMs)

    def translate_nbest(self, texts, src, tgt, n=4):
        """n-best translations (auto-repair only); timed and counted like translate_batch."""
        t0 = time.perf_counter()
        try:
            return self.inner.translate_nbest(texts, src, tgt, n)
        finally:
            self.model_ms += (time.perf_counter() - t0) * 1000
            self.calls += 1

    def __getattr__(self, name):  # translate_nbest only exists when the real backend has it
        if name == "translate_nbest_supported":
            return hasattr(self.inner, "translate_nbest")
        raise AttributeError(name)

    def translate_batch(self, texts, src, tgt):
        t0 = time.perf_counter()
        if self.first_call_at is None:
            self.first_call_at = t0
        loaded = getattr(self.inner, "loaded", None)
        if callable(loaded) and hasattr(self.inner, "load") and asset_needed(src, tgt) not in loaded():
            self.cold_start = True
        try:
            return self.inner.translate_batch(texts, src, tgt)
        finally:
            self.model_ms += (time.perf_counter() - t0) * 1000
            self.calls += 1

_MONTHS = ("january|february|march|april|may|june|july|august|september|october|november|december")
_DMY = re.compile(rf"\b(\d{{1,2}}) ({_MONTHS}) (\d{{4}})\b", re.I)
_MDY = re.compile(rf"\b({_MONTHS}) (\d{{1,2}}),? (\d{{4}})\b", re.I)
# no year ("1 February", "March 3"): case-sensitive month names, so the verb "may" is never read as a month
_DM = re.compile(rf"\b(\d{{1,2}}) ({_MONTHS.title()})\b(?! \d{{4}})")
_MD = re.compile(rf"\b({_MONTHS.title()}) (\d{{1,2}})\b(?!,? \d{{4}})(?![\d:])")


def localize_dates(text: str, tgt: str, keep=()) -> str:
    """English dates with a month NAME ("31 January 2027", "January 31, 2027", "1 February") that were protected (so the model
    could not change them) are written the target language's way: ml "2027 ജനുവരി 31", hi "31 जनवरी 2027".
    Day and year stay digits, so the safeguards still check them; ISO dates (2027-01-31) are left as they are.
    keep: the request's protectedTerms - a date the user protected is kept exactly as written."""
    if tgt == "en":
        return text

    def fmt(m: re.Match, day: str, month: str, year: str) -> str:
        if any(m.group(0) in k or k in m.group(0) for k in keep):
            return m.group(0)
        n = _MONTHS.split("|").index(month.lower()) + 1
        return locale_fmt.format_date(date(int(year), n, int(day)), tgt)

    def fmt_no_year(m: re.Match, day: str, month: str) -> str:
        if any(m.group(0) in k or k in m.group(0) for k in keep):
            return m.group(0)
        n = _MONTHS.split("|").index(month.lower()) + 1
        try:  # 2024 is a leap year, so "29 February" is valid; the year is not printed
            return locale_fmt.format_day_month(date(2024, n, int(day)), tgt)
        except ValueError:
            return m.group(0)

    text = _DMY.sub(lambda m: fmt(m, m.group(1), m.group(2), m.group(3)), text)
    text = _MDY.sub(lambda m: fmt(m, m.group(2), m.group(1), m.group(3)), text)
    text = _DM.sub(lambda m: fmt_no_year(m, m.group(1), m.group(2)), text)
    return _MD.sub(lambda m: fmt_no_year(m, m.group(2), m.group(1)), text)


def asset_needed(src: str, tgt: str) -> str:
    """Which model asset a direction uses (en-indic or indic-en)."""
    return "en-indic" if src == "en" else "indic-en"


def regional_side(src: str, tgt: str) -> str:
    return tgt if src == "en" else src


def translate(request: dict, *, backend=None, packs=None) -> dict:
    """Translate request["text"]; see the module docstring for the request and result shapes."""
    t_start = time.perf_counter()
    text = request.get("text") or ""
    src = request.get("sourceLanguage") or "en"
    tgt = request.get("targetLanguage") or "ml"
    ctx = request.get("context") or {}
    baseline = bool(request.get("baseline"))
    warnings: list[dict] = []
    for code in (src, tgt):
        langs.get(code)
    if src == tgt or "en" not in (src, tgt):
        raise ValueError("Translate between English and one installed regional language (en<->ml/hi/ta).")

    packs = packs or manager()
    try:
        packs.require(regional_side(src, tgt))
    except PackError as e:
        return {"text": "", "warnings": [{"type": "pack_missing", "severity": "error", "message": str(e)}],
                "metrics": _metrics(t_start, None, 0, 0, None), "segments": []}

    timed = _TimedBackend(backend or pipeline.get_backend())
    chunks = segment.split(text, src)
    sentences = [c.text for c in chunks if c.is_sentence]

    if baseline:
        results = pipeline.localize_batch(sentences, src, tgt, mode="raw", backend=timed) if sentences else []
        # the same safeguards REPORT on the bare output (nothing is repaired): baseline vs customized comparison
        check_plan = context_mod.build({"protectedTerms": (ctx or {}).get("protectedTerms") or []}, src, tgt, packs)
        seg_out, warnings = [], []
        for i, r in enumerate(results):
            w = safeguards.check(r["source"], r["text"], src, tgt, check_plan)
            warnings += [{**x, "segment": i} for x in w]
            seg_out.append({"source": r["source"], "text": r["text"], "warnings": w, "rung": "raw", "protected": []})
        out_text = segment.join(chunks, [s["text"] for s in seg_out])
        return {"text": out_text, "warnings": warnings, "segments": seg_out, "baseline": True,
                "separators": _separators(chunks), "metrics": _metrics(t_start, timed, len(sentences), 0, timed)}

    plan = context_mod.build(ctx, src, tgt, packs)
    prepared = [plan.prepare_source(normalize.prepare(s, src, plan.protected_terms)) for s in sentences]
    results = (pipeline.localize_batch(prepared, src, tgt, mode="full" if plan.glossary else "no_glossary",
                                       backend=timed, glossary=plan.glossary, memory=False,
                                       extra_protect=plan.protect_patterns if src == "en" else (),
                                       mask_values=protect.en_kinds(tgt) if src == "en" else protect.XX_EN_KINDS)
               if prepared else [])
    seg_out, retries, repaired, repair_tries, repair_ms = [], 0, 0, 0, 0.0
    mask_values = protect.en_kinds(tgt) if src == "en" else protect.XX_EN_KINDS
    extra = plan.protect_patterns if src == "en" else ()
    for original, r in zip(sentences, results):
        def finish(t: str, original=original) -> str:
            return localize_dates(plan.finish_target(t, original), tgt, plan.protected_terms)
        out = finish(r["text"])
        seg_warnings = [_issue_warning(i) for i in r["issues"] if i["type"] != "fallback_split"]
        if r["fallback_split"]:
            seg_warnings.append({"type": "fallback_split", "severity": "warning",
                                 "message": "Translated in pieces around protected values; check the word order."})
        seg_warnings += safeguards.check(original, out, src, tgt, plan)
        rung, repair_info = r["rung"], None
        if repair.needs_repair(seg_warnings):  # step 7b: auto-repair BEFORE a warning is shown (flagged only)
            repair_tries += 1
            fixed = repair.repair_sentence(original, r["source"], src, tgt, plan, timed, finish, mask_values, extra)
            if fixed:
                repaired += 1
                repair_ms += fixed["ms"]
                fixed_types = sorted({w["type"] for w in seg_warnings if w["type"] in repair.REPAIRABLE})
                repair_info = {"method": fixed["method"], "fixed": fixed_types, "before": out}
                out, rung = fixed["text"], "auto_repaired"
                seg_warnings = fixed["warnings"] + [{
                    "type": "auto_repaired", "severity": "info", "value": fixed["method"],
                    "message": f"Auto-repaired ({fixed['method']}): the first translation failed "
                               f"{', '.join(fixed_types)}; this one passes every check."}]
        seg_warnings += plan.notes_for(original)
        retries += r["rung"] in ("zz_retry", "split", "needs_review")
        seg_out.append({"source": original, "prepared": r["source"], "text": out, "warnings": seg_warnings,
                        "rung": rung, "protected": r["protected_tokens"], "repair": repair_info,
                        "contextApplied": plan.applied_for(original)})
    for i, s in enumerate(seg_out):
        for w in s["warnings"]:
            warnings.append({**w, "segment": i})
    out_text = segment.join(chunks, [s["text"] for s in seg_out])
    return {"text": out_text, "warnings": warnings, "segments": seg_out, "baseline": False,
            "separators": _separators(chunks),
            "context": plan.describe(),
            "metrics": {**_metrics(t_start, timed, len(sentences), retries, timed), "autoRepaired": repaired,
                        "repairAttempts": repair_tries, "repairMs": round(repair_ms, 1)}}


def _separators(chunks) -> list[str]:
    """The text before each sentence and after the last one (len = sentences + 1), so a UI can rebuild the full text
    after editing one sentence: sep[0] + seg[0] + sep[1] + ... + seg[n-1] + sep[n]."""
    seps, current = [], ""
    for c in chunks:
        if c.is_sentence:
            seps.append(current)
            current = ""
        else:
            current += c.text
    return seps + [current]


def _issue_warning(issue: dict) -> dict:
    return {"type": issue["type"], "severity": "error" if issue["type"] in ("missing_token", "extra_token") else
            "warning", "message": issue.get("message", issue["type"]), "value": issue.get("token")}


def _metrics(t_start: float, timed, n_segments: int, retries: int, backend) -> dict:
    total = (time.perf_counter() - t_start) * 1000
    model_ms = timed.model_ms if timed else 0.0
    pre = ((timed.first_call_at - t_start) * 1000) if (timed and timed.first_call_at) else 0.0
    return {"latencyMs": round(total, 1), "preprocessMs": round(pre, 1), "inferenceMs": round(model_ms, 1),
            "postprocessMs": round(max(total - pre - model_ms, 0.0), 1), "segments": n_segments,
            "retries": retries, "modelCalls": timed.calls if timed else 0,
            "model": backend.name if backend else None, "cached": False,
            "coldStart": bool(timed and timed.cold_start)}


def translate_texts(texts: list[str], src: str, tgt: str, ctx: dict | None = None, *, backend=None,
                    packs=None) -> dict:
    """Translate many short texts in ONE batched model call (Phase 1: every block, heading and label of a proposal).

    Same steps as translate() for each sentence (context, protection incl. {{placeholders}}, post-fix, retry ladder,
    safeguards, uncached). Returns {"items": [{text, warnings}], "metrics": {...}}; raises PackError if the language
    pack is missing (the caller turns it into a visible message).
    """
    t_start = time.perf_counter()
    packs = packs or manager()
    packs.require(regional_side(src, tgt))
    timed = _TimedBackend(backend or pipeline.get_backend())
    plan = context_mod.build(ctx or {}, src, tgt, packs)
    layouts, flat = [], []
    for text in texts:
        chunks = segment.split(text, src)
        layouts.append(chunks)
        flat += [c.text for c in chunks if c.is_sentence]
    prepared = [plan.prepare_source(normalize.prepare(s, src, plan.protected_terms)) for s in flat]
    results = (pipeline.localize_batch(prepared, src, tgt, mode="no_glossary", backend=timed, memory=False,
                                       extra_protect=plan.protect_patterns if src == "en" else (),
                                       mask_values=protect.en_kinds(tgt) if src == "en" else protect.XX_EN_KINDS) if prepared else [])
    outs, warns = [], []
    for original, r in zip(flat, results):
        out = localize_dates(plan.finish_target(r["text"], original), tgt, plan.protected_terms)
        w = [_issue_warning(i) for i in r["issues"] if i["type"] != "fallback_split"]
        if r["fallback_split"]:
            w.append({"type": "fallback_split", "severity": "warning",
                      "message": "Translated in pieces around protected values; check the word order."})
        outs.append(out)
        warns.append(w + safeguards.check(original, out, src, tgt, plan))
    items, k = [], 0
    for chunks in layouts:
        n = sum(c.is_sentence for c in chunks)
        items.append({"text": segment.join(chunks, outs[k:k + n]), "warnings": [x for ws in warns[k:k + n] for x in ws]})
        k += n
    retries = sum(r["rung"] in ("zz_retry", "split", "needs_review") for r in results)
    return {"items": items, "metrics": _metrics(t_start, timed, len(flat), retries, timed)}
