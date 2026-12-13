"""How the I3 context rules (13 Dec 2026) were written into packs/ml and packs/hi domains.json - kept for the record.

Re-running it replaces the rules marked "i3" with these, and adds the precision guards to the older rules (string,
plant, generation, tripped, operation, billing charge). The packs are the source of truth: edit domains.json (or the
Packs tab editor) for changes, then scripts/build_packs.py.

Precision first (Kirito, 13 Dec): a rule exists only for a misreading that was MEASURED, and every rule has guards
for the other readings found by eval/context_false_positives.jsonl (0 false fires required, tests/test_i3_*.py).
Dropped because the model already reads them right in every domain: meter, bill, a broad "service" and the
journey -> trip swap. Measured by scripts/context_terms.py and scripts/context_false_positives.py.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S, B, V, L = "solar", "battery_management", "service", "billing"
ART = r"(?:(?<=\bthe )|(?<=\bthis )|(?<=\byour )|(?<=\bour )|(?<=\bthat ))"


def not_after(*words: str) -> str:
    """Negative look-behinds: the match must not follow any of these words."""
    return "".join(f"(?<!{w} )" for w in words)


# "X of Y" where Y is not panels/modules: "array of options", "panel of judges" are not solar
NOT_OF_OTHER = r"(?! of (?!(?:the )?(?:\d+ )?(?:solar |PV )?(?:panels|modules|cells)\b))"
# a panel that is NOT a solar panel: electrical / main / junction box / control / distribution ... (13 Dec probe)
PANEL = (not_after("solar", "PV", "control", "distribution", "display", "LT", "HT", "DB", "MCB", "electrical", "main",
                   "box", "switch", "breaker", "fuse", "meter", "combiner", "inverter", "front", "side", "door", "access",
                   "wall", "instrument", "dashboard", "glass", "wooden", "expert")
         + r"\bpanel(s?)\b(?!\s+(?:discussion|member|meeting|soiling|meter|board|door|interview|of judges|of experts)s?\b)"
         + NOT_OF_OTHER)
WEIGHT = r"(?!.*\b(?:kg|kilos?|kilograms?|tonnes?|tons?|lbs?|grams?|കിലോ|किलो)\b)"  # a real weight stays weight
NOT_TRAVEL = not_after("bus", "train", "movie", "flight", "air", "cinema", "lottery", "parking", "concert", "plane",
                       "metro", "rail", "boat", "ferry", "match", "show", "entry", "speeding", "raffle",
                       "price of the", "cost of the", "fare of the", "price of a", "cost of a")
TICKET_NOUNS = r"(?!\s+(?:to|counter|office|booth|window|price|fare|booking|collector|machine)s?\b)"
BREAKER = not_after("circuit", "ice", "wave", "record", "law", "deal", "tie", "jaw", "wind", "rule", "strike") + \
    r"\bbreaker(s?)\b(?! of\b)"
CELL_GUARD = (not_after("battery", "prison", "jail", "stem", "blood", "brain", "skin", "spreadsheet", "excel", "table",
                        "padded", "holding", "police", "sleeper", "nerve", "egg", "fuel")
              + r"\bcell{0}\b(?!\s*phones?\b)(?!\s+(?:membranes?|walls?|division|biology|cultures?|towers?|numbers?|"
              r"block|mates?|contents?)\b)")
TRIP_EVENT = r"(?=\s+(?:at|on|in|occurred|happened|event|alarm|signal|log|count|reset|indicator|today|yesterday)\b)"
STRING_GUARD = (not_after("guitar", "violin", "kite", "apron", "tea", "puppet", "shoe", "text", "search", "query")
                + "{0}" + r"(?!\s+(?:lights?|lamps?|bulbs?|instruments?)\b)(?!\s+of\s+(?:lights?|beads?|pearls?|flags?|words?|characters?|lamps?|bulbs?|text|"
                r"numbers?|letters?|pearls|lies|wins|losses|events|questions))")

# en -> xx: (term, domains, pattern, rewrite, sense); rewrite may use \1 (re.Match.expand)
EN = [
 ("trip", [S, V], r"\btrips\b(?!\s+(?:to|over|on|up)\b)", "switches off automatically for protection",
  "protective electrical interruption"),
 ("trip", [S, V], r"(?:(?<=\bwill )|(?<=\bmay )|(?<=\bcan )|(?<=\bmight )|(?<=\bcould )|(?<=\bnot ))trip\b"
  r"(?!\s+(?:to|over|on|up)\b)", "switch off automatically for protection", "protective electrical interruption"),
 ("trip", [S, V], not_after("the", "my", "our", "your", "his", "her", "their", "school", "business", "road", "field",
                            "day", "site", "round", "return", "fishing", "shopping")
  + r"(?:\bprotective )?(?:\bbreaker )?\btrip\b" + TRIP_EVENT, "breaker trip", "protective electrical interruption"),
 ("load", [S, B], not_after("electrical", "not", "to", "will", "can", "must", "should", "n't", "truck", "work",
                            "washing", "laundry", "heavy")
  + r"\bload(s?)\b(?!\s+(?:the|it|them|this|that|shedding|up|on|more|less|into|onto)\b)(?! of (?!\d))",
  r"electrical load\1", "electrical demand, not weight"),
 ("fault", [S, B, V], r"\ba fault\b(?!\s+(?:code|of)\b)", "an electrical fault",
  "electrical fault, not blame or software error"),
 ("fault", [S, B, V], r"\b(the|any) fault(s?)\b(?!\s+(?:code|of)\b)"
  r"(?!\s+(?:was|is|lies|lay)\s+(?:mine|yours|his|hers|ours|theirs|with|entirely|not)\b)",
  r"\1 electrical fault\2", "electrical fault, not blame or software error"),
 ("array", [S], r"\ban (?:(?:PV|solar) )?array\b" + NOT_OF_OTHER, "a solar panel array", "group of solar panels"),
 ("array", [S], r"(?<!panel )\b(?:(?:PV|solar) )?array(s?)\b" + NOT_OF_OTHER, r"solar panel array\1",
  "group of solar panels"),
 ("panel", [S], PANEL, r"solar panel\1", "solar module, not a committee or board"),
 ("net metering", [S, L], r"\bnet[- ]meter(?!ing)(s?)\b", r"net-metering electricity meter\1",
  "bidirectional electricity meter"),
 ("net metering", [S, L], r"\bnet[- ]metering\b(?! (?:for|of) )"
  r"(?![- ](?:credits?|meters?|bills?|accounts?|scheme|arrangement|connection)\b)",
  "net metering for exported electricity", "billing credit for exported electricity"),
 ("breaker", [S, B, V], BREAKER, r"circuit breaker\1", "electrical circuit breaker"),
 ("earth", [S, B, V], r"\b(?:earth|ground)(?=[- ](?:connection|wire|cable|pit|rod|terminal|electrode|resistance|"
  r"leakage|fault|conductor|bar|strip)s?\b)", "earthing", "electrical earthing / grounding"),
 ("discharge", [S, B], r"(?:(?<=\bthe )|(?<=\ba )|(?<=\bdeep ))discharge\b"
  r"(?!\s+(?:the|it|them|to|below|from|of|papers|summary|letter|date)\b)", "battery discharge",
  "battery discharge, not release or dismissal"),
 ("capacity", [S], ART + r"capacity\b(?!\s+of\b)(?!\s+crowd)", "installed capacity", "installed power capacity"),
 ("capacity", [B], ART + r"capacity\b(?!\s+of\b)(?!\s+crowd)", "battery storage capacity", "battery storage capacity"),
 ("credit", [S, L], r"\bcredit (was|is|has been|will be|was not|is not|has not been) applied\b(?! to\b)(?! for\b)",
  r"credit \1 added to the bill", "bill credit, not a loan application"),
 ("service", [S, B], r"(?<=\bthe )service\b(?=\s+(?:is|was|has been)\s+(?:due|overdue|scheduled|pending|completed|"
  r"done|carried out)\b)", "maintenance service", "maintenance service"),
 ("ticket", [S, B, V], NOT_TRAVEL + r"(?<!service )(?<!support )\bticket(s?)\b" + TICKET_NOUNS, r"service ticket\1",
  "service request ticket"),
]
CLOSE = {"ml": r"change \1 service ticket status to closed", "hi": r"mark \1 service ticket as closed"}

# guards added to the older (pre-I3) English rules, by (term, rewrite) - pattern prefix + suffix
OLD_GUARDS = {
    "PV strings": (STRING_GUARD.format(r"(?<!PV )(?<!solar )(?<!panel )\bstrings\b"), None),
    "PV string": (STRING_GUARD.format(r"(?<!PV )(?<!solar )(?<!panel )\bstring\b"), None),
    "solar power plant": (not_after("power", "solar", "garden", "potted", "house", "tea", "water", "treatment",
                                    "manufacturing", "my", "your", "her", "his", "rubber", "coffee", "money", "indoor")
                          + r"\bplants?\b(?!\s+(?:pots?|leaves|seeds?|grows?|needs water|in (?:my|the|your) garden)\b)"
                          r"(?!\s+(?:a|the) (?:tree|seed|flower|garden)s?\b)", None),
    "electricity generation": (not_after("electricity", "power", "energy", "next", "young", "younger", "older",
                                         "future", "my", "our", "his", "her", "their", "every", "new", "previous")
                               + r"\bgeneration\b(?!\s+gap\b)(?! of (?:farmers|people|children|students|users|"
                               r"leaders|engineers|workers)\b)", None),
    "switched off automatically for protection": (r"\btripped\b(?!\s+(?:over|on|up)\b)", None),
    "operation of the equipment": (not_after("further", "surgical", "military", "rescue", "police", "heart", "eye",
                                             "knee", "the doctor's") + r"\boperation\b(?! of\b)", None),
    "battery cells": (CELL_GUARD.format("s"), None),
    "battery cell": (CELL_GUARD.format(""), None),
    "fees": (not_after("service", "delivery", "cover") + r"\bcharges\b(?!\s+(?:the|to|your|it|a|an)\b)", None),
    "fee": (not_after("service", "delivery", "cover") + r"\bcharge\b(?!\s+(?:the|to|your|it|a|an)\b)", None),
}

# xx -> en: English post-edits when the domain matches AND the source has one of the cues (plain substrings)
TO_EN = {
 "ml": [
  ("load", [S, B], ["ഭാര"], r"\bweight(?= (?:is|was) (?:too|very|much|quite|high|low|more|less|above|below)\b)"
   + WEIGHT, "load"),
  ("trip", [S, V], ["ട്രിപ്പ"], r"\btrips? (?:to|of) the (?=(?:inverter|breaker|relay|system|plant|panel|grid)\b)",
   "protective trip of the "),
  ("fault", [S, B, V], ["തകരാ", "ഫോൾട്ട"], r"(?:(?<=\ba )|(?<=\bthe ))break\b(?! (?:time|room|for)\b)|"
   r"\b(?:defect|malfunction)(?=s?\b)", "fault"),
  ("panel", [S], ["പാനൽ"], PANEL, r"solar panel\1"),
  ("array", [S], ["നിര", "ശ്രേണി", "അറേ"], r"(?<=\b[Tt]his )column(s?)\b|(?<=\b[Tt]he )column(s?)\b(?! of\b)",
   r"array\1\2"),
  ("array", [S], ["നിര", "ശ്രേണി", "അറേ"], r"\b(?:range|series|row|line|chain)(?= of (?:the )?(?:solar )?(?:PV )?"
   r"(?:panels|modules)\b)", "array"),
  ("string", [S, B, V], ["സ്ട്രിങ", "സ്ട്രിംഗ"], STRING_GUARD.format(r"(?<!PV )\bstring(s?)\b"), r"PV string\1"),
  ("string", [S, B, V], ["സ്ട്രിങ", "സ്ട്രിംഗ"], r"(?<=\bstring )(?:has been |is |was )?corrupted\b|"
   r"(?<=\bstring has been )corrupted\b", "damaged"),
  ("net metering", [S, L], ["നെറ്റ് മീറ്ററ"], r"\b[Tt]he net metering\b", "net metering"),
  ("breaker", [S, B, V], ["ബ്രേക്കർ"], BREAKER, r"circuit breaker\1"),
  ("earth", [S, B, V], ["എർത്ത"], r"\bconnection to the earth\b", "earthing connection"),
  ("earth", [S, B, V], ["എർത്ത"], r"\bearth(?= (?:connection|wire|cable|pit|rod|terminal|electrode|resistance|"
   r"leakage|conductor|bar|strip)s?\b)", "earthing"),
  ("cell", [B], ["സെൽ", "കോശ"], r"(?<!battery )(?<!solar )\bcell(s?)\b(?!\s*phones?\b)", r"battery cell\1"),
  ("discharge", [B], ["ഡിസ്ചാർജ"], r"(?<=\bthe )discharge\b(?!\s+(?:the|it|them|from|of)\b)", "battery discharge"),
  ("capacity", [S, B], ["ശേഷി"], r"(?<=\bthe )(?:capabilit(?:y|ies)|abilit(?:y|ies)|potential)\b", "capacity"),
  ("charge", [B], ["ചാർജ"], r"(?<=\bthe )charge\b(?!\s+(?:the|it|them|for|of)\b)", "battery charge"),
  ("charge", [L], ["ചാർജ"], not_after("service", "delivery") + r"(?<=\bthe )charges?\b", "fee"),
  ("credit", [S, L], ["ക്രെഡിറ്റ"], r"\bbill of credit\b", "bill as a credit"),
  ("service", [S, B], ["സർവീസ്"], r"(?<=\bthe )service\b(?=\s+(?:is|was|has been)\s+(?:due|overdue|scheduled|"
   r"pending|completed|done|carried out)\b)", "maintenance service"),
  ("ticket", [S, B, V], ["ടിക്കറ്റ"], r"\b[Pp]ay(?= (?:the |this |your )?(?:service )?ticket\b(?!\s+(?:price|fare)))",
   "close"),
  ("ticket", [S, B, V], ["ടിക്കറ്റ"], NOT_TRAVEL + r"(?<!service )\bticket(s?)\b" + TICKET_NOUNS, r"service ticket\1"),
 ],
 "hi": [
  ("load", [S, B], ["भार"], r"\bweight(?= (?:is|was) (?:too|very|much|quite|high|low|more|less|above|below)\b)"
   + WEIGHT, "load"),
  ("trip", [S, V], ["ट्रिप"], r"\btrips? (?:to|of) the (?=(?:inverter|breaker|relay|system|plant|panel|grid)\b)",
   "protective trip of the "),
  ("fault", [S, B, V], ["खराबी", "दोष", "त्रुटि", "फॉल्ट"], r"\b(?:error|defect|flaw|malfunction)(s?)\b"
   r"(?!\s+(?:message|code|log)s?\b)", r"fault\1"),
  ("panel", [S], ["पैनल"], PANEL, r"solar panel\1"),
  ("array", [S], ["सरणी", "श्रृंखला", "ऐरे"], r"\b(?:range|series|chain|row)(?= of (?:the )?(?:solar )?(?:PV )?"
   r"(?:panels|modules)\b)", "array"),
  ("string", [S, B, V], ["स्ट्रिंग"], STRING_GUARD.format(r"(?<!PV )\bstring(s?)\b"), r"PV string\1"),
  ("string", [S, B, V], ["स्ट्रिंग"], r"(?<=\bstring )(?:has been |is |was )?corrupted\b|"
   r"(?<=\bstring has been )corrupted\b", "damaged"),
  ("net metering", [S, L], ["नेट मीटरिंग"], r"\b[Tt]he net metering\b", "net metering"),
  ("breaker", [S, B, V], ["ब्रेकर"], BREAKER, r"circuit breaker\1"),
  ("earth", [S, B, V], ["अर्थिंग", "पृथ्वी"], r"\bconnection to the earth\b", "earthing connection"),
  ("earth", [S, B, V], ["अर्थिंग"], r"\bearth\b(?! day| fault|'s\b| is (?:round|the)\b)", "earthing"),
  ("earth", [S, B, V], ["पृथ्वी"], r"\bearth(?= (?:connection|wire|cable|pit|rod|terminal|electrode|resistance|"
   r"leakage|conductor|bar|strip)s?\b)", "earthing"),
  ("earth", [S, B, V], ["अर्थिंग"], r"(?<=\s)Earthing\b", "earthing"),
  ("cell", [B], ["सेल", "कोशिका"], r"(?<!battery )(?<!solar )\bcell(s?)\b(?!\s*phones?\b)", r"battery cell\1"),
  ("discharge", [B], ["डिस्चार्ज", "निर्वहन"], r"(?<=\bthe )discharge\b(?!\s+(?:the|it|them|from|of)\b)",
   "battery discharge"),
  ("capacity", [S, B], ["क्षमता"], r"(?<=\bthe )(?:capabilit(?:y|ies)|abilit(?:y|ies)|potential)\b", "capacity"),
  ("charge", [B], ["चार्ज"], r"(?<=\bthe )charge\b(?!\s+(?:the|it|them|for|of)\b)", "battery charge"),
  ("charge", [L], ["चार्ज", "शुल्क"], not_after("service", "delivery") + r"(?<=\bthe )charges?\b", "fee"),
  ("credit", [S, L], ["क्रेडिट"], r"\bbill of credit\b", "bill as a credit"),
  ("service", [S, B], ["सर्विस"], r"(?<=\bthe )service\b(?=\s+(?:is|was|has been)\s+(?:due|overdue|scheduled|"
   r"pending|completed|done|carried out)\b)", "maintenance service"),
  ("ticket", [S, B, V], ["टिकट"], r"\b(?:[Tt]urn off|[Ss]witch off)(?= (?:the |this |your )?(?:service )?ticket\b)",
   "close"),
  ("ticket", [S, B, V], ["टिकट"], NOT_TRAVEL + r"(?<!service )\bticket(s?)\b" + TICKET_NOUNS, r"service ticket\1"),
 ],
}
NEW_AMBIGUOUS = {"fault": "an electrical fault (solar) or blame / a software error",
                 "earth": "electrical earthing (solar) or the planet / soil",
                 "ticket": "a service request ticket (service) or a travel ticket",
                 "load": "an electrical load (solar) or a weight / cargo"}

if __name__ == "__main__":
    for loc in ("ml", "hi"):
        en_rules = list(EN)
        en_rules.insert(len(EN) - 1, ("ticket", [S, B, V], r"\bclose (the|this|your|that) (?:service )?ticket\b"
                                      + TICKET_NOUNS, CLOSE[loc], "service request ticket"))
        p = ROOT / "packs" / loc / "domains.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        for dom, spec in d["domains"].items():
            spec["senses"] = [s for s in spec.get("senses", []) if not s.get("i3")]
            for s in spec["senses"]:  # precision guards on the older rules
                if s["rewrite"] in OLD_GUARDS:
                    s["pattern"] = OLD_GUARDS[s["rewrite"]][0]
                if s["term"] == "cell" and "phone" not in s["pattern"]:
                    s["pattern"] += r"(?!\s*phones?\b)"
            for term, doms, pat, rew, sense in en_rules:
                if dom in doms:
                    spec["senses"].append({"term": term, "pattern": pat, "rewrite": rew, "sense": sense, "i3": True})
        d["toEnglish"] = {
            "note": ("Indic -> English: after translation, when the request's domain is listed and the source contains "
                     "one of the cue words, 'find' (a regex on the English output) becomes 'replace'. general gets "
                     "none. Measured 13 Dec 2026 (evidence/context_terms.md, evidence/context_false_positives.md)."),
            "rules": [{"term": t, "domains": doms, "cues": cues, "find": f, "replace": r}
                      for t, doms, cues, f, r in TO_EN[loc]]}
        d["ambiguous"].update(NEW_AMBIGUOUS)
        p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        print(loc, sum(len(v["senses"]) for v in d["domains"].values()), len(d["toEnglish"]["rules"]))
