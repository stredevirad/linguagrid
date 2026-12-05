import sys
sys.argv=[sys.argv[0], sys.argv[1] if len(sys.argv)>1 else "../models/nllb-200-distilled-600M-int8"]
exec(open("probe_nllb.py").read().split("SAMPLES = [")[0])
S=["Your plant yield dropped because of soiling on string 3.",
   "Your plant energy output dropped because of dust on the panels of panel string 3.",
   "Raise a ticket under your AMC.",
   "Raise a service request under your annual maintenance contract."]
for code,t in LANGS.items():
    print("==",code); [print("  ",x) for x in mt(S,t)]
