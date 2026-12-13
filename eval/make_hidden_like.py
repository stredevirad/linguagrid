"""Write eval/hidden_like.jsonl: about 40 NEW inputs per direction (en->ml, ml->en, en->hi, hi->en), written on
13 Dec 2026 for the robustness round. None is taken from the starter kit. Each line:
  {"id", "src", "tgt", "category", "context": {"domain": ...}, "text"}
category: solar | battery | billing | service | passage | general (general text must not get solar terms).
Run: .venv\\Scripts\\python eval\\make_hidden_like.py
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "hidden_like.jsonl"

EN = [
    ("solar", "Set the export limit to -2.5 kW at night."),
    ("battery", "Battery SOC must stay between 20–80% during the monsoon."),
    ("service", "The technician will arrive at 4:30 PM on 15/01/2027."),
    ("billing", "Your invoice INV-2027-0042 of ₹12,450.75 is due on 2027-02-05."),
    ("solar", "Inverter INV-07 raised alarm E-21 at 06:45 and tripped twice."),
    ("solar", "Do not open the DC isolator unless the inverter shows 0 V."),
    ("battery", "Charge the battery only if the grid voltage is above 210 V."),
    ("solar", "Keep the breaker off until the earth fault is cleared."),
    ("solar", "Generation increased by 12% while grid import decreased by 8%."),
    ("battery", "The battery discharged 4.2 kWh overnight and charged 5.1 kWh by noon."),
    ("solar", "Export to the grid fell from 18.6 kWh to 11.2 kWh after the panels were shaded."),
    ("billing", "A late fee of $25 will be added if payment is not received by 10 March 2027."),
    ("billing", "A net metering credit of ₹1,830 was applied to your March bill."),
    ("service", "Service ticket SR-4471 was closed on 3 Jan 2027 after the meter was replaced."),
    ("service", "Never clean the panels between 11 AM and 3 PM."),
    ("service", "If the alarm E-07 appears again, restart the inverter once and call support."),
    ("solar", "The current on string 3 dropped to 0.8 A, which is below the expected 8–9 A range."),
    ("solar", "The temperature reached 47 °C and the output was limited to 4.5 kW."),
    ("billing", "Please pay €140.00 before 31/12/2026 to avoid disconnection."),
    ("battery", "Cell voltage must not exceed 3.65 V during charging."),
    ("solar", "The site DEMO-PV-2204 has a capacity of 75 kWp and a 30 kWh battery."),
    ("battery", "Reduce the charging current by 50% if the battery temperature rises above 45 °C."),
    ("solar", "The fault was not caused by the inverter."),
    ("solar", "Do not export power unless the meter reading is confirmed."),
    ("service", "Our engineer cannot visit on Sunday, 20 December."),
    ("solar", "Import from the grid should not exceed 3 kW between 6 PM and 10 PM."),
    ("passage", "Yesterday the plant produced 412.5 kWh. The inverter INV-02 stopped at 14:10 because of grid "
                "overvoltage. It restarted automatically after 15 minutes. Please check the string fuses before "
                "Friday."),
    ("passage", "Your bill for November is ₹3,240. It includes a fixed charge of ₹150 and GST at 18%. If you pay by "
                "5 December, you get a 2% discount. Contact support if any amount looks wrong."),
    ("passage", "The battery bank was discharged to 15% last night. Do not let it go below 10%. Charge it from the "
                "solar panels first, and use the grid only if the sky stays cloudy until 2 PM."),
    ("passage", "The service visit is booked for 9:00–11:00 AM on 22/01/2027. The technician will replace meter "
                "M-5521 and test the earthing. The power will be off for about 30 minutes."),
    ("general", "The city council approved a new bus route that will start running on 1 February."),
    ("general", "The parcel left the warehouse at 7:15 AM and should arrive within 2–3 days."),
    ("general", "Boil the rice for 12 minutes, then let it rest for 5 minutes before serving."),
    ("general", "Pull the string tight and tie a double knot before cutting the thread."),
    ("general", "The plant on my balcony needs water every two days."),
    ("general", "Our school trip to the museum was cancelled because of heavy rain."),
    ("general", "The charge for the concert ticket is 500 rupees."),
    ("general", "She works at a garment factory near the river."),
    ("general", "Add a pinch of salt and stir until the sugar dissolves."),
    ("general", "The train to Kochi will depart from platform 3 at 18:40."),
]
DOMAIN = {"solar": "solar", "battery": "battery_management", "billing": "billing", "service": "service",
          "passage": None, "general": "general"}
PASSAGE_DOMAIN = ["solar", "billing", "battery_management", "service"]

ML = [
    ("solar", "ഇൻവെർട്ടർ E-21 കാണിക്കുന്നു, grid export 125.4 kWh."),
    ("battery", "ബാറ്ററി ചാർജ് 20%-ൽ താഴെ പോകരുത്."),
    ("solar", "ഇന്നലെ പ്ലാന്റ് 312.6 kWh വൈദ്യുതി ഉൽപ്പാദിപ്പിച്ചു."),
    ("solar", "INV-03 ഇൻവെർട്ടർ രാവിലെ 7:45-ന് ഓഫായി."),
    ("solar", "ഫോൾട്ട് പരിഹരിക്കുന്നതുവരെ ഇൻവെർട്ടർ റീസ്റ്റാർട്ട് ചെയ്യരുത്."),
    ("billing", "നിങ്ങളുടെ ബിൽ തുക ₹2,450 ആണ്, അവസാന തീയതി 15/01/2027."),
    ("solar", "ഗ്രിഡ് വോൾട്ടേജ് 250 V-ന് മുകളിലാണെങ്കിൽ എക്സ്പോർട്ട് നിർത്തുക."),
    ("battery", "ബാറ്ററി ഡിസ്ചാർജ് ചെയ്യുമ്പോൾ താപനില 45 °C കവിയരുത്."),
    ("service", "ടെക്നീഷ്യൻ നാളെ ഉച്ചയ്ക്ക് 2 മണിക്ക് വരും."),
    ("service", "സർവീസ് ടിക്കറ്റ് SR-1029 അടച്ചു."),
    ("solar", "ഈ മാസം ഗ്രിഡിൽ നിന്നുള്ള ഇറക്കുമതി 15% കുറഞ്ഞു."),
    ("solar", "സോളാർ പാനലുകളിൽ പൊടി ഉള്ളതിനാൽ ഉൽപ്പാദനം കുറഞ്ഞു."),
    ("billing", "മീറ്റർ റീഡിംഗ് സ്ഥിരീകരിക്കാതെ പണം അടയ്ക്കരുത്."),
    ("billing", "നെറ്റ് മീറ്ററിംഗ് ക്രെഡിറ്റ് ₹640 നിങ്ങളുടെ അക്കൗണ്ടിൽ ചേർത്തു."),
    ("solar", "സ്ട്രിംഗ് 2-ലെ കറന്റ് -0.5 A ആയി രേഖപ്പെടുത്തി."),
    ("battery", "ബാറ്ററി 80% വരെ മാത്രം ചാർജ് ചെയ്യുക."),
    ("solar", "മഴയുള്ള ദിവസങ്ങളിൽ ഉൽപ്പാദനം 30–40% വരെ കുറയാം."),
    ("service", "ബ്രേക്കർ ട്രിപ്പ് ആയാൽ ഉടൻ ഞങ്ങളെ വിളിക്കുക."),
    ("service", "പാനൽ വൃത്തിയാക്കുന്നതിന് മുമ്പ് DC ഐസൊലേറ്റർ ഓഫ് ചെയ്യുക."),
    ("service", "2027 മാർച്ച് 3-ന് ഇൻസ്പെക്ഷൻ നടക്കും."),
    ("battery", "ബാറ്ററി ചാർജ് ചെയ്യുന്നില്ല, പക്ഷേ ഡിസ്ചാർജ് ചെയ്യുന്നു."),
    ("solar", "എക്സ്പോർട്ട് കൂടി, ഇമ്പോർട്ട് കുറഞ്ഞു."),
    ("billing", "നിങ്ങളുടെ ഇൻവോയ്സ് INV-2027-118-ലെ തുക $120.50 ആണ്."),
    ("service", "എർത്തിംഗ് ഇതുവരെ പരിശോധിച്ചിട്ടില്ല."),
    ("passage", "ഇന്ന് രാവിലെ 10:15-ന് ഇൻവെർട്ടർ E-07 അലാറം കാണിച്ചു. ഞങ്ങൾ അത് റീസ്റ്റാർട്ട് ചെയ്തു. ഇപ്പോൾ ഉൽപ്പാദനം "
                "സാധാരണ നിലയിലാണ്."),
    ("passage", "നവംബർ മാസത്തെ ബിൽ ₹1,980 ആണ്. ഡിസംബർ 10-ന് മുമ്പ് അടച്ചാൽ 2% ഇളവ് ലഭിക്കും. വൈകിയാൽ ₹50 പിഴ "
                "ഈടാക്കും."),
    ("passage", "ബാറ്ററി ഇന്നലെ രാത്രി 12% വരെ ഡിസ്ചാർജ് ആയി. 10%-ൽ താഴെ പോകാൻ അനുവദിക്കരുത്. ആദ്യം സോളാറിൽ നിന്ന് "
                "ചാർജ് ചെയ്യുക."),
    ("passage", "സർവീസ് സന്ദർശനം 22/01/2027-ന് രാവിലെ 9 മുതൽ 11 വരെയാണ്. ടെക്നീഷ്യൻ മീറ്റർ M-5521 മാറ്റും. ഏകദേശം 30 "
                "മിനിറ്റ് വൈദ്യുതി ഉണ്ടാകില്ല."),
    ("general", "നാളെ സ്കൂളിന് അവധിയാണ്."),
    ("general", "ഈ കറി ഉണ്ടാക്കാൻ 20 മിനിറ്റ് എടുക്കും."),
    ("general", "നൂൽ സൂചിയിൽ കോർത്ത് രണ്ട് തവണ കെട്ടുക."),
    ("general", "ട്രെയിൻ വൈകുന്നേരം 6:40-ന് എറണാകുളത്ത് എത്തും."),
    ("general", "നഗരസഭ ഫെബ്രുവരി 1 മുതൽ പുതിയ ബസ് റൂട്ട് ആരംഭിക്കും."),
    ("general", "എന്റെ വീട്ടിലെ ചെടികൾക്ക് എല്ലാ ദിവസവും വെള്ളം ഒഴിക്കണം."),
    ("general", "പാർസൽ 2–3 ദിവസത്തിനുള്ളിൽ എത്തും."),
    ("general", "അരി 12 മിനിറ്റ് വേവിക്കുക."),
    ("service", "Inverter ഓഫ് ആണ്, please check ചെയ്യുക."),
    ("battery", "Battery SOC 35% ആണ്, grid import തുടരുന്നു."),
    ("battery", "ഗ്രിഡ് ലഭ്യമല്ലെങ്കിൽ ബാറ്ററിയിൽ നിന്ന് മാത്രം വൈദ്യുതി ഉപയോഗിക്കുക."),
    ("service", "കണക്ഷൻ പരിശോധിക്കുന്നതുവരെ സിസ്റ്റം ഓൺ ചെയ്യരുത്."),
]

HI = [
    ("solar", "इन्वर्टर E-21 दिखा रहा है, grid export 125.4 kWh है।"),
    ("battery", "बैटरी चार्ज 20% से नीचे नहीं जाना चाहिए।"),
    ("solar", "कल प्लांट ने 312.6 kWh बिजली पैदा की।"),
    ("solar", "INV-03 इन्वर्टर सुबह 7:45 बजे बंद हो गया।"),
    ("solar", "जब तक फॉल्ट ठीक नहीं होता, इन्वर्टर को रीस्टार्ट न करें।"),
    ("billing", "आपका बिल ₹2,450 है, अंतिम तिथि 15/01/2027 है।"),
    ("solar", "अगर ग्रिड वोल्टेज 250 V से ऊपर है तो एक्सपोर्ट बंद करें।"),
    ("battery", "डिस्चार्ज के दौरान बैटरी का तापमान 45 °C से अधिक नहीं होना चाहिए।"),
    ("service", "तकनीशियन कल दोपहर 2 बजे आएगा।"),
    ("service", "सर्विस टिकट SR-1029 बंद कर दिया गया है।"),
    ("solar", "इस महीने ग्रिड से आयात 15% कम हुआ।"),
    ("solar", "सोलर पैनलों पर धूल होने से उत्पादन घट गया।"),
    ("billing", "मीटर रीडिंग की पुष्टि किए बिना भुगतान न करें।"),
    ("billing", "नेट मीटरिंग क्रेडिट ₹640 आपके खाते में जोड़ा गया।"),
    ("solar", "स्ट्रिंग 2 का करंट -0.5 A दर्ज किया गया।"),
    ("battery", "बैटरी को केवल 80% तक चार्ज करें।"),
    ("solar", "बारिश के दिनों में उत्पादन 30–40% तक घट सकता है।"),
    ("service", "अगर ब्रेकर ट्रिप हो जाए तो तुरंत हमें कॉल करें।"),
    ("service", "पैनल साफ करने से पहले DC आइसोलेटर बंद करें।"),
    ("service", "निरीक्षण 3 मार्च 2027 को होगा।"),
    ("battery", "बैटरी चार्ज नहीं हो रही, लेकिन डिस्चार्ज हो रही है।"),
    ("solar", "एक्सपोर्ट बढ़ा और इंपोर्ट घटा।"),
    ("billing", "आपके इनवॉइस INV-2027-118 की राशि $120.50 है।"),
    ("service", "अर्थिंग की जाँच अभी तक नहीं की गई है।"),
    ("passage", "आज सुबह 10:15 बजे इन्वर्टर ने E-07 अलार्म दिखाया। हमने उसे रीस्टार्ट किया। अब उत्पादन सामान्य है।"),
    ("passage", "नवंबर का बिल ₹1,980 है। 10 दिसंबर से पहले भुगतान करने पर 2% छूट मिलेगी। देर होने पर ₹50 जुर्माना "
                "लगेगा।"),
    ("passage", "बैटरी कल रात 12% तक डिस्चार्ज हो गई। इसे 10% से नीचे न जाने दें। पहले सोलर से चार्ज करें।"),
    ("passage", "सर्विस विज़िट 22/01/2027 को सुबह 9 से 11 बजे तक है। तकनीशियन मीटर M-5521 बदलेगा। लगभग 30 मिनट "
                "बिजली नहीं रहेगी।"),
    ("general", "कल स्कूल की छुट्टी है।"),
    ("general", "यह सब्ज़ी बनाने में 20 मिनट लगते हैं।"),
    ("general", "सुई में धागा डालकर दो बार गाँठ लगाएँ।"),
    ("general", "ट्रेन शाम 6:40 बजे दिल्ली पहुँचेगी।"),
    ("general", "नगर निगम 1 फरवरी से नया बस रूट शुरू करेगा।"),
    ("general", "मेरे घर के पौधों को रोज़ पानी देना पड़ता है।"),
    ("general", "पार्सल 2–3 दिनों में पहुँच जाएगा।"),
    ("general", "चावल को 12 मिनट तक उबालें।"),
    ("service", "Inverter बंद है, please check करें।"),
    ("battery", "Battery SOC 35% है, grid import जारी है।"),
    ("battery", "अगर ग्रिड उपलब्ध नहीं है तो केवल बैटरी से बिजली इस्तेमाल करें।"),
    ("service", "कनेक्शन जाँचने तक सिस्टम चालू न करें।"),
]


def rows() -> list[dict]:
    out = []
    for tgt in ("ml", "hi"):
        p = 0
        for i, (cat, text) in enumerate(EN, 1):
            dom = DOMAIN[cat]
            if cat == "passage":
                dom, p = PASSAGE_DOMAIN[p % 4], p + 1
            out.append({"id": f"en-{tgt}-{i:02d}", "src": "en", "tgt": tgt, "category": cat,
                        "context": {"domain": dom}, "text": text})
    for src, items in (("ml", ML), ("hi", HI)):
        p = 0
        for i, (cat, text) in enumerate(items, 1):
            dom = DOMAIN[cat]
            if cat == "passage":
                dom, p = PASSAGE_DOMAIN[p % 4], p + 1
            out.append({"id": f"{src}-en-{i:02d}", "src": src, "tgt": "en", "category": cat,
                        "context": {"domain": dom}, "text": text})
    return out


if __name__ == "__main__":
    data = rows()
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data), encoding="utf-8")
    print(f"{len(data)} rows -> {OUT}")
