"""I5: optional chunk mode (engine/chunks.py) and the optional Tamil pack.

Chunk mode: fragments are buffered until a sentence is complete, so a number, sign, unit or ID cut across fragments
reaches the model whole; results come out in order. Tamil: works both ways, and removing it changes nothing for
Malayalam and Hindi.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine import api, chunks
from tests.conftest import FakeBackend

KIT = json.loads((Path(__file__).resolve().parent.parent / "sample_content" / "evaluation" /
                  "optional_chunks.json").read_text(encoding="utf-8"))


def echo(text, call):
    return f"<{text}>"


def test_incomplete_fragments_are_buffered(packs):
    fake = FakeBackend(echo)
    s = chunks.ChunkSession({"sourceLanguage": "en", "targetLanguage": "ml", "context": KIT["context"]},
                            backend=fake, packs=packs)
    assert s.feed("INV-") == [] and s.feed("03 exported 125.") == []      # an ID and a decimal cut in half
    first = s.feed("4 kWh today. ")
    assert [x["source"] for x in first] == ["INV-03 exported 125.4 kWh today."]
    assert first[0]["completedByFragment"] == 3
    assert s.feed("The meter showed -") == []                              # a sign waiting for its number
    assert [x["source"] for x in s.feed("2.5 kW. ")] == ["The meter showed -2.5 kW."]
    assert [x["source"] for x in s.feed("Do not restart until the fault is resolved.")] == []  # no space yet
    assert [x["source"] for x in s.end()] == ["Do not restart until the fault is resolved."]
    sent = " ".join(t for call in fake.inputs for t in call)
    assert "125.4" not in sent  # protected values were hidden from the model as whole values ...
    assert all("125." not in t or "125.4" in t for call in fake.inputs for t in call)  # ... never half


def test_run_reports_order_and_time_to_first_segment(packs):
    r = chunks.run({**KIT, "targetLanguage": "hi"}, backend=FakeBackend(echo), packs=packs)
    assert [s["index"] for s in r["segments"]] == [0, 1, 2]
    assert [s["completedByFragment"] for s in r["segments"]] == [3, 5, 6]
    assert r["metrics"]["timeToFirstSegmentMs"] is not None and r["metrics"]["cached"] is False
    ready = [s["readyAtMs"] for s in r["segments"]]
    assert ready == sorted(ready) and ready[0] >= 2 * KIT["intervalMs"]  # fragment 3 arrives at 800 ms
    assert "125.4 kWh" in r["text"] and "-2.5 kW" in r["text"] and "INV-03" in r["text"]


def test_two_sentences_in_one_fragment_and_no_trailing_space(packs):
    s = chunks.ChunkSession({"sourceLanguage": "en", "targetLanguage": "ml"}, backend=FakeBackend(echo), packs=packs)
    out = s.feed("The inverter is online. The battery is full. The grid")
    assert [x["source"] for x in out] == ["The inverter is online.", "The battery is full."]
    assert [x["source"] for x in s.end()] == ["The grid"]


def test_chunk_route(packs, tmp_path):
    from fastapi.testclient import TestClient

    from server.app import create_app
    with TestClient(create_app(backend=FakeBackend(echo), db_path=tmp_path / "t.db", packs=packs)) as c:
        sample = c.get("/api/v2/chunk-sample").json()
        assert sample["chunks"] == KIT["chunks"]
        r = c.post("/api/v2/translate/chunks", json={**sample, "targetLanguage": "ml"}).json()
    assert len(r["segments"]) == 3 and r["metrics"]["fragments"] == 6


# ---- Tamil ----------------------------------------------------------------------------------------------------------
def test_removing_tamil_does_not_touch_malayalam_or_hindi(packs):
    fake = FakeBackend(echo)
    packs.remove("ta")
    assert "ta" not in packs.installed() and {"ml", "hi"} <= set(packs.installed())
    for tgt in ("ml", "hi"):
        r = api.translate({"text": "The inverter is online.", "sourceLanguage": "en", "targetLanguage": tgt,
                           "context": {"domain": "solar"}}, backend=fake, packs=packs)
        assert not [w for w in r["warnings"] if w["type"] == "pack_missing"]
    r = api.translate({"text": "The inverter is online.", "sourceLanguage": "en", "targetLanguage": "ta"},
                      backend=fake, packs=packs)
    assert [w["type"] for w in r["warnings"]] == ["pack_missing"]
    packs.import_pack(packs.source_dir / "ta")
    assert "ta" in packs.installed()


@pytest.mark.slow
@pytest.mark.parametrize("tgt", ["ml", "hi", "ta"])
def test_real_model_kit_chunks(model, tgt):
    from engine.packs import manager
    r = chunks.run({**KIT, "targetLanguage": tgt}, backend=model, packs=manager())
    assert len(r["segments"]) == 3
    assert all(v in r["text"] for v in ("INV-03", "125.4 kWh", "-2.5 kW"))
    assert not [w for s in r["segments"] for w in s["warnings"] if w["severity"] == "error"]


@pytest.mark.slow
@pytest.mark.parametrize("src, tgt, text", [
    ("en", "ta", "Do not export power to the grid unless the battery is above 20%."),
    ("ta", "en", "இன்வெர்ட்டர் E-21 பிழையைக் காட்டுகிறது; 15/01/2027 அன்று ₹2,450 செலுத்தவும்."),
])
def test_real_model_tamil_both_directions(model, src, tgt, text):
    from engine.packs import manager
    r = api.translate({"text": text, "sourceLanguage": src, "targetLanguage": tgt, "context": {"domain": "solar"}},
                      backend=model, packs=manager())
    assert r["text"] and not [w for w in r["warnings"] if w["severity"] == "error"], r["warnings"]
