# Demo video script (under 5 minutes)

Record the screen with the narration. Internet stays **off** for the whole video.

## Before recording (5 min)

1. Run `.venv\Scripts\python scripts\verify_offline.py`. It should end with "OFFLINE OK - no inference server".
   Keep the table open: it is the first shot.
2. Turn **Wi-Fi off** (and unplug the cable). Show the network icon in the taskbar.
3. Start `LinguaGrid.bat`. The window opens on **Proposals**.
4. Optional: in Proposals, delete nothing. The ml variant from rehearsal can stay; the "Update translation" button then shows that
   approved strings are reused.

## Script

**0:00 – 0:20 · Offline.** Show the taskbar ("No internet") and the verify_offline table: 0 blocked attempts,
0 server sockets.
> "LinguaGrid runs IndicTrans2, an MIT-licensed 200M model, inside this desktop app on the CPU. There's no internet
> and no inference server: the window talks to the engine in memory."

**0:20 – 1:50 · Phase 1, Malayalam proposal.**
1. Proposals → template **annual_maintenance**, customer **DEMO-C-006**, language **Malayalam** → **Localize**.
   Point at the summary (on an empty store: "15 strings translated, 12 labels drafted, 1 model call"). For a clean
   take, move `data/proposals/` aside before recording.
2. Edit one paragraph (block:recipient), then click outside. It turns **approved**.
3. Edit one category label: mountingType `ground_mounted` → നിലത്ത് സ്ഥാപിച്ചത്. It turns **approved**.
4. **Preview**: point at the Indian grouping ₹1,57,394.30 and the edited label.
5. Click **Update translation (only changed blocks)**: nothing is re-translated and the approved edits stay.
6. **Export variant** and **Export dictionary**: two JSON files.
7. **Unload model**. Switch the customer to **DEMO-C-010** → Preview. The counter shows "0 model calls to render".
> "Totals use Decimal arithmetic rounded half-up. Labels are looked up by canonical ID. Approved edits are never
> overwritten, and another customer renders with the model unloaded."

**1:50 – 3:40 · Phase 2, Playground.**
1. **T04**, en → ml, tick **Compare context OFF vs ON**. Switch the domain to **solar**: പി. വി. സ്ട്രിങ്. Then the
   hint **sewing**: നൂൽ. With no context, the ambiguity note appears.
   > "The same sentence gets three interpretations, depending on context."
2. **T02** (battery), en → hi, tick **Baseline (raw model)**. The baseline column shows red warnings: "-2.5 kW"
   came out as "- 2.5 किलोवाट" (sign split off, unit spelled out) and SOC as "एस . ओ . सी .". The customized column
   shows 0 errors.
3. Show a safeguard catching a real meaning change, and the fallback. Paste, en → ml, domain **battery**:
   `Do not export power to the grid unless the battery is above 20%.`
   The model writes "if the battery is above 20%, do not export", which is the opposite rule. A red
   **conditional_lost** warning appears under the sentence. Click **Use source text for this sentence** (or **Edit**).
   > "The safeguards don't hide a wrong translation: they flag it, and you can fall back to the source."
4. Reverse directions: **ml → en** (T01) and **hi → en** (T03). Point at the latency line (~100–300 ms).
5. Mention the protected terms box: add "SolYield" and translate a general sentence. No solar words appear.

**3:40 – 4:30 · Packs.**
1. Packs tab: ml, hi, ta installed; the two shared assets with their sizes.
2. **Remove ml**. Go back to the Playground: Malayalam is no longer offered. hi → en still works.
3. Mention: "The models stay because hi still needs them. The Malayalam variant files are kept. Reinstalling is one
   click (Install)."
4. Reinstall ml.

**4:30 – 4:55 · Numbers.** Show `evidence/benchmark.md`: median 72–146 ms per short message warm and uncached,
+523 MB RAM, 1.17 GB peak, 33/33 context checks, safeguard errors 32 → 0.
> "Desktop numbers only. The mobile path is documented, not claimed."

## If something goes wrong

- The first translation after start takes ~1–5 s: that's the model loading (the metrics show "cold start").
- If the window is blank, close it and start `LinguaGrid.bat` again.
- A clean headless check: `.venv\Scripts\python app_desktop.py --check`.
