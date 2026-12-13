"""Chatbot / support conversations: each message is shown in the other side's language, with the original kept.

Language detection is engine/detect.py (script first, then Swahili/English word lists, then word shape; no model) - this module
does not detect anything itself.

Who speaks which language:
- participants maps each role to a language code or "auto", e.g. {"technician": "en", "owner": "auto"}.
- A role with a fixed language writes in that language. Messages of an "auto" role are detected one by one, so the
  site owner may switch language mid-conversation (the sample goes ml, ml, hi, sw).
- A message is translated into the language of the OTHER role: its fixed language, or, for an "auto" role, the
  language of that role's most recent message so far. If the other side has not written yet, its language is
  `default_lang` (None = leave the message untranslated). We do not look ahead: a live chat cannot either.
All messages with the same (source, target) pair go to the model in one localize_batch call.
"""
from __future__ import annotations

from engine import detect
from engine.formats.text import localize_texts, resolve_source, summarize

DEFAULT_PARTICIPANTS = {"technician": "en", "owner": "auto"}


def translate_message(message: str, source: str = "auto", target: str = "en", mode: str = "full",
                      **engine) -> dict:
    """One chat message (POST /api/chat/translate). Returns {detected, detection, text, issues, segments}."""
    detection = detect.detect_details(message) if source == "auto" else None
    src = detection["lang"] if detection else resolve_source(message, source)
    res = localize_texts([message], src, target, mode, **engine)[0]
    return {"detected": src, "detection": detection, "text": res["text"],
            "issues": summarize(res["segments"])["issues"], "segments": res["segments"]}


def localize_chat(messages: list[dict], participants: dict[str, str] | None = None, *,
                  default_lang: str | None = None, mode: str = "full", **engine) -> list[dict]:
    """Translate a whole conversation [{role, text}] (the Chat tab's replay).

    Returns, per message: {role, original, detected, detection, source_lang, target_lang, text, issues, segments}.
    detected/detection is what engine/detect.py says; source_lang is what was used (the fixed language for a
    fixed role). text == original when source and target are the same.
    """
    participants = participants or DEFAULT_PARTICIPANTS
    if len(participants) != 2:
        raise ValueError("a chat needs exactly two roles")
    last_lang: dict[str, str | None] = {role: None if lang == "auto" else lang for role, lang in participants.items()}

    plan = []
    for msg in messages:
        role = msg["role"]
        if role not in participants:
            raise ValueError(f"unknown role {role!r}; expected one of {list(participants)}")
        other = next(r for r in participants if r != role)
        detection = detect.detect_details(msg["text"])
        src = detection["lang"] if participants[role] == "auto" else participants[role]
        last_lang[role] = src
        tgt = last_lang[other] or default_lang or src
        plan.append((msg, detection, src, tgt))

    groups: dict[tuple[str, str], list[int]] = {}
    for i, (_, _, src, tgt) in enumerate(plan):
        groups.setdefault((src, tgt), []).append(i)
    translated: dict[int, dict] = {}
    for (src, tgt), idx in groups.items():
        for i, res in zip(idx, localize_texts([plan[i][0]["text"] for i in idx], src, tgt, mode, **engine)):
            translated[i] = res

    out = []
    for i, (msg, detection, src, tgt) in enumerate(plan):
        res = translated[i]
        out.append({"role": msg["role"], "original": msg["text"], "detected": detection["lang"],
                    "detection": detection, "source_lang": src, "target_lang": tgt, "text": res["text"],
                    "issues": summarize(res["segments"])["issues"], "segments": res["segments"]})
    return out
