# Demo script (about 5 minutes)

## Before the judges arrive

1. Start the server with `run.bat` and wait for the model to warm up. Open http://localhost:8000/ on the **Translate**
   tab. The header should show the green **● OFFLINE** badge, the model name and "model calls".
2. Make sure the database is demo-ready. Stop the server first, run `.venv\Scripts\python scripts\prepare_demo.py`,
   then start it again. On a database that is already ready, it ends "model calls: 0" and changes nothing, and it
   never overwrites a human edit. By hand, the same is: **App UI strings** "Load sample" + "Translate / sync", and
   **Templates** "Localize into all languages" for each of the three templates.

   Do this **before** opening `/m` on the phone, so the phone saves the translated content.
3. Plug in the S24 and run `adb reverse tcp:8000 tcp:8000` (adb is
   `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`). Then open the phone page **in Chrome**, not Samsung
   Internet (the S24's default browser):
   `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`
4. On the phone, check for the green "Live from laptop · saved …" line and "✓ Ready offline (reload works)". The
   phone footer's build stamp must match the laptop footer's.
5. Run `.venv\Scripts\python scripts\offline_check.py` and check that it ends "16/16 passed - OFFLINE OK". Keep the
   table on screen as a backup slide.
6. Backup: a screen recording of a full successful run on the phone.

## The demo

1. **Prove it's offline (20 s).** Turn laptop Wi-Fi off in front of them. Point at the green OFFLINE badge.
2. **The problem (40 s).** On the Translate tab:
   - In the "Sample sentence" list, pick `Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.`
     and press "Load sample".
   - Tick **"Compare (Raw · Glossary off · LinguaGrid)"** and press "Translate".
   - Point at the **Raw NLLB** column:
     - Hindi turned it into `{{ग्राहक}}`.
     - Swahili left `mteja}}`.
     - Malayalam, Tamil and Arabic dropped `{{customer}}` completely.
     - Arabic calls the inverter محول, a transformer.
   - Point at the **LinguaGrid** column: `{{customer}}`, SolYield and Sungrow are untouched (highlighted as
     protected), and Arabic now says عاكس (inverter).

   Say: "A plain translator would ship this broken string to your app."
3. **App UI strings (60 s).**
   - Open the tab. The field app is already in all six languages, loaded from the database with no model call
     (the header's model calls do not move).
   - In **Phone preview**, switch to العربية (right-to-left), then മലയാളം.
   - Click a Malayalam cell, correct it and press "Save". The bundle updates and the correction is stored as a human
     translation, so it is reused from now on.
   - Under the grid, add a key, e.g. `issues.panel_cleaned` = `Panels cleaned at {{time}}.`, press "Add key", then
     **"Translate / sync"**. Each language reports **1 translated / 19 reused**: only the new key went to the model.
   - Rehearsal tip: "Load sample" + "Translate / sync" afterwards removes the added key again.
4. **Chat (60 s).**
   - Open the Chat tab and press **"Load sample · replay"**. The owner writes Malayalam, Malayalam, Hindi, then
     Swahili. The language of each message is detected by itself.
   - The technician pane reads English, and the technician's replies arrive in the owner's language. The original
     text is shown under every translation.
5. **Templates (60 s).**
   - Open the Templates tab and pick **Maintenance quote**. It was localized once ("Localize into all languages"),
     so switching languages renders instantly with no model call.
   - In Malayalam or Hindi, point at the total **₹1,25,000**, written with Indian lakh grouping.
   - Switch to Arabic: the layout flips right-to-left. Tick **"Arabic-Indic digits (٠-٩)"**.
   - Press "Load sample" for the **Weekly solar health report**. Change a value in the **Fill** form (e.g. the
     energy in kWh): the preview updates as you type.

   Say: "Translate once, send every week."
6. **Glossary (30 s).** Back on the Translate tab:
   - Pick `Your plant yield dropped because of soiling on string 3.`, then press "Load sample", keep Compare on and
     press "Translate".
   - Look at Malayalam, Arabic and Swahili. The **Glossary off** column reads "plant yield" as crops:
     - ml സസ്യങ്ങളുടെ വിളവ് ("the plants' harvest")
     - ar إنتاج النباتات ("plant production")
     - sw "Mazao yako ya mimea" ("your plant crops")
   - The **LinguaGrid** column says "solar site energy output" and "dust on the panels". Hindi and Tamil show a
     "human memory" badge: a native speaker's approved wording.
   - The Glossary off column never reads or writes memory, so it shows the model's own mistake live every time.
   - Optional: show the rule `plant yield → solar site energy output` in **Glossary & Memory**.
7. **Phone, offline (40 s).**
   - On the S24 (Chrome, `/m`), tap العربية and മലയാളം and show the weekly report under **Reports & forms**.
   - Unplug the USB cable and pull down to reload. The page loads from the phone's cache, and the status turns amber:
     "Laptop not reachable · saved copy from …". The field app, the reports and the language switch (including
     Arabic right-to-left) still work.
   - Be honest: "Translation runs on the laptop. The phone keeps working offline with content that was already
     translated, but it can't fill reports with new numbers on its own. Running the model on the phone is the next
     step: the same NLLB model already runs on Android in RTranslator."
   - After re-plugging, run `adb reverse tcp:8000 tcp:8000` again.
8. **Close (20 s).** "Everything runs on this laptop with no paid API. The offline check blocks the internet inside
   the program and passes 16 of 16. The model is swappable, so a commercial-licence model can replace NLLB without
   touching the rest. The NLLB weights we use are non-commercial, and Arabic and Swahili still need a native
   speaker's review."

If a judge asks how it works, use [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) (pitch, the seven steps, FAQ).
