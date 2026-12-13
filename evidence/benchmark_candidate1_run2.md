> **Candidate-1 check run (13 Dec ~12:05), not the reported benchmark.** Machine busy: Windows Defender used ~1 core during the run (5.2 CPU-s in 5 s, sampled right after). Short medians vs this morning's evidence/benchmark.md: en-ml 143.2 vs 137.2 ms, ml-en 85.0 vs 72.3, en-hi 142.8 vs 146.2, hi-en 79.8 vs 77.8. The bare model slowed by the same amount (ml-en baseline 89.2 vs 67.2 ms; model-only 80.2 vs 69.3 ms), while engine overhead (customized minus model-only) stayed 3-5 ms. Re-measured on an idle machine at the final freeze.

# LinguaGrid benchmarks (desktop, measured)

Run 2026-12-13 12:04 by `scripts/benchmark.py`. Raw data: `evidence/benchmark.json`.
Desktop numbers only - they are NOT mobile benchmarks (see docs/MOBILE_INTEGRATION.md).

## Hardware and runtime

- CPU: Intel(R) Core(TM) Ultra 5 125H (18 logical cores), RAM 15.6 GB, Windows 11 (build 10.0.26300)
- Python 3.11.16; ctranslate2 4.9.2, sentencepiece 0.2.3, indic-nlp-library 0.92, pysbd 0.3.4, Babel 2.19.0, fastapi 0.165.1, pywebview 6.2.1
- Model: IndicTrans2 distilled 200M (en-indic + indic-en), CTranslate2 int8 on CPU, beam 2, 6 threads

## Method

- Warm, **uncached** end-to-end latency of `engine/api.translate` (sentence split, context, protection, model, post-fixes, retry ladder, safeguards). No translation memory, no caching of any kind, no delays. Each timed run asserts `cached=false` and `coldStart=false`; one untimed warm-up call per direction loads the model first.
- Short messages: every sentence of the starter kit's T01-T05 **source** files of the source language. Passages: the five T01-T05 source files whole. Context = the sample's suggested context. Baseline = the bare model on the identical inputs (no protection, context or post-fixes; the safeguards only report).
- Parallel target files and expectedChecks are never read.
- Auto-repair (engine/repair.py) runs only for a sentence the safeguards flagged; its time is inside the customized latency. 'auto-repaired (attempts)' counts sentences in the first run.

## Size and memory

| item | size |
|---|---|
| model asset `en-indic` (download, on disk) | 817 MB |
| model asset `indic-en` (download, on disk) | 817 MB |
| language pack `ml` (manifest + dictionaries) | 52 KB |
| language pack `hi` (manifest + dictionaries) | 49 KB |
| language pack `ta` (manifest + dictionaries) | 21 KB |
| inference runtime (ctranslate2 + sentencepiece + indic-nlp + pysbd + babel) | 101 MB |
| whole Python environment (.venv, incl. dev/test tools) | 415 MB |
| web UI build (web/dist) | 2 MB |

- Cold init: en-indic 1.13 s, indic-en 1.11 s; RSS 96 MB -> 619 MB after loading both (+523 MB). This run had the model files in the OS file cache; the first load after a reboot, reading ~1.7 GB from the SSD, measured 4.5-6.4 s for both (evidence/it2_tuning.md).
- Peak process memory during the whole benchmark: 1172 MB (+1076 MB over the process before the model loaded).

## Latency per direction (warm, uncached, end-to-end)

| direction | input | n (runs) | baseline median / P95 ms | customized median / P95 ms | model-only median ms (customized) | safeguard errors baseline -> customized | auto-repaired (attempts) |
|---|---|---|---|---|---|---|---|
| en-ml | short | 16 (48) | 129.1 / 205.1 | 143.2 / 384.1 | 138.2 | 16 -> 0 | 0 (0) |
| en-ml | passage | 5 (15) | 234.4 / 274.6 | 321.9 / 570.1 | 315.3 | 16 -> 0 | 0 (0) |
| ml-en | short | 16 (48) | 106.2 / 173.9 | 85.0 / 140.5 | 80.2 | 5 -> 0 | 0 (0) |
| ml-en | passage | 5 (15) | 196.5 / 220.1 | 203.4 / 237.9 | 196.0 | 5 -> 0 | 0 (0) |
| en-hi | short | 16 (48) | 119.6 / 220.8 | 142.8 / 266.2 | 137.9 | 16 -> 0 | 0 (0) |
| en-hi | passage | 5 (15) | 283.2 / 317.2 | 309.1 / 455.9 | 300.0 | 16 -> 0 | 0 (0) |
| hi-en | short | 16 (48) | 83.8 / 137.9 | 79.8 / 134.0 | 74.3 | 6 -> 0 | 0 (0) |
| hi-en | passage | 5 (15) | 166.8 / 216.1 | 174.0 / 211.8 | 169.6 | 6 -> 0 | 0 (0) |
| en-ta | short | 16 (48) | 142.1 / 239.9 | 144.7 / 355.0 | 140.1 | 16 -> 0 | 0 (0) |
| en-ta | passage | 5 (15) | 308.3 / 357.3 | 328.6 / 534.4 | 323.9 | 16 -> 0 | 0 (0) |
| ta-en | short | 15 (45) | 84.5 / 157.6 | 93.9 / 184.6 | 90.6 | 5 -> 0 | 0 (0) |
| ta-en | passage | 5 (15) | 194.8 / 218.6 | 204.1 / 248.1 | 199.3 | 5 -> 0 | 0 (0) |

## Context contrast: 33/33 checks pass

| sentence | lang | context | output | checks |
|---|---|---|---|---|
| The string is damaged. Inspect it before continuing. | ml | solar | പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | sense ✓ |
| The string is damaged. Inspect it before continuing. | ml | sewing | നൂലിന് കേടുപാടുകൾ സംഭവിച്ചു. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | sense ✓ |
| The string is damaged. Inspect it before continuing. | ml | none | സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക. | ambiguity note ✓ |
| The string is damaged. Inspect it before continuing. | ml | solar vs sewing |  | different ✓ |
| The string is damaged. Inspect it before continuing. | hi | solar | पी. वी. स्ट्रिंग क्षतिग्रस्त हो गई है। आगे बढ़ने से पहले इसका निरीक्षण करें। | sense ✓ |
| The string is damaged. Inspect it before continuing. | hi | sewing | धागा क्षतिग्रस्त हो गया है। आगे बढ़ने से पहले इसका निरीक्षण करें। | sense ✓ |
| The string is damaged. Inspect it before continuing. | hi | none | डोरी क्षतिग्रस्त हो गई है। आगे बढ़ने से पहले इसका निरीक्षण करें। | ambiguity note ✓ |
| The string is damaged. Inspect it before continuing. | hi | solar vs sewing |  | different ✓ |
| The string is damaged. Inspect it before continuing. | ta | solar | பி. வி. ஸ்ட்ரிங் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | sense ✓ |
| The string is damaged. Inspect it before continuing. | ta | sewing | நூல் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | sense ✓ |
| The string is damaged. Inspect it before continuing. | ta | none | சரம் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள். | ambiguity note ✓ |
| The string is damaged. Inspect it before continuing. | ta | solar vs sewing |  | different ✓ |
| The charge is too high. | ml | battery | ബാറ്ററി ചാർജ് ലെവൽ വളരെ ഉയർന്നതാണ്. | sense ✓ |
| The charge is too high. | ml | billing | ഫീസ് വളരെ കൂടുതലാണ്. | sense ✓ |
| The charge is too high. | hi | battery | बैटरी चार्ज का स्तर बहुत अधिक है। | sense ✓ |
| The charge is too high. | hi | billing | शुल्क बहुत अधिक है। | sense ✓ |
| The charge is too high. | ta | battery | இதன் பேட்டரி சார்ஜ் அளவு மிக அதிகமாக உள்ளது. | sense ✓ |
| The charge is too high. | ta | billing | கட்டணம் மிக அதிகமாக உள்ளது. | sense ✓ |
| The plant stopped operating. | ml | solar | സോളാർ പവർ പ്ലാന്റ് പ്രവർത്തനം നിർത്തി. | sense ✓ |
| The plant stopped operating. | ml | none | പ്ലാന്റ് പ്രവർത്തനം നിർത്തി. | ambiguity note ✓ |
| The plant stopped operating. | hi | solar | सौर ऊर्जा संयंत्र ने काम करना बंद कर दिया। | sense ✓ |
| The plant stopped operating. | hi | none | संयंत्र ने काम करना बंद कर दिया। | ambiguity note ✓ |
| The plant stopped operating. | ta | solar | சூரிய மின்சக்தி நிலையம் செயல்படுவதை நிறுத்தியது. | sense ✓ |
| The plant stopped operating. | ta | none | ஆலை செயல்படுவதை நிறுத்தியது. | ambiguity note ✓ |
| Grid export was 125.4 kWh. | ml | solar | ഗ്രിഡിലേക്കുള്ള വൈദ്യുതി കയറ്റുമതി 125.4 kWh ആയിരുന്നു. | value kept ✓ |
| Grid export was 125.4 kWh. | ml | none | ഗ്രിഡ് കയറ്റുമതി 125.4 kWh ആയിരുന്നു. | value kept ✓ |
| Grid export was 125.4 kWh. | hi | solar | ग्रिड में बिजली का निर्यात 125.4 kWh था। | value kept ✓ |
| Grid export was 125.4 kWh. | hi | none | ग्रिड निर्यात 125.4 kWh था। | value kept ✓ |
| Grid export was 125.4 kWh. | ta | solar | மின் தொகுப்புக்கு மின்சார ஏற்றுமதி 125.4 kWh ஆக இருந்தது. | value kept ✓ |
| Grid export was 125.4 kWh. | ta | none | கிரிட் ஏற்றுமதி 125.4 kWh ஆக இருந்தது. | value kept ✓ |
| Do not restart until the fault is resolved. | ml | solar | വൈദ്യുത തകരാർ പരിഹരിക്കപ്പെടുന്നതുവരെ പുനരാരംഭിക്കരുത്. | no safeguard error ✓ |
| Do not restart until the fault is resolved. | hi | solar | जब तक बिजली की खराबी का समाधान नहीं हो जाता तब तक फिर से शुरू न करें। | no safeguard error ✓ |
| Do not restart until the fault is resolved. | ta | solar | பிழை தீர்க்கப்படும் வரை மீண்டும் தொடங்க வேண்டாம். | no safeguard error ✓ |

## Auto-repair path (sentences the safeguards flag on the first translation)

Runs n-best at beam 4 (then rewrites, then a clause split) only for flagged sentences; the peak memory above includes these runs.

| direction | input | repaired / runs | method | median ms (whole call) | median ms in repair | warnings left | output |
|---|---|---|---|---|---|---|---|
| en-ml | Do not export power to the grid unless the battery is above 20%. | 3 / 3 | n-best | 493.5 | 280.1 | none | ബാറ്ററി 20%-ന് മുകളിലല്ലാതെ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്. |
| ml-en | ബ്രേക്കർ ട്രിപ്പ് ആയാൽ ഉടൻ ഞങ്ങളെ വിളിക്കുക. | 3 / 3 | n-best | 203.3 | 107.0 | none | Give us a call soon if you have a circuit breaker trip. |

## Safeguard findings (first run, baseline vs customized)

- en-ml T01 baseline: id_altered, protected_missing, protected_missing, unit_missing, protected_missing
- en-ml T02 baseline: protected_missing, protected_missing, sign_changed, unit_missing, protected_missing
- en-ml T03 baseline: unit_missing, protected_missing, protected_missing, negation_lost, protected_missing
- en-ml T05 baseline: protected_missing
- ml-en T01 baseline: protected_missing
- ml-en T02 baseline: protected_missing, protected_missing
- ml-en T03 baseline: protected_missing
- ml-en T05 baseline: protected_missing
- en-hi T01 baseline: id_altered, protected_missing, protected_missing, unit_missing, protected_missing
- en-hi T02 baseline: protected_missing, protected_missing, protected_missing, sign_changed, unit_missing, protected_missing
- en-hi T03 baseline: unit_missing, protected_missing, protected_missing, protected_missing
- en-hi T05 baseline: protected_missing
- hi-en T01 baseline: protected_missing
- hi-en T02 baseline: protected_missing, protected_missing
- hi-en T03 baseline: protected_missing
- hi-en T05 baseline: protected_missing, negation_lost
- en-ta T01 baseline: id_altered, protected_missing, protected_missing, unit_missing, protected_missing
- en-ta T02 baseline: protected_missing, protected_missing, sign_changed, unit_missing, protected_missing
- en-ta T03 baseline: unit_missing, protected_missing, number_missing, number_added, number_added, protected_missing, protected_missing
- en-ta T05 baseline: protected_missing
- ta-en T01 baseline: protected_missing
- ta-en T02 baseline: protected_missing, protected_missing
- ta-en T03 baseline: protected_missing
- ta-en T05 baseline: protected_missing

## Outputs (customized, passages)

- **en-ml T01**: എന്തുകൊണ്ട് ഇൻവെർട്ടർ INV-03 ൽ നിന്നുള്ള വൈദ്യുതി ഉൽപ്പാദനം ഇന്ന് 20% ആയി കുറഞ്ഞു? സോളാർ പവർ പ്ലാന്റ് പ്രതീക്ഷിച്ചതിലും കുറവ് 125.4 kWh ഉത്പാദിപ്പിച്ചു. സോളാർ സ്ട്രിംഗ് തകരാറിലാണോ അതോ ഇൻവെർട്ടർ ഓഫ്‌ലൈനാണോ എന്ന് പരിശോധിക്കുക.
- **en-ml T02**: ബാറ്ററി SOC 85% ൽ നിന്ന് 20% ലേക്ക് വീണു. ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യുമ്പോൾ മീറ്റർ -2.5 kW കാണിച്ചു. അലാറം 039 ഇപ്പോഴും സജീവമാണ്. ഇൻസുലേഷൻ തകരാർ പരിഹരിക്കുന്നതുവരെ ഉപകരണങ്ങൾ പുനരാരംഭിക്കരുത്.
- **en-ml T03**: സേവന ചാർജ് INR 12500 ആണ്. 7.5% ഡിസ്കൌണ്ട് സേവന സബ് ടോട്ടലിലേക്ക് പ്രയോഗിക്കുക, നികുതി തുകയിലേക്ക് അല്ല. ഈ ഉദ്ധരണി 31 January 2027 വരെ സാധുതയുള്ളതാണ്. അംഗീകരിച്ച സേവന ആവൃത്തി മാറ്റരുത്.
- **en-ml T04**: പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. തുടരുന്നതിന് മുമ്പ് അത് പരിശോധിക്കുക.
- **en-ml T05**: 4:30 PM-ന് ശേഷം ഡെലിവറി എത്തുകയാണെങ്കിൽ, സീൽ ചെയ്ത പാക്കേജ് റിസപ്ഷനോടൊപ്പം വയ്ക്കുക. സ്വീകർത്താവ് സ്ഥിരീകരിക്കുന്നതിന് മുമ്പ് അത് തുറക്കരുത്. സ്വീകർത്താവ് പിറ്റേന്ന് രാവിലെ അത് ശേഖരിക്കും.
- **ml-en T01**: Why the power output of the INV-03 inverter is down by 20% today? The plant produced 125.4 kWh less than expected. Check if the solar PV string is faulty or if the inverter was offline.
- **ml-en T02**: The SOC of the battery has been reduced from 85% to 20%. When electricity was exported to the grid -2.5 kW was recorded in meters. Alarm 039 is still active. at the moment. Do not restart the device until the insulation has fixed the fault.
- **ml-en T03**: The service rate is INR 12500. The 7.5% deduction will be applied to the sub-total amount of services and not the tax amount. The quotation is valid until 31 January 2027. Do not change the agreed service interval.
- **ml-en T04**: There is damage to the solar PV string. Check it out before you continue.
- **ml-en T05**: If delivery arrives after 4:30 PM, hand over the sealed packet at reception. Do not open it before it is confirmed by the recipient. The recipient will purchase it the next morning.
- **en-hi T01**: इन्वर्टर INV-03 से बिजली उत्पादन में आज 20% की कमी क्यों हुई? सौर ऊर्जा संयंत्र ने उम्मीद से 125.4 kWh कम उत्पादन किया। जाँच करें कि क्या सौर तार दोषपूर्ण है या इन्वर्टर ऑफ़लाइन था।
- **en-hi T02**: बैटरी SOC, 85% से गिरकर 20% हो गई। मीटर ने ग्रिड में बिजली के निर्यात के दौरान -2.5 kW दिखाया। अलार्म 039 अभी भी सक्रिय है। जब तक इन्सुलेशन फॉल्ट का समाधान नहीं हो जाता, तब तक उपकरण को फिर से शुरू न करें।
- **en-hi T03**: सेवा शुल्क INR 12500 है। 7.5% छूट सेवा उप-कुल पर लागू करें, कर राशि पर नहीं। उद्धरण 31 January 2027 तक मान्य है। सहमत सेवा आवृत्ति को न बदलें।
- **en-hi T04**: पी. वी. स्ट्रिंग क्षतिग्रस्त हो गई है। आगे बढ़ने से पहले इसका निरीक्षण करें।
- **en-hi T05**: यदि डिलीवरी 4:30 PM के बाद आती है, तो मुहरबंद पैकेज को स्वागत के साथ छोड़ दें। प्राप्तकर्ता द्वारा पुष्टि करने से पहले इसे न खोलें। प्राप्तकर्ता इसे अगली सुबह एकत्र करेगा।
- **hi-en T01**: Why electricity generation from inverter INV-03 decreased by 20% today? The plant generated 125.4 kWh less energy than expected. Check if the solar PV string is faulty or the inverter is offline.
- **hi-en T02**: The battery's SOC dropped from 85% to 20%. The meter showed -2.5 kW when exporting power to the grid. The alarm 039 is still active. Do not restart the device until the insulation fault is gone.
- **hi-en T03**: The service charge is INR 12500. Apply the 7.5% rebate to the sub-use of the service, not the amount of the tax. The quotation is valid until 31 January 2027. Do not change the service frequency that is set.
- **hi-en T04**: The solar PV string has been damaged. Check it out before you go any further.
- **hi-en T05**: If delivery arrives after 4:30 PM, leave the sealed packet at reception. Don't open the recipient before they are confirmed. The recipient will pick it up the next morning.
- **en-ta T01**: இன்வெர்ட்டர் INV-03 இலிருந்து மின்சாரம் உற்பத்தி ஏன் இன்று 20% ஆக குறைந்தது? இந்த சூரிய மின்சக்தி நிலையம் எதிர்பார்த்ததை விட 125.4 kWh குறைவாகவே உற்பத்தி செய்தது. சோலார் ஸ்ட்ரிங் தவறாக உள்ளதா அல்லது இன்வெர்ட்டர் ஆஃப்லைனில் உள்ளதா என்பதைச் சரிபார்க்கவும்.
- **en-ta T02**: பேட்டரி SOC 85% இலிருந்து 20% க்கு சரிந்தது. மின் தொகுப்புக்கு மின்சாரத்தை ஏற்றுமதி செய்யும் போது மீட்டர் -2.5 kW ஐக் காட்டியது. அலாரம் 039 இன்னும் செயலில் உள்ளது. காப்பு கோளாறு தீர்க்கப்படும் வரை உபகரணங்களை மீண்டும் இயக்க வேண்டாம்.
- **en-ta T03**: சேவைக் கட்டணம் INR 12500 ஆகும். 7.5% தள்ளுபடியை சேவை துணை தொகைக்கு பொருத்துங்கள், வரி தொகைக்கு அல்ல. மேற்கோள் 31 January 2027 வரை செல்லுபடியாகும். ஒப்புக்கொள்ளப்பட்ட சேவை அதிர்வெண்ணை மாற்ற வேண்டாம்.
- **en-ta T04**: பி. வி. ஸ்ட்ரிங் சேதமடைந்தது. தொடர்வதற்கு முன் அதை ஆய்வு செய்யுங்கள்.
- **en-ta T05**: 4:30 PM-க்குப் பிறகு டெலிவரி வந்தால், சீல் செய்யப்பட்ட பேக்கேஜை வரவேற்புடன் விட்டுச் செல்லுங்கள். பெறுநர் உறுதி செய்வதற்கு முன்பு அதைத் திறக்க வேண்டாம். அதைப் பெறுபவர் மறுநாள் காலை அதை சேகரிப்பார்.
- **ta-en T01**: Why the power output of the INV-03 inverter decreased by 20% today? The power plant produced 125.4 kWh less than expected. Check if the solar string is faulty or the inverter was offline.
- **ta-en T02**: The battery's SOC went down from 85% to 20%. -2.5 kW was shown on the meter when power was exported to the grid. Alarm 039 is still active. Do not restart the device until the insulation defect is corrected.
- **ta-en T03**: Service fee INR 12500. offer 7.5% discount only for the sub-total of services and not for the tax amount. The bid is valid until 31 January 2027. Do not change the agreed service interval.
- **ta-en T04**: The solar string has been damaged. Be sure to check it out before continuing.
- **ta-en T05**: If the delivery comes after 4:30 PM: Leave the sealed package at the reception centre. Do not open it before the recipient confirms. The next morning the recipient will receive it.
