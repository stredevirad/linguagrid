"""Unit tests for eval/metrics.py (no model)."""
from __future__ import annotations

from eval import metrics as m


def test_tokens_kept_counts_lost_and_duplicated_tokens():
    src = "Hello {{customer}}, inverter {inverter_id} made 412.5 kWh."
    assert m.tokens_kept(src, "നമസ്കാരം {{customer}}, {inverter_id} 412.5 kWh.") == (3, 3)
    assert m.tokens_kept(src, "नमस्ते {{ग्राहक}}, {inverter_id} 412.5 kWh.")[0] == 2      # placeholder name translated
    assert m.tokens_kept(src, "{{customer}} {{customer}} {inverter_id} 412.5 kWh")[0] == 2  # duplicated


def test_brands_kept():
    src = "SolYield found error E-21 on your Sungrow inverter INV-02."
    assert m.brands_kept(src, "SolYield ... E-21 ... Sungrow ... INV-02") == (4, 4)
    assert m.brands_kept(src, "सोलइल्ड ... E-21 ... सनग्रो ... INV-02") == (2, 4)
    assert m.brands_kept("Panel cleaning", "x") == (0, 0)


def test_tags_balanced():
    assert m.tags_balanced("<b>Warning:</b> clean it", "<b>ശ്രദ്ധിക്കുക:</b> വൃത്തിയാക്കുക")
    assert not m.tags_balanced("<b>Warning:</b> clean it", "ശ്രദ്ധിക്കുക: വൃത്തിയാക്കുക")
    assert not m.tags_balanced("The **lowest** day", "The lowest day")


def test_known_errors():
    assert m.known_errors("Your plant yield dropped.", "आपके संयंत्र की उपज गिर गई।", "hi") == 1
    assert m.known_errors("Restart the inverter.", "أعد تشغيل المحول.", "ar") == 1
    assert m.known_errors("Restart the inverter and the transformer.", "أعد تشغيل المحول.", "ar") == 0
    assert m.known_errors("Fine.", "ok ⁇", "sw") == 1


def test_hindi_full_stop():
    assert m.hindi_full_stop_ok("Site online.", "साइट ऑनलाइन है।") is True
    assert m.hindi_full_stop_ok("Site online.", "साइट ऑनलाइन है.") is False
    assert m.hindi_full_stop_ok("Site online", "साइट ऑनलाइन") is None


def test_malayalam_atomic_chillus():
    assert m.malayalam_atomic_chillus("അവൾ")
    assert not m.malayalam_atomic_chillus("അവള്‍")
