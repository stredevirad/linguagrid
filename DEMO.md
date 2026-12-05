# Demo script (about 5 minutes) — P8 updates this to match what was actually built

Before judges arrive: server running, model warmed, browser on the Translate tab, S24 plugged in with
`adb reverse tcp:8000 tcp:8000` done and `http://localhost:8000/m` already opened once IN CHROME (not Samsung
Internet, the S24's default browser):
`adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`
(adb is `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`). The phone page must say "✓ Ready offline" and its
footer build stamp must match the laptop's footer (same build). `scripts\offline_check.py` should end "OFFLINE OK".
Backup: a screen recording of a full successful run on the phone.

1. **Prove it's offline (20 s).** Turn laptop Wi-Fi off in front of them. Point at the green OFFLINE badge.
2. **The problem (40 s).** Translate tab, "Load sample", Compare switch ON. Sentence:
   `Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.`
   Raw NLLB column (mode=raw) shows `{{ग्राहक}}` / `{{عميل}}`; LinguaGrid column keeps `{{customer}}`.
   "A plain translator would ship this broken string to your app."
3. **App UI strings (60 s).** Load `field_app.en.json`, translate into all five, phone preview in Arabic (RTL) and
   Malayalam. Edit one Malayalam cell; it is saved as a human translation (PUT /api/tm) and the bundle updates.
   Add one new key and re-run: only that key is translated (incremental sync).
4. **Chat (60 s).** Replay `chat_session.json`: owner writes Malayalam, then Hindi, then Swahili; technician sees
   English; replies arrive in the owner's language. Language detected per message.
5. **Templates (60 s).** Weekly Solar Health Report: "Localize" once, then "Fill" for a Kochi site and switch
   languages instantly. Point at ₹1,25,000 Indian grouping and the Arabic layout. "Translate once, send every week."
6. **Glossary (30 s).** Translate tab, Compare ON: `Your plant yield dropped because of soiling on string 3.`
   Glossary-off column (mode=no_glossary) shows the crop-harvest mistranslation; LinguaGrid column fixes it.
   (No translation memory is involved in the comparison, so it is live every time.)
7. **Phone, offline (40 s).** On the S24 (Chrome, `/m`) switch to Arabic and Malayalam, show the weekly report.
   Unplug the USB cable, pull down to reload: the header turns amber "Laptop not reachable · saved copy", and the
   app, the templates and the language switch (incl. Arabic RTL) still work from the phone's cache.
   Be honest: "Translation runs on the laptop; the phone keeps working offline with pre-localized content. Running the
   model on the phone itself is the next step — the same NLLB model already runs on Android in RTranslator."
8. **Close (20 s).** "Everything runs on this laptop with no paid API. The model is swappable, so a
   commercial-licence model can replace NLLB without touching the rest."
