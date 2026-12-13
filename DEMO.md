# Demo video script (exactly 5 minutes)

Record the screen with the narration. Internet stays **off** for the whole video. Every input and output below was
run on the submitted build on 13 Dec 2026; the outputs are what you should see. Timings vary by ±50%.

## Before recording (5 min)

1. Run `.venv\Scripts\python scripts\verify_offline.py`. It should end with "OFFLINE OK - no inference server".
   Keep the table open: it is the first shot.
2. Turn **Wi-Fi off** (and unplug the cable). Show the network icon in the taskbar.
3. For a clean Phase 1 take, move `data\proposals\` to a folder outside the project (put it back afterwards).
4. Start `LinguaGrid.bat`. The window opens on **Proposals**. Translate one sentence in the Playground once, off
   camera, so the model is loaded (the first call takes 1–5 s).

## Script

**0:00 – 0:20 · Offline.** Show the taskbar ("No internet") and the verify_offline table: 0 blocked attempts,
0 server sockets.
> "LinguaGrid runs IndicTrans2, an MIT-licensed 200M model, inside this desktop app on the CPU. There's no internet
> and no inference server: the window talks to the engine in memory."

**0:20 – 1:50 · Phase 1: proposal edit, save, re-render for a new customer.**
1. Proposals → template **annual_maintenance**, customer **DEMO-C-006**, language **Malayalam** → **Localize**.
   Point at the summary: strings translated, labels drafted, model calls.
2. Edit one paragraph (block:recipient), then click outside. Its status turns **approved** (saved to disk).
3. Edit one category label: mountingType `ground_mounted`, type a correction. It turns **approved**.
4. **Preview**: point at the total **₹1,57,394.30** (Indian grouping) and the edited label.
5. **Export variant** and **Export dictionary**: two JSON files; open the variant: the edit is there as `approved`.
6. **Unload model**. Switch the customer to **DEMO-C-010** → Preview: total **₹49,920.00** (subtotal ₹51,200.00 minus
   a ₹1,280.00 discount, no tax). The counter shows **0 model calls** to render.
> "Totals use Decimal arithmetic, rounded half-up. Labels are looked up by canonical ID. Approved edits are never
> overwritten, and a new customer renders with the model unloaded."

**1:50 – 2:40 · Phase 2: context contrast.** Playground, **T04** "The string is damaged.", en → ml.
1. Domain **solar**: പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്. (a PV string)
2. Domain **general**, hint **sewing instructions**: നൂലിന് കേടുപാടുകൾ സംഭവിച്ചു. (a thread)
3. Domain **general**, no hint: an **ambiguous term** note appears under the sentence.
> "Same sentence, three readings, chosen by the context. General text never gets solar words."

**2:40 – 3:20 · Critical information: baseline vs LinguaGrid.** Sample **T02**, en → hi, domain **battery**, tick
**Baseline (raw model)**.
- Baseline: "- 2.5 किलोवाट" (sign split off, unit spelled out), "एस . ओ . सी ." → red **sign_changed** and
  **unit_missing** warnings.
- LinguaGrid: "-2.5 kW", "SOC", 0 errors.

**3:20 – 4:00 · Auto-repair, then the manual fallback.**
1. Paste, en → ml, domain **battery**: `Do not export power to the grid unless the battery is above 20%.`
   The first translation said "if the battery is above 20%, do not export", the opposite rule. The safeguard caught
   it and the engine re-translated before showing anything: a grey **auto-repaired** badge, output
   ബാറ്ററി 20%-ന് മുകളിലല്ലാതെ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്. (~0.5 s).
2. When no safe alternative exists, the warning stays: ml → en, protected term **ഇൻവെർട്ടർ**, text
   `ഇൻവെർട്ടർ ഓഫ് ആണ്, ദയവായി പരിശോധിക്കുക.` → "The inverter is off. Please check." with a red
   **protected_missing** warning. Click **Use source text for this sentence** (or **Edit**).
> "The safeguards never hide a doubtful sentence: they fix it if they can prove the fix, otherwise they flag it."

**4:00 – 4:40 · Packs: remove and re-import.**
1. Packs tab: ml, hi, ta installed; the two shared model assets with their sizes.
2. **Remove** ml → **Confirm remove**. Playground: Malayalam is no longer offered, with a "not installed" note.
   en → hi "The inverter is offline." still translates.
3. Packs → **Import a pack** path `packs\ml` → **Import**: ml is active again; en → ml works.
> "The models stay because Hindi still needs them, and the saved Malayalam proposals are kept."

**4:40 – 5:00 · Numbers.** Show `evidence/benchmark.md`: 72–146 ms median per short message (warm, uncached),
+523 MB RAM, 1.17 GB peak, 33/33 context checks, safeguard errors 32 → 0.
> "Desktop numbers only. The mobile path is documented, not claimed."

## If something goes wrong

- The first translation after start takes 1–5 s: that's the model loading (the metrics show "cold start").
- If the window is blank, close it and start `LinguaGrid.bat` again.
- A clean headless check: `.venv\Scripts\python app_desktop.py --check`.
