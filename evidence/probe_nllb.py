"""Probe NLLB-600M int8 (CTranslate2) on SolYield-style strings: speed, placeholder survival, masking fix."""
import re, sys, time
import ctranslate2, sentencepiece as spm

M = sys.argv[1]
tr = ctranslate2.Translator(M, device="cpu", compute_type="int8", inter_threads=1, intra_threads=4)
sp = spm.SentencePieceProcessor(model_file=f"{M}/sentencepiece.model")
LANGS = {"hi": "hin_Deva", "ml": "mal_Mlym", "ta": "tam_Taml", "ar": "arb_Arab", "sw": "swh_Latn"}

def mt(texts, tgt, src="eng_Latn"):
    toks = [[src] + sp.encode(t, out_type=str) + ["</s>"] for t in texts]
    res = tr.translate_batch(toks, target_prefix=[[tgt]] * len(texts), beam_size=2, max_decoding_length=256)
    return [sp.decode(r.hypotheses[0][1:]) for r in res]

PROTECT = re.compile(r"\{\{?\s*\w+\s*\}?\}|%[sd]|<[^>]+>|\b\d+(?:\.\d+)?\s?(?:kWh|kWp|kW|MW|%)|\bSolYield\b|\bSungrow\b|\binverter ID\b")

def mask(text):
    found = []
    def sub(m):
        found.append(m.group(0)); return f"[{len(found)-1}]"
    return PROTECT.sub(sub, text), found

def unmask(text, found):
    for i, f in enumerate(found):
        text = re.sub(rf"\[\s*{i}\s*\]", lambda _: f, text, count=1)
    return text

SAMPLES = [
    "Your site {site_name} generated 412.5 kWh today, 8% below the expected yield.",
    "Hello {{customer}}, SolYield detected a fault on your Sungrow inverter. A technician will visit on %s.",
    "<b>Warning:</b> Clean the solar panels to recover lost generation.",
]

for code, tgt in LANGS.items():
    t0 = time.time(); raw = mt(SAMPLES, tgt); t1 = time.time()
    masked = [mask(s) for s in SAMPLES]
    fixed = [unmask(o, f) for o, (_, f) in zip(mt([m for m, _ in masked], tgt), masked)]
    print(f"\n=== {code} ({t1-t0:.1f}s for {len(SAMPLES)} sentences)")
    for s, r, fx, (_, f) in zip(SAMPLES, raw, fixed, masked):
        lost_raw = [x for x in f if x not in r]
        lost_fix = [x for x in f if x not in fx]
        print(f"  RAW  lost={lost_raw}: {r}")
        print(f"  MASK lost={lost_fix}: {fx}")
