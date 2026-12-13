"""Auto-repair: before a safeguard warning is shown, try to find a translation that passes every safeguard.

Runs ONLY for a sentence the safeguards flagged (an error or warning about meaning or values), so a clean sentence
never pays for it. engine/api.translate calls repair_sentence(); the steps, cheapest first:

  a. n-best   the model's 4 best translations of the same input (beam 4, CTranslate2 num_hypotheses); the first one
              that passes every safeguard wins. One model call.
  b. rewrite  English -> xx only: meaning-preserving rewrites of the English that the model handles better
              ("A unless B" -> "A except when B" / "A if B is not true"; "do not A until B" -> "do not A before B").
              All rewrites in one batched model call.
  c. split    translate the sentence in two pieces at a clause boundary (before unless / until / if / when, or at a
              comma) and join them. One batched model call.
If nothing passes, the original translation and its warnings are kept: the UI then shows Edit / Use source.

A candidate is accepted only when the safeguards report no error and no warning for it against the ORIGINAL source
sentence (the same rules a judge sees), so a repair can never hide a problem: it can only replace a translation that
fails a check with one that passes it.
"""
from __future__ import annotations

import re
import time

from engine import pipeline, safeguards

# warning types the repair tries to fix (the meaning and value checks); info notes never trigger a repair
REPAIRABLE = {"negation_lost", "conditional_lost", "direction_flipped", "number_missing", "sign_changed",
              "number_added", "unit_missing", "id_altered", "protected_missing", "date_altered", "symbol_added",
              "missing_token", "extra_token"}

_AUX = r"\b(is|are|was|were|has|have|had|can|will|shall|should|must|may|does|do|did)\b"


def needs_repair(warnings: list[dict]) -> bool:
    return any(w.get("type") in REPAIRABLE and w.get("severity") in ("error", "warning") for w in warnings)


def rewrites(sentence: str) -> list[str]:
    """Meaning-preserving English rewrites for conditions the model tends to lose or flip."""
    out: list[str] = []
    m = re.search(r"\bunless\b\s+(.*?)([.!?]?)$", sentence, re.I)
    if m:
        head, cond, end = sentence[:m.start()], m.group(1), m.group(2)
        out.append(f"{head}except when {cond}{end}")
        aux = re.search(_AUX, cond)
        if aux:  # "unless the battery is above 20%" -> "if the battery is not above 20%"
            negated = cond[:aux.end()] + " not" + cond[aux.end():]
            out.append(f"{head}if {negated}{end}")
        else:
            out.append(f"{head}if it is not true that {cond}{end}")
    if re.search(safeguards.EN_NEGATION, sentence.lower()) and re.search(r"\buntil\b", sentence, re.I):
        out.append(re.sub(r"\buntil\b", "before", sentence, count=1, flags=re.I))  # do not A until B = before B
    return [r for r in out if r != sentence]


def split_points(sentence: str) -> list[tuple[str, str]]:
    """Two-piece splits at a clause boundary: before unless/until/if/when/only if, or after a comma."""
    out = []
    for m in re.finditer(r"\s(?=(?:only if|unless|until|if|when|while|because)\b)|(?<=,)\s", sentence, re.I):
        a, b = sentence[:m.start()].rstrip(" ,"), sentence[m.end():]
        if len(a.split()) >= 2 and len(b.split()) >= 2:
            out.append((a, b))
    return out[:2]


def repair_sentence(original: str, prepared: str, src: str, tgt: str, plan, backend, finish, mask_values,
                    extra_protect) -> dict | None:
    """Try n-best, rewrites, split; return {"text", "warnings", "method", "ms", "calls"} for the first candidate that
    passes every safeguard, or None. finish(text) = the same restore/post-fix/date step the normal path uses."""
    t0 = time.perf_counter()
    calls = 0

    def ok(text: str) -> list[dict] | None:
        w = safeguards.check(original, text, src, tgt, plan)
        return None if needs_repair(w) else w

    def result(text: str, warnings: list[dict], method: str) -> dict:
        return {"text": text, "warnings": warnings, "method": method,
                "ms": round((time.perf_counter() - t0) * 1000, 1), "calls": calls}

    # a. n-best (same input, beam 4)
    supported = getattr(backend, "translate_nbest_supported", None)  # engine/api's timing wrapper says so
    if supported is None:
        supported = hasattr(backend, "translate_nbest")
    if supported:
        calls += 1
        for attempt in pipeline.localize_nbest(prepared, src, tgt, backend=backend, n=4, mask_values=mask_values,
                                                extra_protect=extra_protect):
            if attempt.issues:
                continue
            text = finish(attempt.text)
            w = ok(text)
            if w is not None:
                return result(text, w, "n-best")

    # b. rewrites (English source only) and c. split - translated together in one batched call
    cands: list[tuple[str, list[str]]] = []
    if src == "en":
        cands += [("rewrite", [r]) for r in rewrites(prepared)]
    cands += [("split", [a, b]) for a, b in split_points(prepared)]
    if not cands:
        return None
    flat = [t for _, parts in cands for t in parts]
    calls += 1
    outs = pipeline.localize_batch(flat, src, tgt, mode="no_glossary", backend=backend, memory=False,
                                   extra_protect=extra_protect, mask_values=mask_values)
    k = 0
    for method, parts in cands:
        res = outs[k:k + len(parts)]
        k += len(parts)
        if any(r["issues"] for r in res):
            continue
        # pieces before the last lose their own full stop, so the joined text reads as one sentence
        text = finish(" ".join(r["text"].strip().rstrip(".।") if i < len(res) - 1 else r["text"].strip()
                               for i, r in enumerate(res)))
        w = ok(text)
        if w is not None:
            return result(text, w, method)
    return None
