# OVERNIGHT_PLAN.md — the full brief for the overnight run (12–13 Dec 2026)

You are Claude Code (Opus) working alone overnight on LinguaGrid, the user's entry in the SolYield AI Hackathon,
Challenge 1 (offline translation & intelligent localization engine). The user is asleep. The hackathon starts
**Sun 13 Dec 2026 at 08:30 IST**; submission guidelines arrive then. Judges will run the submitted app on their own
"common judging hardware". The user wants to win: everything below is in service of (1) not being disqualified,
(2) running first time on a judge's machine, (3) proving measurable value, (4) the user being able to explain it.

**Re-read this file whenever your context is compacted, and before starting each step.** It is the source of truth
for the night. If it conflicts with CLAUDE.md, this file wins; update CLAUDE.md to match at the end of each step.

---------------------------------------------------------------------------------------------------------------------
## 0. Ground rules for tonight

1. **Never stop to ask the user anything.** They are asleep. Make the most reasonable choice, record it in
   `DECISIONS.md` (one line each: time, decision, why, how to undo), and keep going.
2. **Never delete user data:** `data/linguagrid.db`, `data/seed_tm.csv`, `data/glossary.csv`, `evidence/`, `.git`.
   For any other file you want gone, move it into `_to_delete/` (git-ignored) and list it in MORNING_BRIEF.md — the
   user deletes by hand. Back up `data/linguagrid.db` to `data/backups/linguagrid-<timestamp>.db` before any step
   that changes the schema or cache keys.
3. **After EVERY step:** run the fast tests (`.venv\Scripts\python -m pytest -m "not slow"`), commit with message
   prefix `overnight: `, `git push`, and overwrite `HANDOFF.md` with: time, steps done, step in progress and its
   exact sub-state, what's broken (with error text), next 3 actions. HANDOFF.md must always let a fresh agent
   (Claude or Gemini) continue without this conversation.
4. **If a step breaks things and you can't fix it within ~30 minutes:** `git revert` that step's commits (or
   `git stash` uncommitted work), log it in HANDOFF.md and MORNING_BRIEF.md, move to the next step.
5. **Network:** allowed tonight ONLY for installing pinned packages and downloading models. The shipped app must
   never touch the network. No paid APIs. No API keys.
6. **Don't change things outside `C:\hack\linguagrid`** (no global installs without need, no system settings).
   `pip`/`npm` installs go into `.venv` / `web/node_modules` / `mobile/node_modules`.
7. **Pushing is approved** (repo `github.com/stredevirad/linguagrid`, private, branch `main`).
8. **Don't break what works.** Keep the FastAPI dev server and its tests working; the desktop app wraps it.
9. **The phone (Samsung S24) may be plugged in, but the user is asleep:** don't depend on phone tests tonight. List
   phone checks for the morning in MORNING_BRIEF.md.
10. **Terminal display:** the Windows terminal shows Arabic text reversed. That is display only. To check Arabic,
    print Unicode code points, never trust the terminal's rendering.
11. **Shell escaping bit us before** (backslashes collapsed, `\1` became a control character, `\b` became a
    backspace in PROGRESS.md). For any file content with backslashes or non-ASCII, use the Write/Edit tools or a
    Python script written with the Write tool. After each step, scan changed text files for control characters.
12. **Usage limits:** if a 5-hour limit pauses you, Claude Code resumes automatically after the reset. Expect it;
    HANDOFF.md must be current before any long operation (model downloads, full test runs).

---------------------------------------------------------------------------------------------------------------------
## 1. The rules we must satisfy (from the organisers)

### 1a. Challenge 1 (application form, Dec 2026)
Open-source, OFFLINE multilingual translation engine for English, Hindi, Malayalam, Tamil, Arabic, Swahili.
Intelligent localization of application interfaces, chatbot conversations, static content and structured templates
(forms, reports, proposals): customize, translate, preserve formatting, save reusable templates. On-device AI only,
no paid APIs or cloud inference, potential integration into Android and iOS apps (React Native).

### 1b. "Hardware & compute guidelines" (Guidelines.docx in the repo root; also put verbatim into OFFICIAL_RULES.md)
Key binding sentences:
- "All translation, speech recognition and synthesis run on the local device. No remote inference, proprietary AI
  engines or paid inference APIs."
- "Download models and runtime assets in advance. The submitted application must work after external network access
  is disabled."
- **"A local static file server is allowed, but it must not execute AI inference."**
- **"Models, voice assets and dependencies must permit the intended commercial use and redistribution."**
- "You may use pretrained models and improve results through glossaries, translation memory, placeholder protection,
  vocabulary prompting, pronunciation rules, preprocessing or model optimization." (= exactly our approach)
- "Fine-tuning earns credit only when it delivers measurable improvements … If you use fine-tuning, include the
  fine-tuning code." (We do NOT fine-tune. We must still show measurable improvements from our pipeline.)
- "…submit a reproducible offline application for evaluation on the common judging hardware."
- 8 GB RAM is called "generally a reasonable starting point", 16 GB "more comfortable" — suggestions, not cutoffs.

### 1c. Organiser announcement, 12 Dec
AI coding tools are encouraged without restriction. "Participants are responsible for understanding, validating and
ensuring the quality of their final implementation." "The technical constraints specified in the respective problem
statements, including offline inference and open-source model requirements, continue to apply."
Hackathon starts 13 Dec 08:30; submission guidelines and other details are shared then.

### 1d. What this means — the four compliance problems in the build as of 5 Dec
| # | Problem | Rule broken | Fix (this plan) |
|---|---|---|---|
| C1 | Default model NLLB-200 600M is **CC-BY-NC 4.0** | commercial use + redistribution | Step 2: MADLAD-400 3B (Apache-2.0) |
| C2 | `server/app.py` (FastAPI/uvicorn) runs the model and is how the UI and phone get translations | "local static file server … must not execute AI inference" | Step 3: desktop app, in-process engine, static-only serving |
| C3 | fastText `lid.176.ftz` is **CC-BY-SA 3.0** (share-alike) + needs a NumPy-2 workaround | dependencies must permit commercial use/redistribution; avoid doubt | Step 4: remove; script + stop-word detection only |
| C4 | Judges run it on unknown hardware | reproducible offline application | Step 4: one-command setup, checksums, fresh-clone rehearsal, RAM/time table |

---------------------------------------------------------------------------------------------------------------------
## 2. What exists today (state at end of 5 Dec; verify against git log — later work may exist)

Machine: Windows 11, Intel Core Ultra 5 125H (14 cores; 4 intra_threads measured fastest for NLLB — P-cores),
16 GB RAM, no NVIDIA GPU. Python 3.11 from `uv` (`py -3.11` does not exist), `.venv` in the repo. Node v26.
adb at `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe` (not on PATH). Repo: `C:\hack\linguagrid`.
Starter-kit root copies `glossary.csv`/`seed_tm.csv` are stale — the live ones are in `data/`.

### Engine (`engine/`)
- 7-step pipeline, `localize_batch(texts, src, tgt, mode)` with modes `full` / `no_glossary` / `raw`:
  1 exact TM (human wins) · 2 glossary rewrite (English pre-edit) · 3 protect → `[N]` markers · 3b pattern TM on
  masked text · 4 translate (batched) · 5 restore + numeral normalisation + post-fixes + glossary replace ·
  6 validate + retry ladder (`[N]` → `ZZNZZ` alternate markers → split-around-token flagged `fallback_split` →
  `needs_review`) · 7 store exact + pattern TM (only when clean). `raw` = bare model; `no_glossary` never reads or
  writes TM (so the live compare demo can't be spoiled by cache).
- Marker study (NLLB): `[N]` survived 82/85 tokens, best of 7 styles; ZZNZZ rescued 3/3 failures; full ladder 85/85.
- TM keys include `glossary_version` (hash of glossary.csv) and a post-fix version number (bump whenever a post-fix
  rule changes). Seed import is INSERT-ONLY (never overwrites a UI edit). `PUT /api/tm` and inline edits also
  store a human PATTERN entry when the source has protected tokens.
- Post-fixes: Hindi final `.` → `।` (only if English ended with `.`; decimals/abbreviations/ellipsis untouched);
  Malayalam broken chillu repair (`ര ല ള`+virama+space→chillu; `ന്`→`ൻ` only before a broken-off fragment; join
  `chillu + space + റ്റ ത്ത ട്ട ക്ക പ്പ ന്ന ണ്ട ന്ത മ്പ`; never touch `ആണ്`, `കരാറിന്`, `ജനറേഷന്`, `എന്ന്`, `കല്ല്`);
  Malayalam ZWNJ insertion in `ഓഫ്‌ലൈ` (also joins `ഓഫ് ലൈ`); colon→visarga/aytham fix; tag spacing; curly quotes
  normalised before the model, dashes/symbols protected, any `⁇` → needs_review; placeholder+unit (`{{percent}}%`,
  `CO₂`) protected as one piece.
- Glossary (`data/glossary.csv`, columns `rule,source_term,replacement,languages,match,condition,note`; match =
  word | word_cs | regex): DNT for SolYield, Enphase, SolarEdge, Fronius, Sungrow, Solis, Growatt, SMA, GoodWe,
  Sofar, MPPT, kWh, kWp, kW, MW, DC, AC, INV-\d+, SY-\d+, E-\d{1,4}; `(?i:\bstring \d+\b)` DNT for **ar,sw only**;
  multi-word rewrites (solar power plant/solar plant→solar site, plant yield→solar site energy output, plant energy
  output→…, energy yield, yield loss, soiling loss, soiling→dust on the panels, lost generation / generation loss /
  energy|power|solar generation→electricity production, AMC→annual maintenance contract, raise a ticket→raise a
  service request, solar system→solar power system, quote noun phrases→price quotation; never bare
  generation/plant/yield/quote; "report generation" is a deliberate untouched CONTROL line); replace rules: ta
  `கம்பி→ஸ்ட்ரிங்` when source has "string"; ar stem `مت?حوّ?ل→عاكس` when source has "inverter" and not
  "transformer" (unconfirmed by a native speaker). Glossary version last seen `e2534729af`.
- `data/seed_tm.csv`: 60 human translations (56 from the user's native review of ml/hi/ta, 4 ar/sw fixes nobody
  native checked). Key source for evaluation (see Step 5).
- `detect.py`: script first (Devanagari→hi, Malayalam→ml, Tamil→ta, Arabic→ar); Latin: Swahili stop-words first,
  then English list, fastText only on ties (fastText called Swahili "Italian").
- Formats (`engine/formats/`): shared core splits into sentences first (a whole-paragraph segment once dropped a
  sentence); i18n JSON with incremental sync + bundles in SQLite; chat; HTML/Markdown (`<md-b>` temp tags for
  `**bold**`); DOCX with complex-script bold/italic and RTL. Templates (`templates.py`) localize once, render with
  no model call; Arabic values wrapped in `<bdi>`/FSI…PDI; `locale_fmt.py` custom lakh grouping for en/hi/ml/ta_IN,
  KSh for sw_KE, currency stays the template's currency.
- Measured (NLLB, laptop): 0.15 s/sentence batched (~0.5 s single), raw model broke `{{customer}}` in all 5 languages.

### Server / UI / tooling
- `server/app.py` FastAPI: endpoints per CLAUDE.md "API" (targets grouping, `target` field, documents download
  route, health with `engine`, `model_calls`, `language_info`), CORS to private networks only, offline Swagger UI,
  telemetry off. 224 tests (190 fast) as of last report.
- `web/`: React + Vite + TS + Tailwind, @fontsource Noto fonts bundled, vite-plugin-pwa (autoUpdate fixed, build
  stamp in footer), six tabs (Translate with Compare raw/no_glossary/full; App UI strings with phone preview,
  incremental sync, inline edit; Chat replay; Templates; Documents; Glossary & Memory), `/m` phone view caching
  bundles/templates in localStorage, service worker works on `localhost` via `adb reverse tcp:8000 tcp:8000`.
  Phone URLs must be opened in Chrome explicitly:
  `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d <url>`.
- Scripts: `setup_models.py`, `smoke_translate.py`, `compare_modes.py`, `measure_p1.py`, `offline_check.py`
  (16/16, 0 network attempts), `prepare_demo.py` (fresh clone demo-ready; 0 model calls on a ready DB),
  `make_docx_fixture.py`. Docs: README, `docs/HOW_IT_WORKS.md`, `DEMO.md`, PROGRESS.md, CLAUDE.md, PROMPTS.md.
- `mobile/`: Expo scaffold only (P7 never built). **Do not build it tonight** — under the rules the phone may not
  call the laptop for inference; the static phone pack covers the phone story.

### Possibly done on 11–12 Dec (check git log!)
The user was given prompts R1 (rules → OFFICIAL_RULES.md), M1 (MADLAD swap), M2 (desktop app), M3 (packaging).
It is unknown whether any were run. Step 1 decides.

---------------------------------------------------------------------------------------------------------------------
## 3. Advisor measurements on candidate models (2-core cloud VM, same probe sentences, 11 Dec)

| Model | Licence | Markers kept ([N] probe) | s/sentence (2 vCPU) | Notes |
|---|---|---|---|---|
| NLLB-200 distilled 600M int8 | CC-BY-NC 4.0 — BANNED | 82/85 | 0.14 | current |
| M2M100 1.2B int8 | MIT | 21/85 | 0.24 | Malayalam/Tamil nonsense — rejected |
| **MADLAD-400 3B int8** | **Apache-2.0** (ct2 conversion repo tagged MIT) | **84/85** | ~0.5 | chosen |

MADLAD details observed:
- Repo `SoybeanMilk/madlad400-3b-mt-ct2-int8_float16`, files: `model.bin` (~2.8 GB), `spiece.model`,
  `shared_vocabulary.json`, `config.json`, tokenizer files. Load with `compute_type="int8"` on CPU.
- **Prompt format:** target language tag is a SOURCE prefix: tokens = `sp.encode("<2ml> " + text)` + `["</s>"]`;
  no `target_prefix`; decode `hypotheses[0]` directly. Tags used: `<2hi> <2ml> <2ta> <2ar> <2sw> <2en>`.
- Peak RSS ~5.1 GB during load on the VM (steady state unmeasured). Measure on the laptop.
- Reverse (chat): ml/hi/sw→en all correct ("My solar panel is running low today." / "What's the matter?" /
  "The display shows E-21." / "Thank you, do I have to pay anything?" / "…Do the panels need to be cleaned as well?").
- Malayalam quality better than NLLB on the known-bad lines: offline banner correct ("നിങ്ങള്‍ ഓഫ്‌ലൈനിലാണ്…",
  NLLB had said "NOT offline"); "Mark as resolved" → "പരിഹരിച്ചതായി അടയാളപ്പെടുത്തുക" (identical to the user's seed).
- Raw MADLAD still fails in ways our pipeline fixes (keeps the demo story): `{{customer}}`→`{{ग्राहक}}`,
  `{{കസ്റ്റമര്‍}}`, `{{வாடிக்கையாளர்}}`, `{{عميل}}`, `{{mteja}}` (all 5); transliterates SolYield/Sungrow
  ("सोलइल्ड", "சங்ரோ"); Arabic dropped `<b>` tags and the final period; "inverter"→محول (transformer) in ar,
  "மாற்றி" in ta; "generation"→पीढ़ी/തലമുറ (human generation); Tamil "soiling"→"மலம்" (faeces), "solar panels"→
  "சூரியக் குழாய்கள்" (pipes); Hindi ends sentences with "." not "।"; Hindi glued "स्ट्रिंग3पर"; Swahili often uses
  infinitives ("kugundua", "kuzalisha") where a finite verb is needed; "plant yield" → crop/plant meanings in ar/sw.
- **Malayalam encoding difference:** MADLAD writes OLD-STYLE chillus as consonant + U+0D4D + **U+200D (ZWJ)**
  (e.g. `ര്‍`, `ല്‍`, `ള്‍`, `ണ്‍`, `ന്‍`) instead of atomic chillus (ൺ ൻ ർ ൽ ൾ ൿ = U+0D7A–U+0D7F). Normalise to atomic.

---------------------------------------------------------------------------------------------------------------------
## 4. The steps (in priority order — compliance first)

### STEP 1 — Orient (≤15 min)
- `git status`, `git log --oneline -30`, read CLAUDE.md, PROGRESS.md, HANDOFF.md, OFFICIAL_RULES.md, DECISIONS.md
  (create if missing).
- If OFFICIAL_RULES.md lacks the guidelines: convert `Guidelines.docx` (repo root; python-docx is in .venv) to
  Markdown verbatim and append sections 1b–1c of this plan. If `Guidelines.docx` is missing, use section 1b here.
- Decide which of Steps 2–6 are already fully done (check code + tests, not just commit messages). Write the result
  into HANDOFF.md. Run the full test suite once to know the baseline; record failures.
- Make sure Claude Code-generated changes from 11–12 Dec (if any) are committed.

### STEP 2 — Model swap to MADLAD-400 3B (fixes C1)
1. Back up the DB. Download the model into `models/madlad400-3b-mt-ct2-int8/` via `scripts/setup_models.py` (pin
   the Hugging Face revision commit hash; record sha256 of every file; verify; skip if present). Use
   `huggingface_hub` (pin it) or plain HTTPS with resume support; the download is ~2.8 GB.
2. `engine/backends/madlad_ct2.py` implementing the same protocol as `nllb_ct2.py` (load once, warm-up, batch,
   beam 2, `max_decoding_length` 256, threads from config). Language tags per section 3. Tune `intra_threads`
   (try 4, 6, 8) and `inter_threads`, record s/sentence and peak RSS for each, pick the best, write the table to
   `evidence/madlad_tuning.txt`.
3. Make MADLAD the default and the only shipped backend. Backend name + model revision go into the TM cache key so
   no NLLB machine translation (exact or pattern tier) is ever reused. Human entries stay valid (they're
   backend-independent). Keep `nllb_ct2.py` only if a test needs it, with a module docstring "NOT SHIPPED:
   CC-BY-NC"; remove NLLB from `setup_models.py`, README, CLAUDE.md "Model download", health/engine strings.
   Move the NLLB model folder to `_to_delete/` (don't delete).
4. New Malayalam post-fix: ZWJ chillus → atomic chillus (`ണ്‍→ൺ`, `ന്‍→ൻ`, `ര്‍→ർ`, `ല്‍→ൽ`, `ള്‍→ൾ`, `ക്‍→ൿ`),
   applied before the existing chillu/ZWNJ rules; unit tests incl. negatives (a virama + ZWNJ must not change).
   Bump the post-fix version.
5. Re-check every existing post-fix and glossary rule against MADLAD output (they were tuned on NLLB):
   - Hindi danda rule must fire on MADLAD's "." endings.
   - Existing Malayalam chillu/ZWNJ rules must still be correct (MADLAD writes `ഓഫ്‌ലൈ` with ZWNJ already).
   - Tamil: add rewrite or replace rules as evidence shows (e.g. ensure "soiling" is always rewritten before the
     model; check "solar panels" isn't "pipes" in full mode; check `string N` rendering — MADLAD wrote "சரம்").
   - Arabic: check the inverter stem rule still matches MADLAD's forms; check `<b>` survives in full mode.
   - Swahili: check finite verbs in full mode; seed obvious demo lines if wrong (mark as unreviewed).
   - Decide per language whether the `string N` DNT should change (ar,sw today) — base it on evidence only.
   Every change: a test + a line in DECISIONS.md.
6. Re-run and save to `evidence/` (new files suffixed `_madlad`, keep the NLLB ones as history):
   the marker probe (`evidence/probe_markers.py` adapted to MADLAD), `scripts/measure_p1.py`,
   `scripts/compare_modes.py`, `scripts/offline_check.py`, `scripts/prepare_demo.py` on a COPY of the DB, then on
   the live DB (re-localize bundles and templates so the demo uses MADLAD output; human seeds still win).
7. Update tests that assert NLLB-specific raw strings to assert behaviour instead (e.g. raw mode breaks
   `{{customer}}`; full mode keeps it). Full test suite must pass.
8. Write `evidence/ml_review_pending.md`: every Malayalam line in the field_app bundle and the three templates that
   does NOT come from a human seed, as a table `# | key/segment | English | Malayalam`, so the user can review at
   07:00. Do the same, shorter, for hi and ta (`evidence/hi_ta_review_pending.md`).
9. Update CLAUDE.md (architecture, model download, known model behaviour — replace the NLLB section with MADLAD
   facts from section 3 plus your laptop measurements), PROGRESS.md "Measurements".
Acceptance: full suite green; offline_check passes with MADLAD; `{{customer}}` demo line shows raw broken vs full
intact in all 5 languages; DB backed up; no NLLB in the shipped path.

### STEP 3 — Desktop app; no inference server (fixes C2)
1. Install `pywebview` (BSD-3) pinned in requirements (on Windows it uses Edge WebView2 via pythonnet; WebView2 is
   preinstalled on Windows 11 — document the runtime download link for older Windows in README).
2. `app_desktop.py`: loads the engine once in-process; opens a pywebview window on `web/dist` served by pywebview's
   built-in static file server (static files only). Exposes a JS API object with one method
   `request(method, path, json_body, files_b64=None)` that dispatches to the EXISTING FastAPI app **in-process** via
   `httpx.ASGITransport` (or Starlette TestClient) — no socket, no listening port for inference. All routes, tests
   and engine code stay unchanged. Long-running calls must not freeze the window (run in a worker thread; pywebview
   JS API calls already run off the UI thread — verify).
3. `web/src` API client: one module; if `window.pywebview?.api` exists use the bridge, else `fetch` (dev only).
   Uploads (Documents tab) send base64; downloads return base64 + filename + mime and the UI creates a Blob. Wait for
   the `pywebviewready` event before the first call.
4. Phone, compliant version: `scripts/export_phone_pack.py` writes every localized bundle and every localized
   template (+ language info) as static JSON into `web/dist/phone-pack/` (and a manifest with build stamp).
   `/m` reads ONLY these static files (no `/api` calls). `scripts/serve_phone.py` = plain static file server for
   `web/dist` on port 8000 (stdlib `http.server`), with the no-cache headers the PWA needs; it must NOT import
   `engine/` or `server/` — add a test that imports it in a subprocess and checks `sys.modules`. Phone demo path:
   `adb reverse tcp:8000 tcp:8000` → Chrome `http://localhost:8000/m` (secure context → service worker works →
   unplug → still works). Add an "Export phone pack" button in the desktop app's App UI strings tab that calls the
   export via the bridge.
5. Launchers: `LinguaGrid.bat` and `linguagrid.sh` start the desktop app (build web/dist first if missing).
   `PhoneServer.bat` starts serve_phone.py. Rename the old FastAPI launcher to `dev_server.bat` with a header comment
   "DEVELOPER TOOL ONLY — not part of the submitted app; the rules forbid a local server that runs inference".
6. Extend `scripts/offline_check.py` (or a new `verify_offline.py`) to run the whole demo flow through the desktop
   bridge class (instantiate the API object directly — no GUI needed) with networking blocked, and to assert no
   listening TCP socket was opened by the engine process except pywebview's static server (record which port and
   that it only serves files).
7. Try launching the real window once (`LinguaGrid.bat`), confirm it opens and a translate round-trip works (log /
   screenshot via `pywebview` if possible). If the GUI can't be verified headlessly, say so in MORNING_BRIEF.md and
   list exactly what the user must click at 07:00.
Acceptance: the desktop app translates with no inference server; the phone pack works from a static server; tests
green; docs say the FastAPI server is dev-only.

### STEP 4 — Licences and reproducibility (fixes C3, C4)
1. Remove fastText: delete its use from `detect.py`, `requirements.txt`, setup; move `models/lid.176.ftz` to
   `_to_delete/`. Keep the chat-sample detection test (ml, ml, hi, sw; technicians en) passing; add a few more
   Latin-script en/sw cases (short greetings, "Asante", "Habari", English with "na"/"ya"-like tokens).
2. `THIRD_PARTY_LICENSES.md`: one row per model, dataset, font, library (Python + npm production deps + Swagger UI
   copy + DesktopTranslator-derived code) with licence, commercial use ✓/✗, redistribution ✓/✗, link. Generate the
   Python and npm parts with a script (`pip-licenses`/`license-checker`-style, offline afterwards) and check by hand
   that nothing is NC/ND/GPL-incompatible with commercial use. Flag anything doubtful in MORNING_BRIEF.md.
3. `setup.bat` / `setup.sh`: create `.venv` with Python 3.11 (detect `py -3.11`, `uv`, or `python3.11`), install
   pinned requirements, `npm ci` + build `web/dist`, download + checksum models, run `prepare_demo.py`, run
   `verify_offline.py`. Clear messages, idempotent, and an `--offline-models <dir>` option to copy models from a
   USB/folder instead of downloading.
4. **Fresh-clone rehearsal:** clone the repo into `%TEMP%\lg_fresh`, run setup with `--offline-models` pointing at
   the already-downloaded model folder (do not re-download 2.8 GB), launch the app's API object, run
   verify_offline. Fix every problem found. Repeat until clean. Record total time.
5. Measure on this laptop and record in `evidence/hardware_profile.md` + README: peak RAM during model load and
   during a batch, steady RAM, model load time, s/sentence (batched and single), full `prepare_demo` time, disk
   footprint. If peak RAM > 6 GB, try to reduce it (thread counts, `compute_type`, loading once, freeing tokenizer
   copies) and document a minimum-RAM statement honestly (e.g. "8 GB works / tested on 16 GB").
Acceptance: fresh clone → working offline app with documented commands; licence table complete; no fastText.

### STEP 5 — Measurable improvements (what judges explicitly credit)
1. `eval/run_eval.py` + `eval/README.md`. Two sets:
   - **Reference set:** every row of `data/seed_tm.csv` (English source + human target) for ml, hi, ta (reviewed)
     and ar, sw (marked "unreviewed"). Caveat to state honestly: these sentences also informed glossary tuning, so
     chrF on them is optimistic.
   - **Held-out stress set (reference-free metrics):** sentences NOT used for tuning: all field_app strings, all
     template segments, plus ~40 new SolYield-style sentences you write now (alerts, chat replies, form labels,
     report lines) containing placeholders (`{x}`, `{{x}}`, `%s`, `%1$s`), HTML/Markdown tags, numbers+units,
     brand names, IDs, error codes, dates, currency. Save as `eval/stress_set.jsonl` and commit it.
2. Systems compared, TRANSLATION MEMORY DISABLED for all (so we measure engineering, not memorised answers):
   raw MADLAD · LinguaGrid `no_glossary` · LinguaGrid `full` (glossary + protection + post-fix + retries, TM off).
3. Metrics per language and overall: placeholder/tag/number survival % (exact token count match); valid-structure %
   (JSON/HTML/Markdown re-parse; balanced tags); brand/ID/unit preserved %; known-error count (word lists from
   section 3: crop/harvest/plant-botanical, human-generation, transformer-for-inverter, faeces, pipes, ⁇, Latin-script
   leftovers like "at"); Hindi "।" correctness; Malayalam atomic-chillu correctness; chrF (sacrebleu) on the
   reference set; s/sentence; retry-ladder usage counts.
4. Output `evidence/eval_report.md`: one headline table (raw vs full), per-language table, 6–8 before/after
   examples, method + caveats, how to reproduce (`python eval/run_eval.py`). Report honestly, including any metric
   where full is not better. Put the headline table at the top of README under "Measurable improvements".
5. Unit tests for the eval metric functions (fast, no model).

### STEP 6 — Judge readiness and the user's understanding
1. README top section **"For judges"**: what it is (3 lines), compliance at a glance (offline, Apache model, no
   inference server, licence table link), requirements (OS, RAM, disk — from Step 4 measurements), setup in ≤3
   commands, how to launch, how to verify offline, where the eval report is.
2. `SUBMISSION.md`: a compliance matrix — each rule from section 1 → how we comply → evidence file/test name. Plus
   project summary, features mapped to the Challenge 1 list (interfaces, chatbot, static content, forms/reports/
   proposals, reusable templates, formatting preserved, React Native path), limitations, roadmap.
3. Update `docs/HOW_IT_WORKS.md` (simple, non-technical) and `DEMO.md` for MADLAD + desktop app + static phone pack.
   DEMO.md must be a 5-minute script with exact button names and the sample to load at each step, starting with
   "turn Wi-Fi off" and ending with the phone unplug test.
4. `docs/QA_PREP.md`: 30 likely judge questions with short TRUE answers grounded in the code (cite file and function),
   covering: why MADLAD not NLLB (licence + measured quality); why not M2M100 (21/85); how masking and the retry
   ladder work and what happens when a token is lost; exact vs pattern TM; glossary rule types and the "report
   generation" control; Malayalam/Hindi post-fixes and why; how offline is proven; why a desktop app (the static
   server rule); licence audit; eval numbers and their caveats; performance and RAM; limitations (Arabic/Swahili
   not native-reviewed, CPU speed, phone shows pre-localized content only); how it plugs into SolYield's React Native
   app (static bundle JSON in i18next format, downloaded once); what AI tools did vs what the user decided (user
   chose the model after tests, found failure cases, did the native Malayalam/Hindi/Tamil review, decided rules).
5. `docs/PITCH.md`: a 60-second spoken pitch and a 3-minute version using the real eval numbers; plus a 2-minute
   demo-video shot list (in case submission requires a video).
6. Update PROMPTS.md: add a "Day-of" section with the prompt for when submission guidelines arrive (compare
   guidelines to repo, list gaps, timed plan, fix step by step) and keep the X1/X2/X3 emergency prompts.

### STEP 7 — Final verification and morning brief
1. Full test suite with the real model; `verify_offline.py`; fresh-clone rehearsal once more; run `eval/run_eval.py`
   so the report matches the final code; `prepare_demo.py` on the live DB; export the phone pack.
2. Launch the desktop app and click through every tab if you can; otherwise exercise every tab's API path through
   the bridge object with the "Load sample" payloads.
3. Write **`MORNING_BRIEF.md`** (one screen, plain English): what's done (per step ✓/✗), headline numbers, anything
   broken or uncertain, decisions the user should know (link DECISIONS.md), files moved to `_to_delete/`, and a
   timed checklist for 07:00–08:30: review `evidence/ml_review_pending.md` (+ hi/ta), launch `LinguaGrid.bat`,
   phone test via PhoneServer.bat + adb reverse + Chrome, read QA_PREP.md and PITCH.md, what to do at 08:30.
4. Final commit + push. Then stop.

---------------------------------------------------------------------------------------------------------------------
## 5. Time budget and cut list
Aim to finish by ~05:30 to leave slack. Priority if time runs short (cut from the bottom): Step 6.5 video shot list
→ Step 6.4 trimmed to 15 questions → Step 5 stress set reduced to 15 sentences → Step 4.5 RAM reduction attempts.
Never cut: Steps 2, 3, 4.1–4.4, 7.3.
