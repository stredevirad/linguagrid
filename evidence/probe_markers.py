"""Which placeholder marker style survives NLLB-200 600M best across hi/ml/ta/ar/sw?"""
import re, sys, time
import ctranslate2, sentencepiece as spm

M = sys.argv[1]
tr = ctranslate2.Translator(M, device="cpu", compute_type="int8", intra_threads=2)
sp = spm.SentencePieceProcessor(model_file=f"{M}/sentencepiece.model")
LANGS = {"hi": "hin_Deva", "ml": "mal_Mlym", "ta": "tam_Taml", "ar": "arb_Arab", "sw": "swh_Latn"}

def mt(texts, tgt):
    toks = [["eng_Latn"] + sp.encode(t, out_type=str) + ["</s>"] for t in texts]
    res = tr.translate_batch(toks, target_prefix=[[tgt]] * len(texts), beam_size=2, max_decoding_length=256)
    return [sp.decode(r.hypotheses[0][1:]) for r in res]

# {N} = slot for a protected token
SENTS = [
    "Your site {0} generated {1} today, {2} below the expected output.",
    "Hello {0}, a technician will visit on {1}.",
    "{0} Clean the solar panels to recover lost output.",
    "Inverter {0} at {1} is offline since {2}.",
    "You saved {0} on electricity this week.",
    "Download language pack ({0}) to use offline.",
    "{0} open service requests need attention.",
    "Dust on the panels is reducing output by {0} per day.",
    "Your weekly report for {0} is ready. Open it in the {1} app.",
    "Call {0} if the inverter shows error {1}.",
]
DIGITS = str.maketrans("०१२३४५६७८९٠١٢٣٤٥٦٧٨٩൦൧൨൩൪൫൬൭൮൯௦௧௨௩௪௫௬௭௮௯", "0123456789" * 4)
STYLES = {
    "[0]":    lambda i: f"[{i}]",
    "{0}":    lambda i: f"{{{i}}}",
    "__0__":  lambda i: f"__{i}__",
    "XTOK0X": lambda i: f"XTOK{i}X",
    "ZZ0ZZ":  lambda i: f"ZZ{i}ZZ",
    "#0":     lambda i: f"#{i}",
    "⟦0⟧":    lambda i: f"⟦{i}⟧",
}
print(f"{'style':8} " + " ".join(f"{c:>12}" for c in LANGS) + "   total(raw/normalized)")
for name, mk in STYLES.items():
    tot = totn = n = 0; cells = []
    for code, tgt in LANGS.items():
        srcs, want = [], []
        for s in SENTS:
            k = len(re.findall(r"\{\d\}", s))
            srcs.append(re.sub(r"\{(\d)\}", lambda m: mk(int(m.group(1))), s)); want.append([mk(i) for i in range(k)])
        outs = mt(srcs, tgt)
        ok = okn = cnt = 0
        for o, w in zip(outs, want):
            on = o.translate(DIGITS)
            for m in w:
                cnt += 1; ok += o.count(m) == 1; okn += on.count(m) == 1
        cells.append(f"{ok}/{cnt}|{okn}/{cnt}"); tot += ok; totn += okn; n += cnt
    print(f"{name:8} " + " ".join(f"{c:>12}" for c in cells) + f"   {tot}/{n} raw, {totn}/{n} normalized")
