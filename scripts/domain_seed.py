"""Seed content for packs/<locale>/domains.json - the editable domain dictionaries of each language pack.

Written once by scripts/build_packs.py (only if the file does not exist yet, so edits in the app are kept).
After that the pack file is the source of truth; edit it in the Playground's dictionary editor or by hand.

English "senses" (the same in every pack, copied so each pack is self-contained): before an English sentence is
translated in a domain, an ambiguous word is rewritten into the unambiguous phrase that the model translates correctly.
Each phrase was chosen by measuring IndicTrans2 (evidence/context_probe_it2.txt): e.g. "plant" -> "solar power plant"
made Tamil say மின்சக்தி நிலையம் (power station) instead of ஆலை (factory); "generation" -> "electricity generation"
fixed "human generation" in all three languages; "grid export" -> "export of electricity to the grid" fixed Tamil's
"package shipments". General text gets NO senses (generalization: no solar terms in unrelated text).

Target lists per locale: negation and conditional cues, direction words (increase/decrease, import/export,
charge/discharge) and month names - used by engine/safeguards.py to check meaning survived translation - plus small
target-side fixes that apply only when the matching English sense was used.
"""
from __future__ import annotations

SENSES = {
    "solar": [
        {"term": "string", "pattern": r"(?<!PV )(?<!solar )(?<!panel )\bstrings\b", "rewrite": "PV strings",
         "sense": "series-connected PV modules"},
        {"term": "string", "pattern": r"(?<!PV )(?<!solar )(?<!panel )\bstring\b", "rewrite": "PV string",
         "sense": "series-connected PV modules"},
        {"term": "plant", "pattern": r"(?<!power )(?<!solar )\bplants?\b", "rewrite": "solar power plant",
         "sense": "power generation installation"},
        {"term": "generation", "pattern": r"(?<!electricity )(?<!power )(?<!energy )\bgeneration\b",
         "rewrite": "electricity generation", "sense": "electrical energy production"},
        {"term": "grid export", "pattern": r"\bgrid export\b", "rewrite": "export of electricity to the grid",
         "sense": "energy supplied to the grid"},
        {"term": "grid import", "pattern": r"\bgrid import\b", "rewrite": "import of electricity from the grid",
         "sense": "energy received from the grid"},
        {"term": "trip", "pattern": r"\btripped\b", "rewrite": "switched off automatically for protection",
         "sense": "protective electrical interruption"},
    ],
    "battery_management": [
        {"term": "charge", "pattern": r"\b(?:the|its|battery) charge\b(?! level)", "rewrite": "the battery charge level",
         "sense": "battery state of charge"},
        {"term": "cell", "pattern": r"(?<!battery )\bcells\b", "rewrite": "battery cells", "sense": "electrochemical unit"},
        {"term": "cell", "pattern": r"(?<!battery )\bcell\b", "rewrite": "battery cell", "sense": "electrochemical unit"},
        {"term": "grid export", "pattern": r"\bgrid export\b", "rewrite": "export of electricity to the grid",
         "sense": "energy supplied to the grid"},
        {"term": "grid import", "pattern": r"\bgrid import\b", "rewrite": "import of electricity from the grid",
         "sense": "energy received from the grid"},
        {"term": "string", "pattern": r"(?<!PV )(?<!solar )(?<!panel )\bstring\b", "rewrite": "PV string",
         "sense": "series-connected PV modules"},
    ],
    "service": [
        {"term": "string", "pattern": r"(?<!PV )(?<!solar )(?<!panel )\bstring\b", "rewrite": "PV string",
         "sense": "series-connected PV modules"},
        {"term": "plant", "pattern": r"(?<!power )(?<!solar )\bplants?\b", "rewrite": "solar power plant",
         "sense": "power generation installation"},
        {"term": "generation", "pattern": r"(?<!electricity )(?<!power )(?<!energy )\bgeneration\b",
         "rewrite": "electricity generation", "sense": "electrical energy production"},
        {"term": "trip", "pattern": r"\btripped\b", "rewrite": "switched off automatically for protection",
         "sense": "protective electrical interruption"},
    ],
    "billing": [
        {"term": "charge", "pattern": r"\bcharges\b(?!\s+(?:the|to|your|it|a|an)\b)", "rewrite": "fees",
         "sense": "fees or financial amounts"},
        {"term": "charge", "pattern": r"\bcharge\b(?!\s+(?:the|to|your|it|a|an)\b)", "rewrite": "fee",
         "sense": "fee or financial amount"},
    ],
    "general": [],
}

# hint keywords (lower case) -> extra senses; used with any domain, e.g. general + "sewing instructions"
HINTS = {
    "sewing": {"keywords": ["sewing", "thread", "stitch", "tailor", "textile", "fabric", "cloth"],
               "senses": [{"term": "string", "pattern": r"\bstrings\b", "rewrite": "threads", "sense": "thread or cord"},
                          {"term": "string", "pattern": r"\bstring\b", "rewrite": "thread", "sense": "thread or cord"}]},
}

# words whose meaning depends on the domain: without a domain (or in general text without a hint) a sentence that
# contains one gets an "ambiguous_term" note (the brief: "neutral or warning when ambiguous")
AMBIGUOUS = {
    "string": "a PV string (solar) or a thread/cord (general)",
    "plant": "a power plant (solar) or a living plant / factory",
    "charge": "battery charge (battery) or a fee (billing)",
    "export": "electricity supplied to the grid (solar) or goods/files",
    "trip": "a protective electrical trip (solar) or a journey",
    "generation": "electricity production (solar) or a group of people",
    "cell": "a battery cell or a spreadsheet/biological cell",
}

# cue syntax (engine/safeguards._cue_in): "-x" = a word ends with x, "x-" = a word starts with x, "a b" = phrase,
# "!w" = the word w never counts (ml അല്ലെങ്കിൽ "or" ends like a condition),
# otherwise a whole word. direction lists are stems matched anywhere in the text.
TARGET = {
    "ml": {
        "negation": ["അരുത്", "-രുത്", "ഇല്ല", "-ില്ല", "അല്ല", "-ാതെ", "വേണ്ട", "-േണ്ട", "പാടില്ല"],
        "conditional": {"if": ["എങ്കിൽ", "-െങ്കിൽ", "!അല്ലെങ്കിൽ", "!അതിനാൽ"],
                        "unless": ["-ില്ലെങ്കിൽ", "ഒഴികെ", "-ാതെ"],
                        "until": ["വരെ", "-വരെ"]},
        "direction": {"increase": ["വർദ്ധ", "വർധ", "കൂടി", "കൂട്ട", "ഉയർ", "കൂടുതൽ"],
                      "decrease": ["കുറ", "താഴ", "ഇടിവ്", "ഇടിഞ്ഞ", "വീണ", "വീഴ"],
                      "export": ["കയറ്റുമതി", "ഗ്രിഡിലേക്ക്", "വിതരണം"],
                      "import": ["ഇറക്കുമതി", "ഗ്രിഡിൽ നിന്ന്", "സ്വീകരി"],
                      "charge": ["ചാർജ്"], "discharge": ["ഡിസ്ചാർജ്"]},
        "months": ["ജനുവരി", "ഫെബ്രുവരി", "മാർച്ച്", "ഏപ്രിൽ", "മെയ്", "ജൂൺ", "ജൂലൈ", "ഓഗസ്റ്റ്", "സെപ്റ്റംബർ",
                   "ഒക്ടോബർ", "നവംബർ", "ഡിസംബർ"],
        "targetReplace": [],
    },
    "hi": {
        "negation": ["नहीं", "नही", "मत", "न", "ना", "बिना"],
        "conditional": {"if": ["अगर", "यदि"], "unless": ["जब तक", "अगर", "यदि", "सिवाय", "बिना"],
                        "until": ["तक"]},
        "direction": {"increase": ["वृद्धि", "बढ़", "बढ", "अधिक", "ज़्यादा", "ज्यादा"],
                      "decrease": ["कमी", "कम", "घट", "गिर"],
                      "export": ["निर्यात", "ग्रिड को", "ग्रिड में"], "import": ["आयात", "ग्रिड से"],
                      "charge": ["चार्ज"], "discharge": ["डिस्चार्ज"]},
        "months": ["जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर",
                   "दिसंबर"],
        "targetReplace": [],
    },
    "ta": {
        "negation": ["வேண்டாம்", "-வேண்டாம்", "இல்லை", "-இல்லை", "அல்ல", "-ாதே", "-ாமல்", "கூடாது", "-கூடாது",
                     "-ாது"],
        "conditional": {"if": ["என்றால்", "-ந்தால்", "-னால்", "-ால்", "!அதனால்", "!எனவே"], "unless": ["தவிர", "-ாவிட்டால்", "-ில்லையென்றால்"],
                        "until": ["வரை", "-வரை"]},
        "direction": {"increase": ["அதிகரி", "உயர்", "கூடு", "அதிக"], "decrease": ["குறை", "குறைந்", "சரிவு", "வீழ்"],
                      "export": ["ஏற்றுமதி", "தொகுப்புக்கு", "வழங்க"], "import": ["இறக்குமதி", "தொகுப்பிலிருந்து"],
                      "charge": ["சார்ஜ்"], "discharge": ["டிஸ்சார்ஜ்"]},
        "months": ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்",
                   "நவம்பர்", "டிசம்பர்"],
        # measured: Tamil keeps சரம் (a string of beads) even for "PV string" -> the loan word used by technicians
        "targetReplace": [{"domain": "solar", "whenSense": "string", "find": "சரம்", "replace": "ஸ்ட்ரிங்"},
                          {"domain": "service", "whenSense": "string", "find": "சரம்", "replace": "ஸ்ட்ரிங்"},
                          {"domain": "battery_management", "whenSense": "string", "find": "சரம்",
                           "replace": "ஸ்ட்ரிங்"}],
    },
}

DOMAIN_LABELS = {"solar": "Solar / electrical", "battery_management": "Battery management", "service": "Service",
                 "billing": "Billing", "general": "General text"}


def domains_file(locale: str) -> dict:
    """The initial packs/<locale>/domains.json."""
    t = TARGET[locale]
    return {
        "schemaVersion": 1,
        "locale": locale,
        "note": "Editable domain dictionary. senses = English pre-edits per domain (measured: "
                "evidence/context_probe_it2.txt); general gets none. negation/conditional/direction/months = cues "
                "the safeguards look for in this language. targetReplace = target-side fixes applied only when the "
                "matching English sense was used.",
        "domains": {d: {"label": DOMAIN_LABELS[d], "senses": SENSES[d]} for d in SENSES},
        "hints": HINTS,
        "ambiguous": AMBIGUOUS,
        "negation": t["negation"],
        "conditional": t["conditional"],
        "direction": t["direction"],
        "months": t["months"],
        "targetReplace": t["targetReplace"],
    }
