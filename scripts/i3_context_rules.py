"""How the I3 context rules (13 Dec 2026) were written into packs/ml and packs/hi domains.json - kept for the record.

Re-running it replaces the rules marked "i3" with these. The packs are the source of truth: edit domains.json (or the
Packs tab editor) for changes, then scripts/build_packs.py. Measured by scripts/context_terms.py.
"""
import json
from pathlib import Path

ROOT = Path(r"C:\hack\linguagrid")
S, B, V, L = "solar", "battery_management", "service", "billing"
ART = r"(?:(?<=\bthe )|(?<=\bthis )|(?<=\byour )|(?<=\bour )|(?<=\bthat ))"
# a panel that is NOT a solar panel: electrical / main / junction box / control / distribution ... (13 Dec probe)
PANEL_GUARD = "".join(f"(?<!{w} )" for w in ("solar", "PV", "control", "distribution", "display", "LT", "HT", "DB",
                                             "MCB", "electrical", "main", "box", "switch", "breaker", "fuse", "meter",
                                             "combiner", "inverter", "front", "side", "door", "access", "wall"))
WEIGHT = r"(?!.*\b(?:kg|kilos?|kilograms?|tonnes?|tons?|lbs?|grams?|കിലോ|किलो)\b)"  # a real weight stays weight
# en -> xx: (term, domains, pattern, rewrite, sense); rewrite may use \1 (re.Match.expand)
EN = [
 ("trip", [S, V], r"\btrips\b(?!\s+to\b)", "switches off automatically for protection", "protective electrical interruption"),
 ("trip", [S, V], r"(?:(?<=\bwill )|(?<=\bmay )|(?<=\bcan )|(?<=\bmight )|(?<=\bcould )|(?<=\bnot )|(?<=\bto ))trip\b(?!\s+to\b)",
  "switch off automatically for protection", "protective electrical interruption"),
 ("trip", [S, V], r"(?:\bprotective )?(?:\bbreaker )?\btrip\b(?!\s+(?:to|from)\b)", "breaker trip", "protective electrical interruption"),
 ("load", [S, B], r"(?<!electrical )(?<!not )(?<!to )(?<!will )(?<!can )(?<!must )(?<!should )(?<!n't )\bload(s?)\b(?!\s+(?:the|it|them|this|that|shedding|up|on|more|less)\b)", r"electrical load\1", "electrical demand, not weight"),
 ("fault", [S, B, V], r"\ba fault\b(?!\s+code)", "an electrical fault", "electrical fault, not blame or software error"),
 ("fault", [S, B, V], r"\b(the|any|no) fault(s?)\b(?!\s+code)", r"\1 electrical fault\2", "electrical fault, not blame or software error"),
 ("array", [S], r"\ban (?:(?:PV|solar) )?array\b", "a solar panel array", "group of solar panels"),
 ("array", [S], r"(?<!panel )\b(?:(?:PV|solar) )?array(s?)\b", r"solar panel array\1", "group of solar panels"),
 ("panel", [S], PANEL_GUARD + r"\bpanel(s?)\b(?!\s+(?:discussion|member|meeting|soiling|meter|board|door)s?\b)",
  r"solar panel\1", "solar module, not a committee or board"),
 ("meter", [S, L], r"(?:(?<=\bthe )|(?<=\byour )|(?<=\bthis ))meter(s?)\b", r"electricity meter\1", "electricity meter, not a length"),
 ("net metering", [S, L], r"\bnet[- ]meter(?!ing)(s?)\b", r"net-metering electricity meter\1", "bidirectional electricity meter"),
 ("net metering", [S, L], r"\bnet[- ]metering\b(?! (?:for|of) )(?![- ](?:credits?|meters?|bills?|accounts?|scheme|arrangement|connection)\b)", "net metering for exported electricity", "billing credit for exported electricity"),
 ("breaker", [S, B, V], r"(?<!circuit )\bbreaker(s?)\b", r"circuit breaker\1", "electrical circuit breaker"),
 ("earth", [S, B, V], r"\b(?:earth|ground)(?=[- ](?:connection|wire|cable|pit|rod|terminal|electrode|resistance|leakage|fault|conductor|bar|strip)s?\b)",
  "earthing", "electrical earthing / grounding"),
 ("discharge", [S, B], r"(?:(?<=\bthe )|(?<=\ba )|(?<=\bdeep ))discharge\b(?!\s+(?:the|it|them|to|below)\b)", "battery discharge", "battery discharge, not release or dismissal"),
 ("capacity", [S], ART + r"capacity\b(?!\s+of\b)", "installed capacity", "installed power capacity"),
 ("capacity", [B], ART + r"capacity\b(?!\s+of\b)", "battery storage capacity", "battery storage capacity"),
 ("credit", [S, L], r"\bcredit (was|is|has been|will be|was not|is not|has not been) applied\b", r"credit \1 added to the bill", "bill credit, not a loan application"),
 ("bill", [S, L], ART + r"bill(s?)\b(?!\s+(?:of|for)\b)", r"electricity bill\1", "electricity bill"),
 ("service", [S, B], r"(?<=\bthe )service\b(?!\s+(?:ticket|request|visit|engineer|team|charge|fee|provider|interval|frequency)s?\b)",
  "maintenance service", "maintenance service"),
 ("ticket", [S, B, V], r"(?<!service )(?<!support )\bticket(s?)\b", r"service ticket\1", "service request ticket"),
]
# xx -> en: English post-edits when the domain matches AND the source has one of the cues (plain substrings)
TO_EN = {
 "ml": [
  ("load", [S, B], ["ഭാര"], r"\bweight\b" + WEIGHT, "load"),
  ("trip", [S, V], ["ട്രിപ്പ"], r"\b(?:journey|ride|tour)\b", "trip"),
  ("trip", [S, V], ["ട്രിപ്പ"], r"\btrips? to the\b", "trip of the"),
  ("trip", [S, V], ["ട്രിപ്പ"], r"(?<!breaker )(?<!protective )\btrip(s?)\b", r"protective trip\1"),
  ("fault", [S, B, V], ["തകരാ", "ഫോൾട്ട"], r"(?:(?<=\ba )|(?<=\bthe ))break\b|\b(?:defect|malfunction)(?=s?\b)", "fault"),
  ("panel", [S], ["പാനൽ"], PANEL_GUARD + r"\bpanel(s?)\b(?!\s+(?:meter|board|door)s?\b)", r"solar panel\1"),
  ("array", [S], ["നിര", "ശ്രേണി", "അറേ"], r"\bcolumn(s?)\b", r"array\1"),
  ("array", [S], ["നിര", "ശ്രേണി", "അറേ"], r"\b(?:range|series|row|line|chain)(?= of (?:the )?(?:solar )?(?:PV )?(?:panels|modules)\b)", "array"),
  ("string", [S, B, V], ["സ്ട്രിങ", "സ്ട്രിംഗ"], r"(?<!PV )\bstring(s?)\b", r"PV string\1"),
  ("string", [S, B, V], ["സ്ട്രിങ", "സ്ട്രിംഗ"], r"\bcorrupted\b", "damaged"),
  ("meter", [S, L], ["മീറ്റർ"], r"(?<![\d.] )(?<![\d.])(?<!electricity )(?<!energy )(?<!net )(?<!square )(?<!cubic )(?<!panel )\bmeter(s?)\b", r"electricity meter\1"),
  ("net metering", [S, L], ["നെറ്റ് മീറ്ററ"], r"\b[Tt]he net metering\b", "net metering"),
  ("breaker", [S, B, V], ["ബ്രേക്കർ"], r"(?<!circuit )\bbreaker(s?)\b", r"circuit breaker\1"),
  ("earth", [S, B, V], ["എർത്ത"], r"\bconnection to the earth\b", "earthing connection"),
  ("earth", [S, B, V], ["എർത്ത"], r"\bearth(?= (?:connection|wire|cable|pit|rod|terminal|electrode|resistance|leakage|conductor|bar|strip)s?\b)", "earthing"),
  ("cell", [B], ["സെൽ", "കോശ"], r"(?<!battery )(?<!solar )\bcell(s?)\b(?!\s*phones?\b)", r"battery cell\1"),
  ("discharge", [B], ["ഡിസ്ചാർജ"], r"(?<=\bthe )discharge\b(?!\s+(?:the|it|them)\b)", "battery discharge"),
  ("capacity", [S, B], ["ശേഷി"], r"\b(?:capabilit(?:y|ies)|abilit(?:y|ies)|potential|strength)\b", "capacity"),
  ("charge", [B], ["ചാർജ"], r"(?<=\bthe )charge\b(?!\s+(?:the|it|them)\b)", "battery charge"),
  ("charge", [L], ["ചാർജ"], r"(?<=\bthe )charges?\b", "fee"),
  ("credit", [S, L], ["ക്രെഡിറ്റ"], r"\bbill of credit\b", "bill as a credit"),
  ("service", [S, B], ["സർവീസ്", "സേവന"], r"(?<=\bthe )service\b(?!\s+(?:ticket|request|team|visit|engineer|centre|center|provider|number|charge|fee)s?\b)", "maintenance service"),
  ("ticket", [S, B, V], ["ടിക്കറ്റ"], r"\b[Pp]ay(?= (?:the |this |your )?(?:service )?ticket\b)", "close"),
  ("ticket", [S, B, V], ["ടിക്കറ്റ"], r"(?<!service )\bticket(s?)\b", r"service ticket\1"),
 ],
 "hi": [
  ("load", [S, B], ["भार"], r"\bweight\b" + WEIGHT, "load"),
  ("trip", [S, V], ["ट्रिप"], r"\b(?:journey|ride|tour)\b", "trip"),
  ("trip", [S, V], ["ट्रिप"], r"\btrips? to the\b", "trip of the"),
  ("trip", [S, V], ["ट्रिप"], r"(?<!breaker )(?<!protective )\btrip(s?)\b", r"protective trip\1"),
  ("fault", [S, B, V], ["खराबी", "दोष", "त्रुटि", "फॉल्ट"], r"\b(?:error|defect|flaw|malfunction)(s?)\b(?!\s+(?:message|code|log)s?\b)", r"fault\1"),
  ("panel", [S], ["पैनल"], PANEL_GUARD + r"\bpanel(s?)\b(?!\s+(?:meter|board|door)s?\b)", r"solar panel\1"),
  ("array", [S], ["सरणी", "श्रृंखला", "ऐरे"], r"\b(?:range|series|chain|row)(?= of (?:the )?(?:solar )?(?:PV )?(?:panels|modules)\b)", "array"),
  ("string", [S, B, V], ["स्ट्रिंग"], r"(?<!PV )\bstring(s?)\b", r"PV string\1"),
  ("string", [S, B, V], ["स्ट्रिंग"], r"\bcorrupted\b", "damaged"),
  ("meter", [S, L], ["मीटर"], r"(?<![\d.] )(?<![\d.])(?<!electricity )(?<!energy )(?<!net )(?<!square )(?<!cubic )(?<!panel )\bmeter(s?)\b", r"electricity meter\1"),
  ("net metering", [S, L], ["नेट मीटरिंग"], r"\b[Tt]he net metering\b", "net metering"),
  ("breaker", [S, B, V], ["ब्रेकर"], r"(?<!circuit )\bbreaker(s?)\b", r"circuit breaker\1"),
  ("earth", [S, B, V], ["अर्थिंग", "पृथ्वी"], r"\bconnection to the earth\b", "earthing connection"),
  ("earth", [S, B, V], ["अर्थिंग"], r"\bearth\b(?! day| fault)", "earthing"),
  ("earth", [S, B, V], ["पृथ्वी"], r"\bearth(?= (?:connection|wire|cable|pit|rod|terminal|electrode|resistance|leakage|conductor|bar|strip)s?\b)", "earthing"),
  ("earth", [S, B, V], ["अर्थ"], r"(?<=\s)Earthing\b", "earthing"),
  ("cell", [B], ["सेल", "कोशिका"], r"(?<!battery )(?<!solar )\bcell(s?)\b(?!\s*phones?\b)", r"battery cell\1"),
  ("discharge", [B], ["डिस्चार्ज", "निर्वहन"], r"(?<=\bthe )discharge\b(?!\s+(?:the|it|them)\b)", "battery discharge"),
  ("capacity", [S, B], ["क्षमता"], r"\b(?:capabilit(?:y|ies)|abilit(?:y|ies)|potential)\b", "capacity"),
  ("charge", [B], ["चार्ज"], r"(?<=\bthe )charge\b(?!\s+(?:the|it|them)\b)", "battery charge"),
  ("charge", [L], ["चार्ज", "शुल्क"], r"(?<=\bthe )charges?\b", "fee"),
  ("credit", [S, L], ["क्रेडिट"], r"\bbill of credit\b", "bill as a credit"),
  ("service", [S, B], ["सर्विस", "सेवा"], r"(?<=\bthe )service\b(?!\s+(?:ticket|request|team|visit|engineer|centre|center|provider|number|charge|fee)s?\b)", "maintenance service"),
  ("ticket", [S, B, V], ["टिकट"], r"\b(?:[Tt]urn off|[Ss]witch off)(?= (?:the |this |your )?(?:service )?ticket\b)", "close"),
  ("ticket", [S, B, V], ["टिकट"], r"(?<!service )\bticket(s?)\b", r"service ticket\1"),
 ],
}
NEW_AMBIGUOUS = {"fault": "an electrical fault (solar) or blame / a software error",
                 "earth": "electrical earthing (solar) or the planet / soil",
                 "ticket": "a service request ticket (service) or a travel ticket",
                 "load": "an electrical load (solar) or a weight / cargo"}

CLOSE = {"ml": r"change \1 service ticket status to closed", "hi": r"mark \1 service ticket as closed"}
for loc in ("ml", "hi"):
    en_rules = list(EN)
    en_rules.insert(len(EN) - 1, ("ticket", [S, B, V], r"\bclose (the|this|your|that) (?:service )?ticket\b", CLOSE[loc],
                                  "service request ticket"))
    p = ROOT / "packs" / loc / "domains.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for dom, spec in d["domains"].items():
        spec["senses"] = [s for s in spec.get("senses", []) if not s.get("i3")]
        for term, doms, pat, rew, sense in en_rules:
            if dom in doms:
                spec["senses"].append({"term": term, "pattern": pat, "rewrite": rew, "sense": sense, "i3": True})
    d["toEnglish"] = {
        "note": ("Indic -> English: after translation, when the request's domain is listed and the source contains one "
                 "of the cue words, 'find' (a regex on the English output) becomes 'replace'. general gets none. "
                 "Measured 13 Dec 2026 (evidence/context_terms.md)."),
        "rules": [{"term": t, "domains": doms, "cues": cues, "find": f, "replace": r}
                  for t, doms, cues, f, r in TO_EN[loc]]}
    d["ambiguous"].update(NEW_AMBIGUOUS)
    p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(loc, sum(len(v["senses"]) for v in d["domains"].values()), len(d["toEnglish"]["rules"]))
