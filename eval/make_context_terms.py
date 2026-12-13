"""Writes eval/context_terms.json: one context-contrast case per term, language and direction (I3, 13 Dec 2026).

Each case is translated twice - with its domain and with domain "general" - by scripts/context_terms.py (real model)
and checked in tests/test_i3_context_terms.py. expect = stems the domain output must contain (any one);
general_not = stems the general output must NOT contain (it must keep the everyday reading). Written by hand for this
project; none of it comes from the starter kit's evaluation files.
"""
import json
from pathlib import Path

S, B, V, L = "solar", "battery_management", "service", "billing"
EN = [  # term, English sentence, domain, {ml: expect}, {hi: expect}
    ("load", "The load is too high.", S, ["ഇലക്ട്രിക്കൽ", "വൈദ്യുത"], ["बिजली", "विद्युत"]),
    ("trip", "There was a trip at 3 PM.", S, ["ട്രിപ്പ"], ["ट्रिप"]),
    ("fault", "The fault is in the cable.", S, ["ഫോൾട്ട", "ഇലക്ട്രിക്കൽ"], ["दोष", "फॉल्ट", "विद्युत"]),
    ("panel", "Clean the panel.", S, ["സോളാർ"], ["सौर", "सोलर"]),
    ("array", "The array is offline.", S, ["പാനൽ"], ["पैनल"]),
    ("string", "The string is damaged.", S, ["സ്ട്രിങ"], ["स्ट्रिंग"]),
    ("meter", "Read the meter.", S, ["വൈദ്യുതി"], ["बिजली"]),
    ("net metering", "Net metering is active.", L, ["കയറ്റുമതി"], ["निर्यात"]),
    ("breaker", "The breaker is off.", S, ["സർക്യൂട്ട്"], ["सर्किट"]),
    ("earth", "Check the earth connection.", S, ["എർത്തിംഗ്", "എർത്തിങ്"], ["अर्थिंग"]),
    ("cell", "One cell is damaged.", B, ["ബാറ്ററി"], ["बैटरी"]),
    ("discharge", "The discharge was high.", B, ["ബാറ്ററി"], ["बैटरी"]),
    ("capacity", "Check the capacity.", S, ["ഇൻസ്റ്റാൾ", "സ്ഥാപിത"], ["स्थापित"]),
    ("charge", "The charge is too high.", B, ["ബാറ്ററി"], ["बैटरी"]),
    ("bill", "The bill is ready.", L, ["വൈദ്യുതി"], ["बिजली"]),
    ("credit", "The credit was applied.", L, ["ചേർ"], ["जोड़"]),
    ("service", "The service starts tomorrow.", S, ["മെയിന്റനൻസ്", "അറ്റകുറ്റ"], ["रखरखाव"]),
    ("ticket", "Close the ticket.", V, ["ക്ലോസ"], ["सर्विस", "सेवा"]),
]
XX = {  # term: (ml source, hi source, domain, English expect, general_not)
    "load": ("ഭാരം വളരെ കൂടുതലാണ്.", "भार बहुत अधिक है।", S, ["load"], ["load"]),
    "trip": ("ഇൻവെർട്ടറിന്റെ ട്രിപ്പ് പരിശോധിക്കുക.", "इन्वर्टर की ट्रिप की जाँच करें।", S, ["protective trip"], ["protective"]),
    "fault": ("കേബിളിൽ തകരാർ ഉണ്ട്.", "केबल में त्रुटि है।", S, ["fault"], []),
    "panel": ("പാനൽ വൃത്തിയാക്കുക.", "पैनल को साफ करें।", S, ["solar panel"], ["solar"]),
    "array": ("ഈ നിര ഓഫ്‌ലൈനാണ്.", "सौर पैनलों की श्रृंखला ऑफ़लाइन है।", S, ["array"], ["array"]),
    "string": ("സ്ട്രിങ് കേടായി.", "स्ट्रिंग खराब हो गई है।", S, ["PV string"], ["PV"]),
    "meter": ("മീറ്റർ റീഡിംഗ് എടുക്കുക.", "मीटर रीडिंग लें।", S, ["electricity meter"], ["electricity"]),
    "net metering": ("നെറ്റ് മീറ്ററിംഗ് സജീവമാണ്.", "नेट मीटरिंग सक्रिय है।", L, ["et metering"], []),
    "breaker": ("ബ്രേക്കർ ഓഫ് ചെയ്യുക.", "ब्रेकर बंद करें।", S, ["circuit breaker"], ["circuit"]),
    "earth": ("എർത്ത് കണക്ഷൻ പരിശോധിക്കുക.", "पृथ्वी कनेक्शन की जाँच करें।", S, ["earthing"], []),
    "cell": ("ഒരു സെൽ കേടായി.", "एक सेल खराब है।", B, ["battery cell"], ["battery"]),
    "discharge": ("ഡിസ്ചാർജ് കൂടുതലായിരുന്നു.", "डिस्चार्ज बहुत अधिक था।", B, ["battery discharge"], ["battery"]),
    "capacity": ("ശേഷി പരിശോധിക്കുക.", "क्षमता की जांच करें।", S, ["capacity"], []),
    "charge": ("ചാർജ് കൂടുതലാണ്.", "चार्ज बहुत अधिक है।", B, ["battery charge"], ["battery"]),
    "bill": ("ക്രെഡിറ്റ് ബില്ലിൽ ചേർത്തു.", "क्रेडिट बिल में जोड़ा गया।", L, ["as a credit"], []),
    "service": ("സർവീസ് നാളെ തുടങ്ങും.", "सेवा कल से शुरू होगी।", S, ["maintenance service"], ["maintenance"]),
    "ticket": ("ടിക്കറ്റ് അടയ്ക്കുക.", "टिकट बंद कर दें।", V, ["service ticket"], ["service"]),
}
# the bare model already gives the domain sense for these inputs; the rule only guards other readings, so "context
# changed the output" is not required (reported as such in evidence/context_terms.md)
ALREADY_RIGHT = {"ml-en-capacity", "hi-en-capacity", "ml-en-net metering", "hi-en-net metering", "ml-en-fault"}
GENERAL_NOT = {  # en -> xx: the general output keeps the everyday word (where the model's everyday word differs)
    "trip": {"ml": ["ട്രിപ്പ"], "hi": ["ट्रिप"]}, "earth": {"hi": ["अर्थिंग"]},
    "credit": {"hi": ["जोड़"]}, "array": {"ml": ["പാനൽ"], "hi": ["पैनल"]}, "panel": {"ml": ["സോളാർ"], "hi": ["सौर", "सोलर"]},
}

cases = []
for term, text, dom, ml, hi in EN:
    for tgt, exp in (("ml", ml), ("hi", hi)):
        cases.append({"id": f"en-{tgt}-{term}", "term": term, "src": "en", "tgt": tgt, "text": text, "domain": dom,
                      "expect": exp, "general_not": GENERAL_NOT.get(term, {}).get(tgt, []),
                      "already_right": False})
for term, (ml, hi, dom, exp, gen_not) in XX.items():
    for src, text in (("ml", ml), ("hi", hi)):
        cases.append({"id": f"{src}-en-{term}", "term": term, "src": src, "tgt": "en", "text": text, "domain": dom,
                      "expect": exp, "general_not": gen_not,
                      "already_right": f"{src}-en-{term}" in ALREADY_RIGHT})
out = Path(__file__).with_name("context_terms.json")
out.write_bytes((json.dumps(cases, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
print(len(cases), "cases ->", out)
