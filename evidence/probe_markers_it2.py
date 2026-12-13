"""Which placeholder marker style does IndicTrans2 keep best? (13 Dec 2026, event day)
Masks 12 SolYield sentences with engine/protect.py, writes the markers in several styles, translates en->ml/hi/ta,
and counts markers that come back exactly once (spacing ignored). Output: evidence/marker_survival_it2.txt"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import protect
from engine.backends.indictrans2_ct2 import IndicTrans2Backend

SENTS = [
    "Hello {{customer}}, inverter INV-03 at {site_name} stopped at 14:05.",
    "Your system generated 18.6 kWh today, 12% below forecast.",
    "Error E-37 was detected on {{inverter}}; a technician will visit on 2027-01-11.",
    "Battery SOC fell from 85% to 20% and the meter showed -2.5 kW.",
    "The service charge is INR 12500 with a 7.5% discount.",
    "Panel cleaning at DEMO-PV-1001 is scheduled for {{date}} at 9:30 AM.",
    "Grid export was 125.4 kWh and import was 3.2 kWh.",
    "Call {{phone}} if alarm 039 is still active after {{minutes}} minutes.",
    "We propose scheduled maintenance for the {{capacity}} kWp {{category}} solar plant at site {{siteId}}.",
    "Prepared for {{customerName}}. Proposal reference: {{proposalId}}.",
    "Battery inspection is included for the {{batteryCapacity}} kWh storage system.",
    "This offer is valid until {{validUntil}}.",
]
STYLES = {"bracket": "[{}]", "zz": "ZZ{}ZZ", "id": "<ID{}>", "hash": "#{}", "brace": "{{{}}}"}
READ = {"bracket": r"\[\s*{}\s*\]", "zz": r"ZZ\s*{}\s*ZZ", "id": r"<\s*ID\s*{}\s*>", "hash": r"#\s*{}(?!\d)",
        "brace": r"\{{\s*{}\s*\}}"}

b = IndicTrans2Backend(beam_size=4, intra_threads=4)
masked = [protect.mask(s) for s in SENTS]
lines = []
for style, tpl in STYLES.items():
    texts = [protect._CANONICAL.sub(lambda m: tpl.format(m.group(1)), m.text) for m in masked]
    row = []
    for tgt in ("ml", "hi", "ta"):
        outs = b.translate_batch(texts, "en", tgt)
        ok = total = 0
        for m, out in zip(masked, outs):
            for n in range(len(m.tokens)):
                total += 1
                ok += len(re.findall(READ[style].format(n), out)) == 1
        row.append(f"{tgt} {ok}/{total}")
    lines.append(f"{style:8s} {'  '.join(row)}")
    print(lines[-1], flush=True)
Path(__file__).with_name("marker_survival_it2.txt").write_text(
    "IndicTrans2 200M (beam 4), 12 sentences, markers kept exactly once (spacing ignored):\n" + "\n".join(lines) + "\n",
    encoding="utf-8")
