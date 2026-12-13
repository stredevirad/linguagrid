"""I2: auto-repair (engine/repair.py) - a flagged sentence is repaired BEFORE a warning is shown.

Fast tests script the model with FakeBackend (it has no n-best, so the rewrite and split steps are tested); the slow
test runs the brief's own example through the real IndicTrans2 model.
"""
from __future__ import annotations

import pytest

from engine import api, repair
from tests.conftest import FakeBackend

UNLESS = "Do not export power to the grid unless the battery is above 20%."


def test_rewrites_keep_the_meaning():
    r = repair.rewrites(UNLESS)
    assert "Do not export power to the grid except when the battery is above 20%." in r
    assert "Do not export power to the grid if the battery is not above 20%." in r
    assert repair.rewrites("Do not restart until the fault is cleared.") == [
        "Do not restart before the fault is cleared."]
    assert repair.rewrites("Keep the breaker off until noon.") == []  # no negation: "before" would change it


def test_split_points_are_clause_boundaries():
    assert repair.split_points(UNLESS)[0] == ("Do not export power to the grid", "unless the battery is above 20%.")


def fake_rule(text: str, call: int) -> str:
    """First attempt loses 'unless' (reads as 'if'); the 'except when' rewrite keeps it (ഒഴികെ = except)."""
    if "except when" in text:
        return "ബാറ്ററി [0] മുകളിൽ ഒഴികെ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്."
    return "ബാറ്ററി [0] മുകളിലാണെങ്കിൽ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്."


def test_flagged_sentence_is_auto_repaired_and_reported(packs):
    r = api.translate({"text": UNLESS, "sourceLanguage": "en", "targetLanguage": "ml",
                       "context": {"domain": "solar"}}, backend=FakeBackend(fake_rule), packs=packs)
    seg = r["segments"][0]
    assert "ഒഴികെ" in r["text"] and seg["rung"] == "auto_repaired"
    assert seg["repair"]["method"] == "rewrite" and seg["repair"]["fixed"] == ["conditional_lost"]
    assert not [w for w in r["warnings"] if w["severity"] in ("error", "warning")]
    assert any(w["type"] == "auto_repaired" for w in r["warnings"])
    assert r["metrics"]["autoRepaired"] == 1 and r["metrics"]["repairAttempts"] == 1


def test_clean_sentence_never_runs_the_repair(packs):
    fake = FakeBackend(lambda t, n: "ഇൻവെർട്ടർ ഓഫ്‌ലൈനാണ്.")
    r = api.translate({"text": "The inverter is offline.", "sourceLanguage": "en", "targetLanguage": "ml",
                       "context": {"domain": "solar"}}, backend=fake, packs=packs)
    assert fake.calls == 1 and r["metrics"]["repairAttempts"] == 0 and r["metrics"]["autoRepaired"] == 0


def test_unrepairable_sentence_keeps_its_warning(packs):
    fake = FakeBackend(lambda t, n: "ബാറ്ററി [0] മുകളിലാണെങ്കിൽ കയറ്റുമതി ചെയ്യരുത്.")  # every attempt loses it
    r = api.translate({"text": UNLESS, "sourceLanguage": "en", "targetLanguage": "ml",
                       "context": {"domain": "solar"}}, backend=fake, packs=packs)
    assert [w["type"] for w in r["warnings"] if w["severity"] == "error"] == ["conditional_lost"]
    assert r["metrics"]["autoRepaired"] == 0 and r["metrics"]["repairAttempts"] == 1


@pytest.mark.slow
@pytest.mark.parametrize("tgt", ["ml", "hi"])
def test_real_model_unless_sentence_passes_every_safeguard(model, tgt):
    """The brief's example: the bare model flips 'unless' into 'if' in Malayalam; the shipped engine must end with a
    translation that keeps the condition (repaired or right first time), never a silent flip."""
    from engine.packs import manager
    r = api.translate({"text": UNLESS, "sourceLanguage": "en", "targetLanguage": tgt,
                       "context": {"domain": "solar"}}, backend=model, packs=manager())
    assert not [w for w in r["warnings"] if w["severity"] in ("error", "warning")], r
