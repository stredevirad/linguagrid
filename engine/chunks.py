"""Optional chunk mode (sample_content/evaluation/optional_chunks.json): text arrives in fragments, e.g. from a
dictation box; translated sentences are emitted in order as soon as each one is complete.

    s = ChunkSession({"sourceLanguage": "en", "targetLanguage": "ml", "context": {...}})
    s.feed("INV-")              -> []          (incomplete: nothing to translate yet)
    s.feed("03 exported 125.")  -> []          ("125." may continue as a decimal - wait)
    s.feed("4 kWh today. ")     -> [segment 0] (a full sentence followed by a space: translate it now)
    s.end()                     -> the rest    (end of input: whatever is left is a sentence)

Buffering rules (why a fragment is held back):
  * a sentence is complete only when the sentence splitter (engine/segment.py) has found ANOTHER sentence after it,
    or when the buffer ends with . ! ? or । FOLLOWED BY WHITESPACE - so "125." (a number cut in half), "-" (a sign
    waiting for its number), "INV-" (an ID) or "kW" without its full stop are never translated alone;
  * each complete sentence goes through the normal engine/api.translate (context, protection, safeguards,
    auto-repair), so chunk mode never skips a safeguard.
Results come out in source order. Each segment records which fragment completed it and how long the translation
took; timeToFirstSegmentMs is measured from the first fragment to the first translated segment.
No network, no threads: the caller feeds fragments as they arrive.
"""
from __future__ import annotations

import re
import time

from engine import api, segment

_COMPLETE_END = re.compile(r"[.!?।]['\")\]]*\s+$")


class ChunkSession:
    def __init__(self, request: dict, *, backend=None, packs=None) -> None:
        self.request = {k: v for k, v in request.items() if k not in ("text", "chunks")}
        self.src = request.get("sourceLanguage", "en")
        self.backend, self.packs = backend, packs
        self.buffer = ""
        self.segments: list[dict] = []
        self.fragments = 0
        self.t0: float | None = None
        self.first_ms: float | None = None

    def feed(self, fragment: str) -> list[dict]:
        """Add one fragment; return the segments it completed (often none)."""
        if self.t0 is None:
            self.t0 = time.perf_counter()
        self.fragments += 1
        self.buffer += fragment
        done, self.buffer = self._split_complete(self.buffer)
        return self._translate(done)

    def end(self) -> list[dict]:
        """End of input: translate whatever is still buffered."""
        rest, self.buffer = self.buffer, ""
        return self._translate(rest)

    def _split_complete(self, text: str) -> tuple[str, str]:
        """(complete part, the rest to keep buffering)."""
        if _COMPLETE_END.search(text):
            return text, ""
        sents = [c for c in segment.split(text, self.src) if c.is_sentence]
        if len(sents) < 2:
            return "", text
        last = text.rfind(sents[-1].text)
        return text[:last], text[last:]

    def _translate(self, text: str) -> list[dict]:
        if not text.strip():
            return []
        t = time.perf_counter()
        r = api.translate({**self.request, "text": text.strip()}, backend=self.backend, packs=self.packs)
        out = []
        for seg in r.get("segments") or [{"source": text.strip(), "text": r["text"], "warnings": r["warnings"]}]:
            item = {"index": len(self.segments), "source": seg["source"], "text": seg["text"],
                    "warnings": seg["warnings"], "completedByFragment": self.fragments,
                    "translateMs": round((time.perf_counter() - t) * 1000, 1)}
            self.segments.append(item)
            out.append(item)
        if out and self.first_ms is None:
            self.first_ms = round((time.perf_counter() - self.t0) * 1000, 1)
        return out


def run(request: dict, *, backend=None, packs=None) -> dict:
    """Feed request["chunks"] in order (as the evaluation file describes) and report every emitted segment.

    The fragments are fed back to back; intervalMs (the file's 400 ms between fragments) is used to report when each
    segment would be ready if the fragments really arrived that far apart:
    readyAtMs = max(arrival of the completing fragment, previous segment ready) + its measured translate time."""
    s = ChunkSession(request, backend=backend, packs=packs)
    interval = float(request.get("intervalMs") or 0)
    events, ready = [], 0.0
    for i, fragment in enumerate(request.get("chunks") or []):
        for seg in s.feed(fragment):
            events.append(seg)
    if request.get("endOfInput", True):
        events += s.end()
    for seg in events:
        arrival = (seg["completedByFragment"] - 1) * interval
        ready = max(arrival, ready) + seg["translateMs"]
        seg["readyAtMs"] = round(ready, 1)
    return {"segments": events, "text": " ".join(e["text"] for e in events),
            "metrics": {"fragments": s.fragments, "segments": len(events), "timeToFirstSegmentMs": s.first_ms,
                        "simulatedFirstSegmentAtMs": events[0]["readyAtMs"] if events else None,
                        "intervalMs": interval, "cached": False}}
