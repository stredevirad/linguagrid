# Demo script (about 5 minutes)

## Before the judges arrive (10 min)

1. Make sure the demo data is ready: `.venv\Scripts\python scripts\prepare_demo.py` (ends "model calls: 0" when
   everything is already translated; it never overwrites a human edit).
2. Start the app: **`LinguaGrid.bat`**. Wait ~10 s for "model ready"; the window opens on the **Translate** tab. The
   header shows the green **● OFFLINE** badge and "MADLAD-400 3B MT · int8 · CTranslate2 (CPU)".
3. Phone pack: **App UI strings** tab → **Phone preview** card → **Export phone pack** ("Phone pack ready: 6
   bundles, 3 templates"). Then start **`PhoneServer.bat`** (static files only, port 8000).
4. Plug in the S24: `adb reverse tcp:8000 tcp:8000` (adb is `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`),
   then open the page **in Chrome** (not Samsung Internet):
   `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`
   Check the green "Live from laptop · saved …" line and "✓ Ready offline (reload works)".
5. Run `.venv\Scripts\python scripts\verify_offline.py` once; keep the table ("OFFLINE OK - no inference server")
   open as a backup slide. Open `evidence/eval_report.md` in another window (the numbers slide).
6. Speed note: MADLAD needs ~3 s for one new sentence and ~1.2 s per sentence in a batch. In the demo, translate into
   **2-3 languages** at a time, not all five, unless the sentence is in memory.

## The demo

1. **Prove it's offline (20 s).** Turn laptop Wi-Fi off in front of them. Point at the green OFFLINE badge. Say:
   "No server runs the model either: this window calls the engine directly, in the same process."
2. **The problem (50 s).** Translate tab:
   - In "Sample sentence", pick `Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.` → **Load
     sample**. Targets: हिन्दी, മലയാളം, العربية. Tick **Compare (Raw · Glossary off · LinguaGrid)** → **Translate**.
   - **Raw model** column: `{{customer}}` became `{{ग्राहक}}`, `{{കസ്റ്റമര്‍}}`, `{{عميل}}`; SolYield became
     सोलइल्ड / സോള്‍യീല്‍ഡ്; Arabic calls the inverter محول (a transformer).
   - **LinguaGrid** column: `{{customer}}`, SolYield and Sungrow untouched (highlighted as protected); Arabic says
     عاكس (inverter); Hindi/Malayalam show the "human memory" badge (native-reviewed wording).
   - Say: "A plain translator would ship this broken string into your app."
3. **Glossary (40 s).** Pick `Your plant yield dropped because of soiling on string 3.` → **Load sample**, targets
   தமிழ், العربية, Kiswahili, Compare on → **Translate**.
   - **Glossary off**: Tamil says மலம் ("faeces") for soiling; Arabic غلة نباتك ("your plant's crop"); Swahili
     "mazao" (crops) and "kamba" (rope) for string.
   - **LinguaGrid**: தூசி / الغبار / vumbi ("dust on the panels"), "solar site energy output", and `string 3` kept.
   - Optional: show the rule `plant yield → solar site energy output` in **Glossary & Memory**.
4. **App UI strings (60 s).**
   - The field app is in all six languages, loaded from the database (header "model calls" does not move).
   - **Phone preview**: switch to العربية (right-to-left), then മലയാളം.
   - Click a Malayalam cell, correct it, **Save**: stored as a human translation, reused from now on.
   - Under the grid add `issues.panel_cleaned` = `Panels cleaned at {{time}}.` → **Add key** → **Translate / sync**:
     each language reports **1 translated / 19 reused** (only the new key went to the model; ~15 s).
5. **Chat (40 s).** Chat tab → **Load sample · replay**. The owner writes Malayalam, Malayalam, Hindi, Swahili;
   each language is detected by itself (script, then word lists - no language-ID model). Replies arrive in the
   owner's language; the original is under every message.
6. **Templates (50 s).** Templates tab → **Maintenance quote**: switching languages renders instantly, no model
   call. Malayalam/Hindi total **₹1,25,000** (lakh grouping). Arabic flips right-to-left; tick **Arabic-Indic digits
   (٠-٩)**. **Weekly solar health report**: change a value in **Fill**, the preview updates as you type. "Translate
   once, send every week."
7. **Numbers (30 s).** Show the headline table of `evidence/eval_report.md` (raw vs LinguaGrid with memory
   disabled): tokens kept, brands kept, wrong-sense words.
8. **Phone, offline (40 s).** On the S24 (Chrome, `/m`) tap العربية and മലയാളം, open the weekly report under
   **Reports & forms**. Unplug the USB cable and pull to reload: the page loads from the phone's cache, status turns
   amber ("Laptop not reachable · saved copy from …"), language switching (incl. Arabic RTL) still works.
   Be honest: "The phone shows content translated on the laptop; the laptop only served static files to it."
9. **Close (20 s).** "Open Apache-2.0 model, every dependency licence-checked, no inference server, verified
   offline, and measured: the pipeline - not the model - is what makes it safe for SolYield's app."

After re-plugging the phone, run `adb reverse tcp:8000 tcp:8000` again. Q&A: [docs/QA_PREP.md](docs/QA_PREP.md).
