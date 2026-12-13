"""Writes eval/context_false_positives.jsonl: sentences where NO context rule may fire (precision set, 13 Dec 2026).

Each line is translated with the given technical domain - the domain whose rules could misfire - and the context
must change nothing: no pre-edit of the English, no post-edit of the English output (contextApplied == []).
Technical and everyday sentences, both directions; written by hand for this project.
    scripts/context_false_positives.py runs them with the real model; tests/test_i3_context_terms.py replays them.
"""
import json
from pathlib import Path

S, B, V, L = "solar", "battery_management", "service", "billing"
EN = [
    ("The voltage range is 200 to 800 V.", S), ("Choose a price range for the quote.", L),
    ("The roof area is 50 square meters.", S), ("We planned a trip to Munnar next week.", S),
    ("Load the truck before noon.", S), ("Hang a string of lights on the gate.", S),
    ("Send the photo from your cell phone.", B), ("The office is on the ground floor.", S),
    ("The panel discussion starts at 10 AM.", S), ("The restaurant added a service charge.", L),
    ("I bought a bus ticket to Kochi.", V), ("Your electricity bill is ready and the meter reading is 4520.", L),
    ("The plant in my garden needs water.", S), ("He tripped over the cable near the inverter.", S),
    ("The fault was mine, not the installer's.", S), ("This array of options is confusing.", S),
    ("Earth is the third planet from the sun.", S), ("The service at the hotel was slow.", S),
    ("The discharge from the hospital was on Monday.", B), ("Check the capacity of the hall before the meeting.", S),
    ("Credit card payments are accepted.", L), ("The bill of the bird is yellow.", L),
    ("Close the ticket counter at 6 PM.", V), ("He is a record breaker in athletics.", S),
    ("The panel of judges will decide.", S), ("The load of laundry is ready.", S),
    ("Save the file before the trip.", S), ("The next generation of farmers uses phones.", S),
    ("The patient needs a heart operation.", S), ("A train ticket costs ₹450.", V),
    ("The ice breaker game was fun.", S), ("Keep the receipt after paying the bill at the restaurant.", L),
    ("The cell membrane protects the cell contents.", B), ("Charge your phone before the trip.", B),
    ("The doctor will discharge her tomorrow.", B), ("The prisoner was moved to a jail cell.", B),
]
NATIVE = [  # (lang, text, domain, what it means)
    ("ml", "മൂന്നാറിലേക്ക് ഒരു ട്രിപ്പ് പോയി.", S, "went on a trip to Munnar"),
    ("ml", "ഗേറ്റിൽ ഒരു സ്ട്രിങ് ലൈറ്റ് തൂക്കുക.", S, "hang string lights on the gate"),
    ("ml", "സെൽ ഫോണിൽ നിന്ന് ഫോട്ടോ അയയ്ക്കുക.", B, "send a photo from the cell phone"),
    ("ml", "ഓഫീസ് ഗ്രൗണ്ട് ഫ്ലോറിലാണ്.", S, "the office is on the ground floor"),
    ("ml", "പാനൽ ചർച്ച പത്ത് മണിക്ക് തുടങ്ങും.", S, "the panel discussion starts at ten"),
    ("ml", "ബസ് ടിക്കറ്റ് വാങ്ങി.", V, "bought a bus ticket"),
    ("ml", "റെസ്റ്റോറന്റ് സർവീസ് ചാർജ് ചേർത്തു.", L, "the restaurant added a service charge"),
    ("ml", "വോൾട്ടേജ് ശ്രേണി 200–800 V ആണ്.", S, "the voltage range is 200-800 V"),
    ("ml", "മുറിയുടെ വിസ്തീർണ്ണം 50 ചതുരശ്ര മീറ്റർ ആണ്.", S, "the room is 50 square meters"),
    ("ml", "ബാറ്ററിയുടെ ഭാരം 60 കിലോ ആണ്.", B, "the battery weighs 60 kg"),
    ("ml", "എന്റെ ഫോണിന്റെ ചാർജ് തീർന്നു.", B, "my phone ran out of charge"),
    ("ml", "വൈദ്യുതി ബിൽ തയ്യാറാണ്.", L, "the electricity bill is ready"),
    ("ml", "ടിക്കറ്റ് നിരക്ക് കൂടി.", V, "ticket fares went up"),
    ("ml", "അയാൾ കേബിളിൽ തട്ടി വീണു.", S, "he tripped over the cable"),
    ("ml", "ഭൂമി സൂര്യനെ ചുറ്റുന്നു.", S, "the earth goes round the sun"),
    ("hi", "हम मुन्नार की ट्रिप पर गए।", S, "we went on a trip to Munnar"),
    ("hi", "गेट पर लाइटों की स्ट्रिंग लटकाएँ।", S, "hang a string of lights on the gate"),
    ("hi", "सेल फोन से फोटो भेजें।", B, "send a photo from the cell phone"),
    ("hi", "दफ्तर ग्राउंड फ्लोर पर है।", S, "the office is on the ground floor"),
    ("hi", "पैनल चर्चा दस बजे शुरू होगी।", S, "the panel discussion starts at ten"),
    ("hi", "बस का टिकट खरीदा।", V, "bought a bus ticket"),
    ("hi", "रेस्टोरेंट ने सर्विस चार्ज जोड़ा।", L, "the restaurant added a service charge"),
    ("hi", "वोल्टेज रेंज 200 से 800 V है।", S, "the voltage range is 200 to 800 V"),
    ("hi", "कमरा 50 वर्ग मीटर का है।", S, "the room is 50 square meters"),
    ("hi", "बैटरी का भार 60 किलो है।", S, "the battery weighs 60 kg"),
    ("hi", "ट्रक में सामान लादें।", S, "load the goods into the truck"),
    ("hi", "उसकी क्षमता अद्भुत है।", S, "her ability is amazing"),
    ("hi", "गलती मेरी थी।", S, "the mistake was mine"),
    ("hi", "पृथ्वी सूर्य के चारों ओर घूमती है।", S, "the earth goes round the sun"),
    ("hi", "रेस्टोरेंट का बिल ज़्यादा था।", L, "the restaurant bill was high"),
]
rows = []
for i, (text, dom) in enumerate(EN, 1):
    for tgt in ("ml", "hi"):
        rows.append({"id": f"fp-en-{tgt}-{i:02d}", "src": "en", "tgt": tgt, "text": text, "domain": dom})
for i, (lang, text, dom, meaning) in enumerate(NATIVE, 1):
    rows.append({"id": f"fp-{lang}-en-{i:02d}", "src": lang, "tgt": "en", "text": text, "domain": dom,
                 "meaning": meaning})
out = Path(__file__).with_name("context_false_positives.jsonl")
out.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
print(len(rows), "rows ->", out)
