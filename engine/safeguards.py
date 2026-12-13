"""Critical-information safeguards: compare a source sentence with its translation and warn about anything lost.

check(source, output, src, tgt, plan) -> list of warnings {type, severity, message, value, ...}.
(T2 fills this in: numbers incl. sign, decimals, %, units, dates, IDs/alarm codes, protected terms, negation,
conditionals, energy-flow direction.)
"""
from __future__ import annotations


def check(source: str, output: str, src: str, tgt: str, plan=None) -> list[dict]:
    return []
