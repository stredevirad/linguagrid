"""Writes eval/hidden_like_2.jsonl: unseen-text round 2 (13 Dec 2026), 30 inputs per direction, a different style
from round 1 (eval/hidden_like.jsonl, clean sentences): SMS without punctuation, ALL CAPS, typos, bullet and
numbered lists, one long paragraph per direction, URLs / e-mails / +91 phone numbers, "20 %" with a space, emojis,
Malayalam with English words in Latin script, Hindi with Urdu-origin words, Devanagari digits.

Written by hand for this project; nothing from the starter kit. Run by scripts/hidden_like.py --set hidden_like_2.
"""
import json
from pathlib import Path

S, B, V, L, G = "solar", "battery_management", "service", "billing", "general"
CAT = {S: "solar", B: "battery", V: "service", L: "billing", G: "general"}

EN_PARAGRAPH = (
    "Dear customer, thank you for choosing SolYield for the maintenance of your rooftop plant. During the visit on "
    "12 January 2027 our technician cleaned all 128 panels, checked the DC isolators and tightened the loose "
    "connectors on string 3. The insulation resistance was 2.4 MΩ, which is within the safe range. Inverter INV-02 "
    "showed alarm E-21 twice last week; the firmware was updated to version 3.1.4 and the alarm has not appeared "
    "since. Your generation in December was 1,240 kWh, which is 8% lower than in November because of the shorter "
    "days and two cloudy weeks. The battery is healthy: its capacity is 94% of the rated 10 kWh and the SOC never "
    "fell below 20%. Please do not switch off the AC breaker unless our support team asks you to, and do not wash "
    "the panels with hard water, because it leaves white marks that reduce the output. If you see a red light on "
    "the inverter, call our helpline on +91 98470 12345 or write to support@solyield.in with your site ID "
    "DEMO-PV-1006. Your next preventive maintenance visit is due on 15 April 2027. The invoice of ₹4,720.00, "
    "including 18% GST, can be paid until 31 January 2027 at https://portal.solyield.in. Our records also show "
    "that the export limit is set to 5 kW, as agreed with the electricity board, and the net meter was read on 2 "
    "January. If you plan to add more panels, please tell us first so that we can check the inverter capacity and "
    "the cable sizes. We look forward to "
    "serving you again.")
ML_PARAGRAPH = (
    "പ്രിയ ഉപഭോക്താവേ, നിങ്ങളുടെ മേൽക്കൂര സോളാർ പ്ലാന്റിന്റെ പരിപാലനത്തിനായി SolYield തിരഞ്ഞെടുത്തതിന് നന്ദി. "
    "2027 ജനുവരി 12-ന് നടന്ന സന്ദർശനത്തിൽ ഞങ്ങളുടെ ടെക്നീഷ്യൻ 128 പാനലുകളും വൃത്തിയാക്കി, ഡിസി ഐസൊലേറ്ററുകൾ "
    "പരിശോധിച്ചു. ഇൻവെർട്ടർ INV-02 കഴിഞ്ഞ ആഴ്ച രണ്ടുതവണ E-21 അലാറം കാണിച്ചു; ഫേംവെയർ പുതുക്കിയ ശേഷം അലാറം "
    "വന്നിട്ടില്ല. ഡിസംബറിലെ ഉൽപ്പാദനം 1,240 kWh ആയിരുന്നു, ഇത് നവംബറിനേക്കാൾ 8% കുറവാണ്. ബാറ്ററിയുടെ ശേഷി "
    "94% ആണ്, SOC ഒരിക്കലും 20%-ൽ താഴെ പോയിട്ടില്ല. ഞങ്ങളുടെ സപ്പോർട്ട് ടീം ആവശ്യപ്പെടാതെ എസി ബ്രേക്കർ ഓഫ് "
    "ചെയ്യരുത്. ഇൻവെർട്ടറിൽ ചുവന്ന ലൈറ്റ് കണ്ടാൽ +91 98470 12345 എന്ന നമ്പറിൽ വിളിക്കുക. അടുത്ത സർവീസ് 2027 "
    "ഏപ്രിൽ 15-ന് ആണ്. 18% ജിഎസ്ടി ഉൾപ്പെടെ ₹4,720.00 ബിൽ 2027 ജനുവരി 31-നകം അടയ്ക്കുക.")
HI_PARAGRAPH = (
    "प्रिय ग्राहक, अपने छत वाले सोलर प्लांट के रखरखाव के लिए SolYield को चुनने के लिए धन्यवाद। 12 जनवरी 2027 को "
    "हमारे तकनीशियन ने सभी 128 पैनल साफ़ किए और डीसी आइसोलेटर की जांच की। इन्सुलेशन प्रतिरोध 2.4 MΩ था, जो "
    "सुरक्षित सीमा में है। इन्वर्टर INV-02 ने पिछले हफ़्ते दो बार E-21 अलार्म दिखाया; फ़र्मवेयर अपडेट करने के बाद "
    "अलार्म दोबारा नहीं आया। दिसंबर में उत्पादन 1,240 kWh रहा, जो नवंबर से 8% कम है, क्योंकि दिन छोटे थे और दो "
    "हफ़्ते बादल रहे। बैटरी ठीक है: उसकी क्षमता 94% है और SOC कभी 20% से नीचे नहीं गया। हमारी सपोर्ट टीम के कहे "
    "बिना एसी ब्रेकर बंद न करें, और पैनलों को खारे पानी से न धोएं। अगर इन्वर्टर पर लाल बत्ती दिखे, तो +91 98470 "
    "12345 पर कॉल करें या अपनी साइट ID DEMO-PV-1006 के साथ support@solyield.in पर लिखें। आपकी अगली सर्विस 15 "
    "अप्रैल 2027 को है। 18% जीएसटी सहित ₹4,720.00 का बिल 31 जनवरी 2027 तक जमा करें।")

EN = [
    (V, "inverter not working since morning pls send someone asap"),
    (B, "battery showing 15 percent only what to do"),
    (L, "bill amt 2450 paid yesterday still showing due"),
    (V, "panel cleaning done today next visit on 20th"),
    (S, "DO NOT TOUCH THE INVERTER WHILE IT IS RUNNING."),
    (B, "URGENT: BATTERY TEMPERATURE ABOVE 55°C, SHUT DOWN THE SYSTEM NOW."),
    (L, "PAYMENT RECEIVED. THANK YOU FOR CHOOSING SOLYIELD."),
    (S, "The invertor is showing an eror code E-21, plese check."),
    (V, "Your instalation is complted and the sistem is working fine."),
    (B, "Do not disconect the battery untill the technician arives."),
    (V, "- Check the DC isolator\n- Clean the panels\n- Record the meter reading"),
    (B, "• Battery SOC: 64%\n• Grid export: 3.2 kWh\n• Alarms: none"),
    (S, "1. Switch off the AC breaker.\n2. Wait 5 minutes.\n3. Open the inverter cover."),
    (L, "Download your invoice from https://portal.solyield.in/invoices/INV-2027-0042 before 31 March."),
    (V, "For warranty claims, write to support@solyield.in with your site ID DEMO-PV-1006."),
    (S, "Call our helpline +91 98470 12345 if the inverter shows a red light."),
    (G, "Missed call? Ring back on +91-80-4567-8900 between 9 AM and 6 PM."),
    (S, "Generation dropped by 20 % after the monsoon."),
    (L, "A discount of 10 % applies if you pay before 5 January."),
    (S, "Your system generated 18.6 kWh today ☀️👍"),
    (B, "⚠️ Battery low: 12% remaining. Please reduce the load 🔋"),
    (G, "Thanks for the quick fix 🙏 everything works now"),
    (G, "Happy Onam to you and your family!"),
    (G, "The meeting has been moved to Friday at 3 PM."),
    (G, "CALL ME BACK ASAP"),
    (V, "Next service: 05-02-2027, 10:30 hrs."),
    (S, "dont restart the inverter till i come"),
    (B, "If the SOC falls below 20 %, the inverter will stop exporting."),
    (S, "Site DEMO-PV-1010: 51.2 kWp, 2 inverters, 128 panels, tilt 12°."),
    (V, EN_PARAGRAPH),
]
ML = [
    (V, "ഇൻവെർട്ടർ രാവിലെ മുതൽ ഓഫ് ആണ് ഒന്ന് വന്ന് നോക്കാമോ"),
    (B, "ബാറ്ററി 15 ശതമാനം മാത്രം കാണിക്കുന്നു എന്ത് ചെയ്യണം"),
    (L, "ബിൽ 2450 രൂപ ഇന്നലെ അടച്ചു ഇപ്പോഴും ബാക്കി കാണിക്കുന്നു"),
    (V, "ഇന്ന് panel cleaning കഴിഞ്ഞു, next visit 20-ന് ആണ്."),
    (S, "Inverter-ൽ error code E-21 കാണിക്കുന്നു, please check ചെയ്യുക."),
    (B, "Battery SOC 64% ആണ്, grid export 3.2 kWh."),
    (L, "എന്റെ meter reading ശരിയല്ല, bill വളരെ കൂടുതലാണ്."),
    (S, "ഇൻവെർടർ ശരിയായി പ്രവർത്തികുന്നില്ല."),
    (V, "- ഡിസി ഐസൊലേറ്റർ പരിശോധിക്കുക\n- പാനലുകൾ വൃത്തിയാക്കുക\n- മീറ്റർ റീഡിംഗ് രേഖപ്പെടുത്തുക"),
    (L, "https://portal.solyield.in എന്ന സൈറ്റിൽ നിന്ന് നിങ്ങളുടെ ഇൻവോയ്സ് ഡൗൺലോഡ് ചെയ്യുക."),
    (V, "വാറന്റി ക്ലെയിമിന് support@solyield.in എന്ന വിലാസത്തിൽ എഴുതുക."),
    (S, "ഇൻവെർട്ടറിൽ ചുവന്ന ലൈറ്റ് കണ്ടാൽ +91 98470 12345 എന്ന നമ്പറിൽ വിളിക്കുക."),
    (S, "മൺസൂണിന് ശേഷം ഉൽപ്പാദനം 20 % കുറഞ്ഞു."),
    (S, "ഇന്ന് 18.6 kWh ഉൽപ്പാദിപ്പിച്ചു ☀️👍"),
    (B, "⚠️ ബാറ്ററി കുറവാണ്: 12% മാത്രം ബാക്കി 🔋"),
    (G, "പെട്ടെന്ന് ശരിയാക്കിയതിന് നന്ദി 🙏"),
    (G, "നിങ്ങൾക്കും കുടുംബത്തിനും ഓണാശംസകൾ!"),
    (G, "മീറ്റിംഗ് വെള്ളിയാഴ്ച വൈകുന്നേരം 3 മണിക്ക് മാറ്റി."),
    (S, "ഞാൻ വരുന്നതുവരെ ഇൻവെർട്ടർ റീസ്റ്റാർട്ട് ചെയ്യരുത്."),
    (B, "SOC 20%-ൽ താഴെ പോയാൽ ഇൻവെർട്ടർ എക്സ്പോർട്ട് നിർത്തും."),
    (S, "സൈറ്റ് DEMO-PV-1010: 51.2 kWp, 2 ഇൻവെർട്ടറുകൾ, 128 പാനലുകൾ."),
    (V, "അടുത്ത സർവീസ് 05-02-2027 രാവിലെ 10:30-ന്."),
    (L, "നിങ്ങളുടെ ബിൽ ₹3,250.50 ആണ്, ജനുവരി 15-നകം അടയ്ക്കുക."),
    (B, "ബാറ്ററി താപനില 55°C കടന്നു, ഉടൻ സിസ്റ്റം ഓഫ് ചെയ്യുക."),
    (S, "1. എസി ബ്രേക്കർ ഓഫ് ചെയ്യുക.\n2. 5 മിനിറ്റ് കാത്തിരിക്കുക.\n3. ഇൻവെർട്ടർ കവർ തുറക്കുക."),
    (V, "Technician നാളെ 11 മണിക്ക് വരും, gate open ആക്കി വെക്കണം."),
    (L, "പൈസ അടച്ചു receipt അയക്കാമോ"),
    (S, "ഗ്രിഡിൽ നിന്നുള്ള ഇറക്കുമതി 8% കുറഞ്ഞു, കയറ്റുമതി 12% കൂടി."),
    (G, "നാളെ കട അവധി ആണ്"),
    (V, ML_PARAGRAPH),
]
HI = [
    (V, "इन्वर्टर सुबह से बंद है कोई भेज दो जल्दी"),
    (B, "बैटरी सिर्फ 15 प्रतिशत दिखा रही है क्या करूं"),
    (V, "आपकी दरख़्वास्त मंज़ूर हो गई है, तकनीशियन कल आएगा।"),
    (L, "बिल की रक़म ₹2,450 है, मेहरबानी करके वक़्त पर अदा करें।"),
    (S, "इन्वर्टर में ख़राबी की वजह से बिजली की पैदावार कम हुई।"),
    (G, "हमें अफ़सोस है कि आपको तकलीफ़ हुई।"),
    (B, "बैटरी का SOC ६४% है और ग्रिड निर्यात ३.२ kWh है।"),
    (V, "अगली सर्विस ०५-०२-२०२७ को सुबह १०:३० बजे होगी।"),
    (L, "आपका बिल ₹३,२५०.५० है।"),
    (S, "हेल्पलाइन +९१ ९८४७० १२३४५ पर कॉल करें।"),
    (L, "अपना चालान https://portal.solyield.in/invoices से डाउनलोड करें।"),
    (V, "वारंटी के लिए support@solyield.in पर लिखें।"),
    (S, "इन्वर्टर में लाल बत्ती दिखे तो +91 98470 12345 पर कॉल करें।"),
    (S, "मानसून के बाद उत्पादन 20 % घट गया।"),
    (S, "आज 18.6 kWh बिजली बनी ☀️👍"),
    (B, "⚠️ बैटरी कम है: सिर्फ 12% बची है 🔋"),
    (G, "आपको और आपके परिवार को दिवाली की शुभकामनाएं!"),
    (G, "मीटिंग शुक्रवार दोपहर 3 बजे कर दी गई है।"),
    (S, "मेरे आने तक इन्वर्टर रीस्टार्ट मत करना।"),
    (B, "अगर SOC 20% से नीचे जाए तो इन्वर्टर निर्यात बंद कर देगा।"),
    (V, "Panel cleaning आज हो गई, next visit 20 तारीख को है।"),
    (S, "इनवर्टर ठीक से काम नहीं कर रहा हे।"),
    (V, "- डीसी आइसोलेटर जांचें\n- पैनल साफ़ करें\n- मीटर रीडिंग लिखें"),
    (S, "1. एसी ब्रेकर बंद करें।\n2. 5 मिनट रुकें।\n3. इन्वर्टर का कवर खोलें।"),
    (L, "पैसे भेज दिए रसीद भेजो"),
    (S, "साइट DEMO-PV-1010: 51.2 kWp, 2 इन्वर्टर, 128 पैनल।"),
    (S, "ग्रिड से आयात 8% घटा और निर्यात 12% बढ़ा।"),
    (V, "बग़ैर इजाज़त के मीटर को हाथ न लगाएं।"),
    (G, "OTP किसी के साथ शेयर न करें।"),
    (V, HI_PARAGRAPH),
]

TA = [  # Tamil (optional language): 15 sources in the same styles, ta -> en
    (V, "இன்வெர்ட்டர் காலையிலிருந்து வேலை செய்யவில்லை யாரையாவது அனுப்புங்கள்"),
    (B, "பேட்டரி 15 சதவீதம் மட்டுமே காட்டுகிறது என்ன செய்வது"),
    (V, "இன்று panel cleaning முடிந்தது, next visit 20 ஆம் தேதி."),
    (V, "வாரண்டி கோரிக்கைக்கு support@solyield.in என்ற முகவரிக்கு எழுதுங்கள்."),
    (S, "இன்வெர்ட்டரில் சிவப்பு விளக்கு தெரிந்தால் +91 98470 12345 என்ற எண்ணை அழைக்கவும்."),
    (S, "மழைக்காலத்திற்குப் பிறகு உற்பத்தி 20 % குறைந்தது."),
    (S, "இன்று 18.6 kWh உற்பத்தி ☀️👍"),
    (S, "நான் வரும் வரை இன்வெர்ட்டரை மீண்டும் தொடங்க வேண்டாம்."),
    (B, "SOC 20% க்கு கீழே போனால் இன்வெர்ட்டர் ஏற்றுமதியை நிறுத்தும்."),
    (S, "தளம் DEMO-PV-1010: 51.2 kWp, 2 இன்வெர்ட்டர்கள், 128 பேனல்கள்."),
    (L, "உங்கள் பில் ₹3,250.50, ஜனவரி 15க்குள் செலுத்தவும்."),
    (S, "1. AC பிரேக்கரை அணைக்கவும்.\n2. 5 நிமிடம் காத்திருக்கவும்.\n3. இன்வெர்ட்டர் மூடியைத் திறக்கவும்."),
    (B, "பேட்டரி வெப்பநிலை 55°C ஐ தாண்டியது, உடனே அமைப்பை அணைக்கவும்."),
    (G, "உங்களுக்கும் உங்கள் குடும்பத்துக்கும் பொங்கல் வாழ்த்துக்கள்!"),
    (S, "கிரிட்டிலிருந்து இறக்குமதி 8% குறைந்தது, ஏற்றுமதி 12% அதிகரித்தது."),
]

rows = []
# Tamil is the optional third language: the same 30 English inputs, en -> ta only (no Tamil sources written)
for src, tgt, items in (("en", "ml", EN), ("en", "hi", EN), ("ml", "en", ML), ("hi", "en", HI), ("en", "ta", EN),
                        ("ta", "en", TA)):
    assert len(items) == (15 if src == "ta" else 30), (src, tgt, len(items))
    for i, (dom, text) in enumerate(items, 1):
        rows.append({"id": f"r2-{src}-{tgt}-{i:02d}", "src": src, "tgt": tgt, "category": CAT[dom],
                     "context": {"domain": dom}, "text": text})
out = Path(__file__).with_name("hidden_like_2.jsonl")
out.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
print(len(rows), "rows ->", out, "| en paragraph words:", len(EN_PARAGRAPH.split()),
      "ml:", len(ML_PARAGRAPH.split()), "hi:", len(HI_PARAGRAPH.split()))
