# PROGRESS — read this first, update it at the end of every phase

> **Release cleanup (13 Dec 2026):** HANDOFF.md, GEMINI.md, OFFICIAL_RULES.md, SUBMISSION_STATUS.md, docs/WRITTEN_TEST_PREP.md and superseded evidence files (MADLAD/Arabic/Swahili probes and artefacts, most UI screenshots) were removed from the tree. Mentions of them below refer to the git history.

> **History log, not current docs.** Everything that mentions NLLB-200, MADLAD-400, M2M100, fastText, Arabic or Swahili below is pre-brief history (rejected models / legacy features). The current system is described in README.md and docs/HOW_IT_WORKS.md.

Status legend: [ ] not started · [~] in progress · [x] done and tested

## Phases (prompts in PROMPTS.md)
- [x] P0 Setup (tonight, online): Python venv + pip, model + lid downloads, web/ scaffold with ALL npm packages
      (incl. @fontsource Noto fonts, vite-plugin-pwa, i18next), optional mobile/ Expo scaffold, run.bat/run.sh,
      smoke test, hotspot "Private" profile + phone reaches /api/health, adb reverse check
- [x] P1 Engine core: backends, langs, detect, segment, protect ([N] + ZZNZZ retry), postfix, validate,
      tm (exact + pattern), pipeline with modes full / no_glossary / raw + tests
- [x] P2 Glossary + confidence + seed TM; compare script (raw vs no_glossary vs full); 10-min native review of ml/hi/ta
- [x] P3 Formats: i18n JSON (+ incremental sync, bundles saved to SQLite), chat, HTML/Markdown, DOCX + tests
- [x] P4 Templates + locale formatting (Babel)
- [x] P5a API exactly as in CLAUDE.md + TestClient tests
- [x] P5b Web UI: 6 tabs incl. Compare switch, inline edit -> PUT /api/tm
- [x] P6 Offline proof script, phone view /m as PWA with localStorage cache, hotspot + adb reverse demo, polish
- [ ] P7 (stretch) Expo React Native app using /api/bundles/{lang}
- [x] P8 Docs: README, docs/HOW_IT_WORKS.md (simple judges' explainer), sync DEMO.md with what was built

## 13 Dec 2026 autonomous round (U1-I5, newest first)
- Round 2 unseen text: 120 messy inputs, systematic fixes (digits, CAPS, lists, emojis, e-mail split, phone/brand/°/Ω
  /dd-mm-yyyy protection, rule 15) -> 0 errors in 4 directions. Paragraph 259 words en->xx ~1.9 s (target missed).
- Candidate 1: docs pass, DEMO script re-run on the build, cram sheet, native_check.md, zip built + verified in a
  temp folder (SUBMISSION_STATUS.md). Fast 532 / slow 94 (+17 legacy skips) / ui_smoke 47/47 / verify_offline OK.
  Latency check run was CPU-contended (Defender); evidence/benchmark.md unchanged until the final freeze.
- Context precision: 102 must-not-fire sentences, 0 fires; meter/bill/broad rules dropped; contrast 64/64, 33/33.
- I5 chunk mode (engine/chunks.py, route, Playground panel): kit fragments -> 3 sentences in order, values intact,
  first segment ~142-237 ms warm; Tamil both directions + removal isolation tested; post-fix rule 13.
- I4 proposals: 150/150 real-model renders (5x10x3) with independent Decimal totals; 10 fuzz variations never crash
  and show issues; new IDs get engine-drafted labels; evidence/proposal_matrix.md; 403 fast tests.
- I3 context for 17 terms in both directions (en->xx pre-edits; new xx->en "toEnglish" post-edits with source cues);
  70/70 per-term contrast cases (evidence/context_terms.md), 33/33 old contrast, stress set clean, proposals unchanged,
  ui_smoke 46/46; post-fix rule 12 (stray "zz").
- I2 auto-repair (engine/repair.py: n-best beam 4 -> rewrites -> split) only for flagged sentences; brief's "unless"
  example now repaired; metrics.autoRepaired + UI badge; benchmark_i2: no latency regression, peak 1170 MB.
- I1 hidden-like stress set (160 new inputs): inputs with a safeguard error 18 -> 0, 0 general leaks; 9 systematic
  fixes (Indic->en value masking, day-month dates, comma-as-colon, money regex, safeguard cue gaps).
  evidence/hidden_like_report.md; fast tests 300 pass.
- U2 glossary/label self-review: evidence/glossary_review.md; 18 term fixes (back-translated), reviewed label seeds,
  kit-template bugs fixed at the cause (® after {{customerName}}, ml "operation" = surgery, Subtotal, Line total ...);
  term_not_used info note; context contrast 33/33; fast tests 297 pass; ui_smoke 45/45.
- U1 GUI click-through: scripts/ui_smoke.py (Playwright + installed Edge, pywebview bridge injected, temp data) 45/45 pass,
  0 console errors; scripts/desktop_smoke.py opened the real window + translated through the bridge. Packs/Playground now
  say "not installed" clearly. Found: ml/hi->en "E-21"->"E21"; "unless" flipped in en->ml (flagged, fixed later).

## 13 Dec 2026 (compliance overhaul — see OVERNIGHT_PLAN.md, DECISIONS.md, HANDOFF.md)
- Model: **MADLAD-400 3B MT** (Apache-2.0), `engine/backends/madlad_ct2.py`; NLLB-200 (CC-BY-NC) removed.
- App: **`LinguaGrid.bat`** = desktop window (pywebview), engine in-process, no inference server
  (`app_desktop.py`). Phone: App UI strings → "Export phone pack", then **`PhoneServer.bat`** (static files only).
  `run.bat`/`run.sh` are now `dev_server.bat`/`.sh` (developer tool only).
- Setup: **`setup.bat`** (or `setup.sh`), `--offline-models <dir>` to copy the model.
- Proof: `scripts/verify_offline.py` (evidence/verify_offline.txt). Eval: `eval/run_eval.py` (evidence/eval_report.md).
- fastText removed (detect.py: word lists + word shape). Licences: THIRD_PARTY_LICENSES.md (`scripts/licenses.py`).
- **Measurements (MADLAD, Core Ultra 5 125H):** load ~9 s; ~1.2 s/sentence batched, ~3 s single (8 threads);
  peak RSS 5.2 GB at load, 2.9 GB steady (evidence/madlad_tuning.txt). [N] markers 84/85
  (evidence/marker_survival_madlad.txt). Hardware/RAM/disk: evidence/hardware_profile.md.
- Everything below this section describes P0–P8 (NLLB era); commands like `run.bat` there are now `dev_server.bat`.

## How to run (keep this current)
- Start: `run.bat` (PowerShell/cmd) or `./run.sh` (Git Bash). Serves UI + API on http://0.0.0.0:8000 and prints the
  LAN URLs. Builds web/dist first if it is missing. API docs: http://localhost:8000/docs
- Rebuild the UI after changes: `cd web; npm run build` (no server restart needed). Since P6 the next load of any
  open page switches to the new build by itself (the new service worker skips waiting, claims the page, and every
  open tab reloads once). Check the **build stamp** in the footer of / and /m ("Build 2026-12-05 21:17 · d2b9eb9";
  the time identifies the build, the hash is the last commit).
- **Fresh clone / demo prep: `.venv\Scripts\python scripts\prepare_demo.py`** (offline, no server; stop the server first)
  -> seeds (insert-only) + field_app bundle in hi/ml/ta/ar/sw + all three templates localized. Idempotent: a second
  run ends "model calls: 0" and never overwrites a human edit. `--db <file>` for another database, `--from-sample`
  to resync the bundle to sample_content/field_app.en.json (default: the saved English bundle, so UI-added keys stay).
- Offline proof: `.venv\Scripts\python scripts\offline_check.py` (~40 s, real model, on a temporary COPY of
  data/linguagrid.db) -> pass/fail table, exit code 0 = "OFFLINE OK". Last run: evidence/offline_check.txt.
- Phone view: http://localhost:8000/m (laptop) · over USB: `adb reverse tcp:8000 tcp:8000`, then open it IN CHROME:
  `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`.
- PWA icons: `.venv\Scripts\python scripts\make_icons.py` rewrites web/public/icon-192.png / icon-512.png (pure
  Python, no Pillow; committed, so only needed to change the design).
- Web UI (P5b): http://localhost:8000/ - tabs Translate · App UI strings · Chat · Documents · Templates · Glossary &
  Memory (URL hash #translate, #app-strings, #chat, #documents, #templates, #glossary). Every tab has "Load sample".
- API (P5a): everything is listed with examples at http://localhost:8000/docs. Quick checks from Git Bash:
  `curl -s localhost:8000/api/health` (offline: true, model_calls) ·
  `curl -s localhost:8000/api/bundles/ml` · `curl -s -X POST localhost:8000/api/templates/2/render
  -H "content-type: application/json" -d '{"lang":"ml"}'`. API tests: `.venv\Scripts\python -m pytest tests/test_server.py`.
- Raw model smoke test: `.venv\Scripts\python scripts\smoke_translate.py "text"` (`--bench` compares thread counts)
- Tests: `.venv\Scripts\python -m pytest` (all, ~35 s incl. the real model) or `-m "not slow"` (no model, ~1 s).
- Pipeline measurement: `.venv\Scripts\python scripts\measure_p1.py` (writes evidence/p1_pipeline_measure.txt).
- Raw vs no_glossary vs full: `.venv\Scripts\python scripts\compare_modes.py` (writes evidence/compare_modes.txt;
  uses a fresh temp TM with data/seed_tm.csv, so it shows human corrections and never a stale cache).
- Glossary: edit data/glossary.csv (rules in engine/glossary.py docstring). Human translations: data/seed_tm.csv
  (`src,tgt,source_text,target_text`, one sentence per row), loaded the first time the shared TM is used.
- Use the engine from Python: `from engine.pipeline import localize_batch`;
  `localize_batch(["Hello {{customer}}"], "en", "ml", mode="full")` (one text = one segment).
  A test or script that needs the API without the model: `server.app.create_app(backend=FakeBackend(), db_path=tmp)`. For anything longer
  than one sentence use the P3 adapters (they split into sentences first):
  `engine.formats.text.localize_text(text, "auto", ["ml"])`, `i18n_json.localize_json(data, "en", ["ml"])`,
  `chat.localize_chat(messages)` / `chat.translate_message(msg, "auto", "en")`,
  `html_md.localize_html(html, "en", ["ar"])` / `localize_markdown(md, ...)`, `docx.localize_docx(bytes, ...)`.
- Templates: `.venv\Scripts\python scripts\demo_templates.py` localizes the three sample templates once (shared
  TM/glossary; `--relocalize` to redo) and fills them in all 6 languages with the Kochi example values ->
  evidence/p4_templates/ (+ timings.txt). From Python: `from engine.templates import get_template_store`;
  `s = get_template_store(); t = s.get_by_name("Maintenance quote"); s.localize(t.id); s.render(t.id, "ml")`.
  Formatting alone: `from engine.locale_fmt import format_money, format_number, format_date`.
- Rebuild the DOCX test fixture: `.venv\Scripts\python scripts\make_docx_fixture.py`
  (writes tests/fixtures/sample_report.docx; also a good "Load sample" file for the Documents tab).
- Models (already downloaded; re-running is a no-op): `.venv\Scripts\python scripts\setup_models.py`
- Phone over USB: adb is at `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe` (NOT on PATH):
  `adb reverse tcp:8000 tcp:8000`, then open http://localhost:8000/ on the phone.

## What works right now
- P0 (2026-12-05): .venv = Python 3.11.16 (uv-managed interpreter; `py -3.11` is NOT installed on this laptop, only
  3.12/3.13 are). All packages in requirements.txt installed and pinned; full lock in requirements-lock.txt.
  fasttext-wheel installed in 1 s, so no install fallback is needed (but see the Swahili note below).
- models/nllb-200-distilled-600M-int8/ (model.bin, sentencepiece.model, shared_vocabulary.txt; zip SHA-256 verified)
  and models/lid.176.ftz.
- web/: Vite 8 + React 19 + TS + Tailwind 4 (@tailwindcss/vite) + vite-plugin-pwa 2 + react-router-dom + i18next +
  react-i18next + 5 @fontsource Noto fonts, all pinned exactly. `npm run build` passes; the service worker precaches
  JS/CSS/fonts. The placeholder page renders നമസ്കാരം · नमस्ते · வணக்கம் · مرحبا · Habari and the /api/health status.
- server/app.py: GET /api/health + serves web/dist (unknown paths -> index.html so /m works; path traversal blocked).
- run.bat and run.sh both start the server (tested).
- S24 (SM-S921E) over USB: `adb reverse tcp:8000 tcp:8000` works; the phone fetched /api/health and rendered the UI
  with every script correct (screenshot: evidence/phone_p0_usb.png).
- Node is v26.13.0 (not 20); everything builds fine with it.
- P1 (2026-12-05): engine/ package, no web code. langs, backends/base + backends/nllb_ct2 (intra_threads=4 default,
  beam 2, max_decoding_length 256, warm-up, thread lock, texts with no letters never reach the model), detect
  (script first; Latin = Swahili stop-words FIRST, then English stop-words, fastText `m.f.predict` only as tie-break),
  segment (lossless: separators kept, `"".join(chunks) == text` tested), protect ([N] + ZZNZZ, localized digits,
  forgiving marker reading), postfix (word-final ः/ഃ/ஃ -> ':' only when the source had ':'; spaces around tags and
  glued punctuation), validate, tm (SQLite exact + pattern tiers, human wins), pipeline (modes full / no_glossary /
  raw, retry ladder). 51 tests pass, 1 xfail on purpose (see below).
- Decisions in P1 that are not spelled out in CLAUDE.md:
  - Segment result = `{source, text, issues, from_memory, fallback_split, needs_review, protected_tokens, rung}`.
    `rung` says where the answer came from: memory_exact, memory_pattern, primary, zz_retry, split, needs_review,
    unchanged, raw. `issues` items are `{type, message, token}`.
  - protect.py also masks money (₹1,250), ID/error codes (INV-02, E-21, SY-1042), times (11:40 AM) and ISO dates,
    and text that already looks like a marker ("[3]"). Touching tokens merge into one marker ("<b>{{name}}</b>").
  - needs_review keeps the attempt with the fewest missing tokens and appends any missing token at the end (the
    issue says so), so a token is never dropped. In practice the split rung always keeps tokens.
  - Pattern-tier targets are stored in canonical [N] form even when the ZZ retry produced them. fallback_split and
    needs_review results are never stored. Identical texts in one batch are translated once.
  - Glossary hooks are stubs in pipeline.py (`glossary_rewrite`, `glossary_dnt_patterns`, `glossary_replace`,
    `GLOSSARY_VERSION = "none"`); P2 replaces them with engine/glossary.py.
- mobile/ (stretch, for P7): Expo SDK 58.1.1 blank-typescript (React Native 0.88.1) + i18next, react-i18next,
  @react-native-async-storage/async-storage, all pinned. `npx tsc --noEmit` passes, `npx expo-doctor` 20/20,
  `npx expo start --offline` runs Metro and builds the Android bundle (743 modules, 22 s cold).
  Scaffolded in a temp folder and copied in WITHOUT the template's .git, .claude/settings.json (it enables a Claude
  plugin), AGENTS.md (says to use Expo Router and fetch online docs, which conflicts with P7) and LICENSE (Expo's).
  Expo Go is NOT installed on the S24 yet (user step: install it from the Play Store while online; it must support
  SDK 58).

## Known issues / next step
- **Swahili detection (input for P1 detect.py):** fastText lid.176.ftz misreads short Swahili. On the chat sample,
  "Asante sana. Je, paneli zinahitaji kusafishwa pia?" -> `it` (0.21); restricted to {en, sw} it still says en 0.058
  vs sw 0.033. "Asante sana, fundi atakuja kesho?" -> en. The ml/hi/en messages are fine. So for Latin script, use
  the Swahili stop-word heuristic as the primary en/sw check and fastText only as a secondary signal.
- The raw smoke test reproduces the evidence: hi `{{ग्राहक}}`; ml/ta/ar drop `{{customer}}`; sw `mteja}}`; ar `محول`
  (transformer) for inverter; ml transliterates SolYield/Sungrow into Malayalam script. P1 masking fixes these.
- Wi-Fi/hotspot path NOT tested yet. The laptop's current Wi-Fi (home Wi-Fi) is Public. The process that listens
  is the uv interpreter C:\Users\LENOVO\AppData\Roaming\uv\python\cpython-3.11.16-windows-x86_64-none\python.exe
  (.venv\Scripts\python.exe is only a launcher). Windows created inbound Allow rules (TCP+UDP) for that exe on the
  **Public profile only** when uvicorn first bound 0.0.0.0. After the hotspot is set to Private, an Allow rule for the
  Private profile is also needed. Manual steps are in the P0 summary.
- **Babel (input for P4 locale_fmt.py):** format_decimal gives lakh grouping in en_IN/hi_IN/ml_IN/ta_IN
  (12,50,000.5), and format_currency does for en_IN/hi_IN (₹1,25,000.00), but NOT for ml_IN (₹125,000.00) or ta_IN
  (₹ 125,000.00). P4 needs an explicit `#,##,##0.00` currency pattern for ml/ta. sw_KE gives "Ksh 125,000.00".
  indic-nlp sentence_split (ml/hi/ta) and pysbd work offline with no extra resource files.
- **Phone demo: always open URLs in Chrome explicitly**, never via a plain VIEW intent. The S24's default browser is
  Samsung Internet, whose service-worker behaviour and forced dark mode differ from what we test. Use:
  `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`
  (P6 step 3 and DEMO.md must use this form).
- In Git Bash, stopping `./run.sh` can leave the Python server running on port 8000; stop it with
  `Get-NetTCPConnection -LocalPort 8000 | % { Stop-Process -Id $_.OwningProcess }` in PowerShell.
- `npm audit`: 4 moderate advisories in build-time tooling (glob/minimatch under workbox); nothing shipped to the
  browser. Left alone on purpose (`npm audit fix --force` would change pinned versions).
- Unused Vite scaffold files (App.css, assets/, public/icons.svg, web/README.md) were deleted after P5b (user's OK).
- P1 jargon gaps are fixed in full mode (brand names kept, Arabic inverter, plant yield / soiling / generation /
  AMC): tests/test_pipeline.py::test_full_fixes_solar_jargon and test_full_mode_has_no_crop_or_botanical_words.
- A paragraph sent as ONE segment can lose a sentence (ml chat message 1 lost "What is the problem?"). Always split
  with engine/segment.py first; P3's formats must do this.
- Human corrections only reach the EXACT tier: nothing writes a human PATTERN entry yet, so a human edit of
  "Generated 412.5 kWh today" does not apply to "Generated 518.2 kWh today" (the machine pattern answers).
  **Fixed in P5a** (PUT /api/tm and inline edits now also store a human pattern entry; see P5a below).
- P2 (2026-12-05):
  - engine/glossary.py loads data/glossary.csv (copied from the repo root by engine/paths.py if missing):
    dnt (step 3), rewrite (step 2, English sources only, longest first, ONE pass, never inside protected tokens,
    keeps a leading capital), replace (step 5, applied to the masked text so it can never touch a token).
    Whole-word matching uses our own boundary (Python's \b breaks inside Hindi/Malayalam/Tamil words: \bकम\b matches
    inside कमी). `condition` = space-separated English words; "!word" must NOT appear (new).
    glossary_version = first 10 hex of SHA-256 of the file; used in every machine TM key; /api/health reports it.
    `reload_glossary()` exists for P5a's glossary editor.
  - Arabic inverter rule changed from `word محول -> العاكس` to `regex مت?حوّ?ل -> عاكس` with condition
    `inverter !transformer`. Measured: the model writes محولك / المتحول / المحول / محولات, and a whole-word rule
    caught only 1 of 6 sentences. Stem replace gives عاكسك, العاكس, عاكسات. "Restart the inverter and check the
    transformer" -> the model uses المحول for BOTH, so the rule is skipped there. NOT yet confirmed by a native speaker.
  - New rewrite `plant energy output -> solar site energy output` (ar still said النباتي, sw mmea for the probe's
    hand-rewritten sentence).
  - postfix: a space the model puts between a token and the final punctuation is removed when the source never
    spaces its punctuation ("عاكسك Sungrow ." -> "Sungrow.").
  - get_tm() imports data/seed_tm.csv as human entries. Segment results gained `memory_origin` (human/machine)
    and `confidence` (None unless asked).
  - engine/quality.py: `localize_batch(..., confidence=True)` back-translates in one batched call and scores chrF
    (0-100) against the glossary-REWRITTEN source; protected tokens are left out of the score; needs_review = 0;
    human memory and "unchanged" = 100. Good sentences typically score 45-90. Known blind spot: a glossary-replaced
    word can back-translate badly (Arabic عاكس -> "reflector"), so the ar inverter lines score 26-33 although the
    fix is right.
  - Cleanup at the start of P2: no dead code found (no `if False`, no unreachable lines, no unused imports, no temp
    files). protect.split_around_markers (split rung) and tests' _drop helper are both used. Removed the unused
    `fake` fixture.
- P2 native review (user, 2026-12-05). Decisions now in the code:
  - Rule 1, postfix.fix_hindi_full_stop (hi only, no_glossary + full; raw stays the bare model): a final '.'
    becomes '।' when the source ended with '.', after Devanagari, a marker or a digit only (412.5, "Ltd." and
    "..." untouched). Hindi '.' endings over 19 sentences: full 3 -> 0, no_glossary 5 -> 0 (raw still 2).
  - Rule 2, postfix.fix_malayalam_chillu (ml only): ര്/ല്/ള് + space/end -> ർ/ൽ/ൾ unless after a virama; ന് -> ൻ
    only before a broken-off fragment; chillu + space + fragment (റ്റ ത്ത ട്ട ക്ക പ്പ ന്ന ണ്ട ന്ത മ്പ) is re-joined.
    ണ് and word-final ന് are never touched (ആണ്, കരാറിന്, ജനറേഷന്; also എന്ന്, കല്ല്), unit-tested. Visible in the
    ml no_glossary column: ഉയര് ത്തുക -> ഉയർത്തുക, കീഴില് -> കീഴിൽ, ഇൻവെര് റ്ററിലെ -> ഇൻവെർറ്ററിലെ.
  - Rule 3, glossary dnt `(?i:\bstring \d+\b)` for **ar and sw only**: solar string IDs stay "string 3" there
    (they said "rope"/"wire"). First tried for all languages; that broke ml [2] (the model moved the masked ID
    after the verb: "...പൊടി കാരണം കുറഞ്ഞു string 3.") and hi/ml were fine without it, so it was narrowed.
    ml [1]-[2] are back to the exact pre-rule wording ("മൂന്നാം സ്ട്രിങ്ങിലെ", "പാനൽ സ്ട്രിംഗ് 3 ന്റെ").
  - Tamil replace rule கம்பி (wire) -> ஸ்ட்ரிங், only when the English source contains the word "string", so
    machine Tamil matches the reviewed lines (ஸ்ட்ரிங் 3). Whole word only: an inflected form such as கம்பியில்
    is not changed. Unit-tested (ta [1]-[2] are seeded, so compare_modes.py cannot show it).
  - data/seed_tm.csv: 21 human sentences (ml 3 4 5 6 8, hi 1-8, ta 1 2 5 6 7 8, ar 6, sw 5). Left unseeded on
    purpose so the glossary proves itself live: ml 1, ml 2, ta 3, ta 4, and line [9] (the control) in every
    language. ar 6 fixes "a technician will visit ME"; sw 5 fixes the infinitive "SolYield kugundua".
  - Line [9] "Weekly report generation is scheduled for Monday." is identical in raw / no_glossary / full in all
    five languages and unchanged by the review: "generation" is not over-rewritten.
- Still open: the Arabic inverter rule (مت?حوّ?ل -> عاكس) needs a native speaker. Human seeds for hi/ta 1-2
  transliterate "string 3" (स्ट्रिंग 3, ஸ்ட்ரிங் 3); ar/sw machine output keeps Latin "string 3".
- **For P5a (decided by the user): seed import must only INSERT rows that do not exist yet and never overwrite a UI
  edit.** Today `TranslationMemory.import_csv` -> `put_human` -> `store` upserts (ON CONFLICT DO UPDATE), so every
  time the shared TM is created a seed line overwrites a later UI edit of the same sentence. **Done in P5a**
  (`TranslationMemory.insert_human`, see P5a below).
- data/glossary.csv and data/seed_tm.csv are the live copies; the repo-root files are only the starter kit and are
  now out of date (do not edit them).
- P3 (2026-12-05): engine/formats/ + engine/bundles.py. 44 new tests (40 in tests/test_formats.py, 4 in
  test_engine_units.py); real-model tests run every sample_content file.
  - **Shared core** engine/formats/text.py `localize_texts(texts, src, tgt, mode)`: every adapter goes through it.
    Splits each text with engine/segment.py, sends ALL sentences of a document/bundle to ONE localize_batch call per
    target language (tested by counting calls), re-joins with the original spacing. Tag pairs are never cut in
    two: a tag that wraps the whole text is peeled off first (`<i>One. Two.</i>` -> two sentences), and sentences
    that split a pair (`<a>Link. More</a>`) are merged; if they never balance ("Mail <support@x.com> today." looks
    like an unclosed tag) the sentences are sent one by one after all. A human TM entry for the WHOLE text wins
    (`TranslationMemory.lookup_human`, new), so an edited two-sentence app string or a peeled `<b>Total</b>` cell
    comes back as edited.
  - Live data: adapters never take a path; they use get_glossary() (data/glossary.csv) and get_tm()
    (data/linguagrid.db + data/seed_tm.csv). Tested: the ar/sw "string N" rule, which only exists in
    data/glossary.csv, is applied; the shared TM loads exactly the rows of data/seed_tm.csv.
  - i18n_json: keys never translated (plural _one/_other kept), lists and non-string values kept. Incremental sync:
    existing = existing_targets[lang] if sent, else the saved bundle; a key is reused when its English hash matches
    the hash stored with the bundle (a caller-supplied translation with no stored hash is trusted);
    `existing_targets={lang: {}}` forces a full re-translation. Saves the target AND the English source bundle.
    no_glossary/raw never read or save bundles (like the TM). Result per lang: json, translated_keys, reused_keys,
    issues (with key), segments {key: [...]}, summary.
  - bundles.py: SQLite table `bundles` in data/linguagrid.db (bundle_name, lang, src, data, source_hashes).
    `edit_key(name, lang, "dashboard.greeting", value)` updates the bundle, keeps the hash (the edit survives the
    next sync) and writes a human TM entry for the English text (also one per sentence when both sides have the
    same number of sentences). Unknown bundle/key -> KeyError (P5a: 404).
  - chat: detection is engine/detect.py only (test monkeypatches it). participants default
    {"technician": "en", "owner": "auto"}; a message goes to the other side's language = its fixed language, or the
    language of the owner's most recent message (no look-ahead); before the owner writes, `default_lang` (None =
    untranslated). Sample replay: owner ml/ml/hi/sw -> en, technician -> ml, ml, hi, sw. One localize_batch per
    (source, target) pair. `translate_message` matches POST /api/chat/translate ({detected, text, issues}).
  - html: a block's inside (with its inline tags) is ONE text, so the model sees "Quote for [0] at [1] ([2])."
    instead of fragments; alt/title/placeholder are hidden as "lg-attr-N" during translation so an <img alt>
    inside a translated paragraph is not lost; code/pre/kbd/samp/var/script/style and comments untouched; lang on
    the root (html, or each top-level element of a fragment), dir="rtl" for Arabic. BeautifulSoup writes void tags
    as `<input .../>`.
  - markdown: line by line; #/>/-/1./task prefixes and table pipes kept, separator rows and code fences copied,
    `**x**`/`*x*`/`__x__`/`~~x~~` become temporary tags (protected and validated like HTML), inline code and link
    targets kept verbatim, trailing double-space line breaks kept.
  - docx: every paragraph (body, tables, nested tables, headers/footers). One formatting -> whole translation in one
    run; mixed formatting -> `<fN>` tags so bold/italic follow the words the model moves (tested with a fake model
    that reorders). Tabs, breaks, pictures, fields, hyperlinks kept as `<xN/>`. Arabic: w:bidi / w:rtl /
    w:bidiVisual inserted in schema order. Runs that differ only in invisible properties (w:lang, w:noProof, a
    w:rFonts hint - how Word really saves "Today’s") are grouped as one formatting, so no tag lands mid-word
    (fixture paragraph 7). Every non-English copy gets w:bCs / w:iCs / w:szCs next to w:b / w:i / w:sz: Word draws
    Arabic and Indic text with these, so without them bold would not show. Not yet opened in real Word (no Word on
    this laptop was used) - worth a look at one ml and one ar copy. Known limit: hyperlink TEXT stays in the
    original language.
  - Engine fixes found while testing the adapters on the real model (all measured, all with unit tests):
    - NLLB's SentencePiece has no `‘ ’ “ ” « » — –` or pictographs (⚠ ⚡ 🔋 ✉ ...): the model wrote " ⁇ "
      (the weekly report heading "Report — {{site_name}}" came out "... ⁇ {{site_name}}"). Curly quotes are now
      folded to ASCII for the model input only (backends/nllb_ct2.py QUOTE_FOLD - Word files are full of ’);
      dashes, pictographs and sub/superscript words (CO₂ -> was "CO2", m²) are protected tokens (protect.py
      "symbol"). Safety net: validate.py flags any new " ⁇ " as `unknown_character`, so it goes down the retry
      ladder and ends red (needs_review) instead of passing silently.
    - `{{percent}}%`, `{{size}} MB`, `{{kwh}} kWh`, `₹{{amount}}` are now ONE token (ml wrote the word
      "percent" and dropped "%"). Units gained KB/MB/GB.
    - data/glossary.csv: dnt `DC` and `AC` (hi wrote सीडी = "CD", ar "transport cables" for "DC cables").
      glossary_version is now 7efc70b988. evidence/ stays valid: none of the inputs of compare_modes.py,
      measure_p1.py or evidence/probe_*.py contain a placeholder+unit, currency+placeholder, sub/superscript,
      dash, pictograph, curly quote, DC or AC (checked with a regex), so the 82/85 table still holds.
  - **For the native review / seed TM (model quality, not fixed by code):** ml "You are offline." -> "നീ ഓഫ് ലൈനിൽ
    അല്ല" (= "you are NOT offline"); ml markdown table "Inverter X offline for N hours" -> "ഓൺലൈനിൽ" (online);
    "Mark as resolved" is wrong in all five (hi "तय किया गया अंक", ml "നിശ്ചയിച്ചിട്ടുള്ള അടയാളം"); "Assign to
    technician" reads as a noun ("assignment to technician"); hi leaves "at" untranslated in "Inverter X at Y is
    offline since Z"; ar "inverter inspection" -> "تفتيش المعاكس" (the replace rule only catches مت?حوّ?ل).
    Short UI button strings are NLLB's weakest spot: seed them (data/seed_tm.csv) or edit them in the App UI grid.
  - Ideas not done: generating Arabic plural forms (_zero/_two/_few/_many) for i18next; translating docx hyperlink
    text; Markdown front matter.
- P3 native review, round 2 (user, 2026-12-05, before P4):
  - data/seed_tm.csv now 45 rows. Added: ml offline banner (both sentences + the whole string), "Mark as resolved"
    in all five languages, ml weekly-report cell "Inverter {{inverter_id}} offline for {{downtime_hours}} hours"
    (the cell that came out "online"; there is no standalone "Offline" cell - Status says Resolved), and the user's
    corrections of field_app ml lines 5-12, 14-17, 19 (item 11 `<b>Safety alert:</b> ...` stored as the whole
    string with real tags + one row per sentence, like an inline edit does). field_app ml re-synced (forced): 15 of
    19 keys come from human memory, 0 issues. tests/test_glossary.py checks EVERY seed row keeps each protected
    token of its source exactly once, tags nest, and ml "offline" has its ZWNJ.
  - postfix rule 5 (ml): ഓഫ്ലൈ / ഓഫ് ലൈ -> ഓഫ്‌ലൈ (U+200C after the virama; also joins the model's spaced spelling).
  - **The machine TM key is now `<glossary_version>+pf<postfix.RULES_VERSION>`. Bump `postfix.RULES_VERSION` whenever
    a post-fix rule changes**, else cached machine translations keep the old spelling (6 cached ml entries without
    the ZWNJ were found this way). The first run after this commit translates everything once more.
    /api/health still reports only the glossary hash.
  - Fix in text.py: a whole-text human memory hit kept the text but dropped the spaces around it, so a Markdown
    cell came back as `|ഇൻവെർട്ടർ ...|`; the original leading/trailing spaces are now kept (test added).
  - evidence/sample_report.ml.docx and .ar.docx: translated copies of tests/fixtures/sample_report.docx to open in
    Word (bold via w:bCs, Arabic w:bidi/w:rtl/w:bidiVisual). Not yet checked in Word.
- P4 (2026-12-05): engine/locale_fmt.py + engine/templates.py, 24 tests in tests/test_templates.py (1 slow).
  - locale_fmt: en/hi/ml/ta -> en_IN/hi_IN/ml_IN/ta_IN, ar -> ar_AE, sw -> sw_KE. **Indian grouping is our own code**
    (`indian_group`) for numbers AND money in all four Indian locales, because Babel's currency pattern is not lakh
    for ml_IN/ta_IN: ₹1,25,000 · ₹1,25,000.50 · -₹1,25,000.50 · ₹12,34,56,789, identical in en/hi/ml/ta (tested);
    plain numbers match Babel's format_decimal exactly (tested over 14 values x 4 locales). Money: rounded to 2
    places, ".00" dropped for whole amounts (also for ar/sw), never "-₹0". Strings like "1,25,000.50" are accepted.
    sw: KES is written "KSh" (Babel says "Ksh"). Money always stays in the TEMPLATE's currency (a Kochi quote in
    Swahili is still ₹ - there is no exchange rate offline). Arabic: Latin digits by default; `arabic_digits=True`
    switches numbers, money AND dates to ٠-٩ (Babel's "arab" numbering changes only the separators, and dates
    ignore it, so we switch the digits ourselves). Dates: Babel "long" (5 December 2026, 2026 ഡിസംബർ 5,
    5 Desemba 2026). kwh/percent are written as numbers: the unit is template text ("{{energy_kwh}} kWh" is one
    protected token).
  - templates: SQLite tables `templates` + `template_versions` in data/linguagrid.db; kinds markdown / html / form
    (HTML) / docx (body stored as base64). Variable types text/number/money/date/kwh/percent; a {{variable}} with
    no declared type is text. `localize(id, targets)` goes through the P3 adapters (localize_markdown /
    localize_html / localize_docx: sentence splitting, protected tokens, live glossary + TM, human seeds), then
    checks each version has exactly the source's {{variables}} (issue `placeholder_mismatch`) and stores it.
    `render(id, lang, values, arabic_digits=False)` -> {lang, locale, dir, kind, body, missing}: no model call
    (tested by making any model call fail), HTML values escaped, a missing value stays "{{name}}" and is listed,
    values=None uses the template's example values. A new body/kind/source language deletes the versions
    (render then raises NotLocalizedError -> P5a 409); a rename does not. docx: `docx.fill_placeholders` fills a
    {{placeholder}} split over several Word runs (value takes the formatting of the run where it starts).
  - Samples (insert-only, `seed_samples`, never overwrites an edit): "Weekly solar health report" (markdown),
    "Maintenance quote" (html; 460 panels x ₹210 = ₹96,600 + inspection ₹28,400 = **₹1,25,000**), "Service
    request form" (form, no variables) for "Kakkanad Rooftop, Kochi" (250 kWp). Real model: all three localized
    into 5 languages with 0 issues; render of 6 languages 16-96 ms per template (evidence/p4_templates/).
  - For P5a: TemplateError -> 400/404, NotLocalizedError -> 409; `Template.to_dict()` gives the docx body as base64.
  - **For the native review (ml model quality in the templates, not fixed):** "Prepared for:" -> ഉപയോഗിക്കുന്നവ
    ("those using"); "Maintenance Quote" / "quote" -> ഉദ്ധരണി (a citation, not a price quotation); "Item" ->
    വകുപ്പ് (department); "Reply to this message to accept." -> "...മറുപടി നൽ കുക." (lost "to accept" and a broken
    word: chillu + space + കുക is not in postfix rule 4b's fragment list). Seed them or fix in the UI.
- P4 native review (user, 2026-12-05): 5 ml template seeds ("Maintenance Quote" -> മെയിന്റനൻസ് ക്വട്ടേഷൻ,
  `<md-b>Prepared for:</md-b> {{customer_name}}` - the exact Markdown segment, ** becomes <md-b> - "Item", "This
  quote is valid until {{valid_until}}.", "Reply to this message to accept."); seed file now 50 rows. Glossary
  rewrite `quote -> price quotation` (word, all languages): glossary_version 7efc70b988 -> 54c040c754, and the
  re-localize of all three templates had 0 cached machine hits in every language (the new hash invalidates the
  cache) and 0 issues. hi now मूल्य उद्धरण, ta விலை மேற்கோள் / விலைக் குறிப்பு, sw "nukuu ya bei"; ar not reviewed.
  `TemplateStore.localize` now also returns each language's segments.
- P4 native review, round 2 (user): 10 more ml template seeds (quote line 4, report 5/6/12/16 - Markdown bold
  keyed in the <md-b> form the engine sends -, form 1/2/6/7/8); seed file now 60 rows. Glossary: the bare
  `quote` rewrite became four noun phrases (maintenance quote / this quote / the quote / a quote -> "... price
  quotation"), so the verb is never touched ("please quote your site ID", "Please quote the error code." unchanged,
  tested); new rewrite `solar system -> solar power system` (ml read സൌരയൂഥം, the planets). glossary_version
  e2534729af; re-localize of all three templates: 0 cached machine hits, 0 issues, every seeded ml segment served
  from human memory (weekly report 6/21 segments human, quote 5/16, form 5/14). The seed-row test now compares how
  often each token appears on both sides (`</md-b>` legitimately appears twice in one sentence).
  test_real_html_and_markdown now compares tags and placeholders as sets: the ml quote seed rightly puts
  <i>{{site_name}}</i> before <b>{{service_type}}</b> (validation only requires tags to nest, never their order).
- P5a (2026-12-05): server/app.py = the API of CLAUDE.md on top of the engine; tests/test_server.py (32 tests, 1 slow).
  - **Seed import is insert-only and never overwrites a UI edit.** `TranslationMemory.import_csv` now calls
    `insert_human` (`INSERT ... ON CONFLICT DO NOTHING`); PUT /api/tm and inline edits still upsert (`put_human`).
    The server imports data/seed_tm.csv at every start, so this matters: tested by editing a seeded sentence via
    PUT /api/tm, restarting the app on the same database, and getting the edit back. **Consequence: changing an
    EXISTING row of data/seed_tm.csv no longer reaches a database that already has that sentence** - correct it in
    the UI / PUT /api/tm instead. New rows are still added at the next start. (Do NOT delete data/linguagrid.db
    for this: it also holds the localized bundles, template versions, machine TM and every UI edit.)
  - **PUT /api/tm also stores a human PATTERN entry when the source has protected tokens.** `bundles.remember_human`
    (used by PUT /api/tm and PUT /api/bundles/{lang}) stores: exact for the whole text; exact per sentence when both
    sides have the same number of sentences (as before); and now a human pattern per such sentence: the source is
    masked exactly like the pipeline does (glossary rewrite + DNT terms) and the translation with the same tokens
    (`protect.mask_like`, longest token first). "Generated 412.5 kWh today." -> human pattern "Generated [0]
    today." -> "Generated 518.2 kWh today." comes back in the person's wording with no model call (tested; also for
    an inline edit of `dashboard.last_sync` "Last updated {{time}}"). Skipped, with a note in the response, when a
    token is missing from the translation, appears twice, or is repeated in the source (two `<b>`). A human pattern
    hit is used AS WRITTEN (no post-fix, no replace rules - same as a human exact entry); it is still validated.
    Seed rows do NOT get pattern entries (insert-only exact rows, unchanged behaviour).
  - **Startup never runs NLLB over content.** The lifespan loads + warms the model (warm-up not counted), opens the
    TM (insert-only seed), the bundle store and the template store (insert-only sample templates), reads the
    glossary. Localized bundles and templates are served from SQLite as saved. /api/health has `model_calls` /
    `model_sentences` (translate_batch calls since startup) to show it. Checked on the real server with the live
    data/linguagrid.db: after GET /api/bundles, GET /api/bundles/ml, GET /api/templates and render of all three
    templates in ml/ar/hi, model_calls was still 0 (₹1,25,000 in ml/hi; ar "‏125,000 ₹", dir=rtl). Also tested with a
    counting fake model on a restarted app (bundles + template render + template versions: 0 calls).
  - **CORS + health:** `allow_origin_regex` = localhost / 127.0.0.1 / [::1] / 10.x / 172.16-31.x / 192.168.x on any
    port, no credentials. Real server: preflight from http://192.168.43.10:8000 -> 200 with allow-origin; from
    https://example.com -> 400 with no allow-origin; GET /api/health over the LAN IP (192.168.1.7) -> 200,
    offline: true. FastAPI 0.165 has built-in OpenTelemetry hooks: only the no-op opentelemetry-api is installed (no
    SDK/exporter), and the app switches telemetry off explicitly (`auto_configure: False`, so the env var
    FASTAPI_OTEL_AUTO_CONFIGURE cannot turn on an exporter). P6's offline proof should still check this.
  - **/docs works offline.** FastAPI's default /docs and /redoc pages load Swagger UI / ReDoc / Google Fonts from
    CDNs (measured: cdn.jsdelivr.net, fonts.googleapis.com, fastapi.tiangolo.com favicon), i.e. blank with the cable
    pulled. Now: Swagger UI 5.36.0 (Apache-2.0, `npm pack`, integrity-checked) is committed in server/static/swagger/
    and served at /static/swagger/; /docs uses it with no favicon and `validatorUrl: null` (no badge from
    validator.swagger.io). /redoc is off. Tested: the /docs HTML contains no http(s):// URL.
  - Design: `create_app(backend=None, db_path=data/linguagrid.db, seed_csv=None)`; `app = create_app()` for uvicorn.
    The app keeps its own Engine (backend, TM, bundle store, template store, document jobs) and passes tm/backend
    into every adapter, so nothing falls back to another database (a test fails if the shared TM is touched).
    Translation endpoints are plain `def` (FastAPI's thread pool); the backend's lock serialises model calls.
    No model files -> model_loaded false, translation endpoints 503, everything else works.
  - Response shapes (for P5b): segments use **`target`** (CLAUDE.md) instead of the engine's `text`, and keep
    needs_review / rung / protected_tokens / memory_origin. POST /api/translate -> {source, mode, targets: {lang:
    {text, segments, summary}}}. POST /api/localize/json -> {bundle_name, source, targets: {lang: {json,
    translated_keys, reused_keys, issues, summary, segments: {key: [...]}}}}. GET /api/bundles/{lang} -> the bundle
    JSON itself. PUT /api/bundles/{lang} -> {bundle_name, lang, key, value, json, updated_at}. POST
    /api/chat/translate {message, from, to} -> {detected, detection, text, issues, segments}. Errors: 400 bad value
    (unknown language, invalid glossary rule/regex, bad template), 404 unknown template / bundle / key / job / rule,
    409 render of a language that was never localized, 422 request shape (pydantic), 503 no model.
  - Documents: POST /api/documents (multipart file + targets as "ml,ar" or repeated fields, optional source, default
    en, "auto" allowed) -> {job_id}; .docx / .html / .htm / .md / .markdown, max 20 MB. GET /api/documents/{job_id}
    -> {status queued|running|done|error, source_preview, results: {lang: {status, summary, preview,
    download_url}}}. **Extra route not spelled out in CLAUDE.md:** `GET /api/documents/{job_id}/{lang}` = the
    download URL (filename `<stem>.<lang>.<ext>`). Jobs run as background tasks, in memory (last 50 kept; lost on
    restart).
  - Templates: GET /api/templates (list) · GET /api/templates/{id} (+ `versions`: every stored translation, for the
    phone view to cache) · POST (201) · PUT (partial) · DELETE · POST {id}/localize {targets?} · POST {id}/render
    {lang, values?, arabic_digits?} -> {lang, locale, dir, kind, body, missing, body_encoding}. docx bodies travel
    as base64 both ways. New engine class `TemplateNotFoundError` (404).
  - Glossary: GET -> {version, rules: [{id, rule, source_term, replacement, languages, match, condition, note}]};
    POST / PUT /api/glossary/{id} / DELETE /api/glossary/{id} return the same. id = row number in
    data/glossary.csv. Every rule is checked (parse_rule + all rewrites compiled together) before the file is
    written (LF line endings) and reloaded; the version hash changes, so stale machine TM is not reused. The first
    save re-quotes 3 notes (csv module) - harmless. Tests work on a COPY of the glossary (and check the live file is
    unchanged).
  - TM: GET /api/tm?q=&src=&tgt=&limit= -> {entries, total}; PUT /api/tm {src, tgt, source_text, target_text} ->
    {stored: [{tier, source_text, target_text}], notes}.
  - /api/health also returns `engine` (model name for the header) and `language_info` (code, name, native, rtl).
  - For P5b: "Load sample" can import sample_content/*.json|md|html straight into the Vite bundle (no sample
    endpoint was added - CLAUDE.md's list is exact). The chat replay can call POST /api/chat/translate per message
    (engine/formats/chat.py's localize_chat logic for who-answers-in-which-language would then live in the UI) -
    or P5b may add a replay endpoint if that is simpler.
- P5b (2026-12-05): React web UI in web/src (no new npm packages). Files: api.ts (typed calls, all RELATIVE
  /api/... URLs, so laptop / hotspot / adb reverse all work; no host name anywhere), components/ui.tsx (buttons,
  language picker, segment colouring, token highlight, previews), lib/markdown.ts (small Markdown renderer that
  HTML-escapes everything first), lib/sanitize.ts (DOMParser: drops script/style/iframe/object/embed, on* attributes,
  javascript:/data: URLs and form actions before a preview is shown), lib/samples.ts, tabs/*.tsx, App.tsx.
  - **Load sample = the exact bytes of sample_content/** (Vite `?raw` imports, so the 60 human seeds hit). New file
    **sample_content/translate_demo.txt** = scripts/compare_modes.py SENTENCES one per line (the DEMO.md sentences);
    tests/test_samples.py keeps the two identical. The Documents tab's Word sample is tests/fixtures/sample_report.docx
    (there is no .docx in sample_content/); its other samples are the .md/.html files of sample_content/.
  - Fonts: the @fontsource Noto packages imported in main.tsx, bundled into web/dist by Vite (there is no
    web/public/fonts/ folder). `grep` of web/dist and web/src for localhost:8000 / googleapis / jsdelivr / gstatic:
    nothing; the only URLs in the bundle are SVG/MathML namespaces, React's error-page text and a workbox comment.
  - Translate: sample picker (each demo sentence or all 9), source auto-detect, target chips, Compare = three POSTs
    (raw, no_glossary, full) shown as three columns per language, optional confidence (full mode only). Protected
    tokens highlighted (React nodes, no innerHTML); amber = fallback_split, red = needs_review; badges for human
    memory / memory / pattern / retried / confidence. Checked: {{customer}} sentence -> raw hi {{ग्राहक}}, glossary off
    keeps the token, LinguaGrid = the human seed.
  - App UI strings: on open, GET /api/bundles/{lang} for all six (0 model calls); grid keys x languages (sticky key
    column, scrolls sideways); English cells editable + "Add key"; "Translate / sync" sends only the English bundle
    (the server uses the saved bundle + hashes). Checked: added `issues.panel_cleaned` -> "1 translated / 19 reused"
    in every language. Click a cell -> PUT /api/bundles/{lang}; checked it stores a human exact AND a human pattern
    entry ("Panels cleaned at [0]."). Phone mock (any language, Arabic RTL) fills {{values}} and picks _one/_other
    itself (i18next would look for Arabic _few/_many); strings are escaped and only bare <b>/<i> are allowed back.
    Export = one JSON file per language.
  - Chat: two panes (technician reads English, owner reads their language), original under every translation.
    Replay plays sample_content/chat_session.json one message at a time through POST /api/chat/translate (no new
    endpoint): owner from=auto to=en; technician from=en to=the owner's last detected language. Checked: detected
    ml, ml, hi, sw; replies follow.
  - Templates: list (localized languages shown), "Load sample" = weekly report with its example values; Fill form
    (numbers sent as numbers, "1,25,000" accepted); preview re-renders on every change (16-25 ms, no model call);
    Arabic-Indic digits toggle; Markdown via lib/markdown.ts, HTML/form via the sanitizer; docx -> download. Checked:
    ml quote ₹96,600 / ₹28,400 / ₹1,25,000 in a bordered table; Arabic report right-to-left; a customer name
    `Meera <b>Nair</b> & Co` shows as literal text; the form's submit button does not reload the page;
    "Localize" on the form: 0.4 s, all 14 sentences from memory in all 5 languages.
  - Documents: 4 sample buttons + file picker, source/targets, upload, poll every second, per-language status +
    summary + download link; before/after preview: HTML/Markdown rendered (source from the file, result fetched from
    download_url), Word as paragraph lines. Checked: weekly_report.md -> ml + ar (19/21 from memory), sample_report.docx
    -> ml + ar.
  - Glossary & Memory: rule table with filter, add / edit / remove (two-step "Remove -> Delete", no browser dialog),
    list always re-read from the response (ids are row numbers); TM search (text, from, to), "Load sample" =
    "Mark as resolved" (seeded in all five), click an exact entry -> PUT /api/tm ("Save as human"); pattern entries are
    read-only.
  - Header: green OFFLINE badge, engine name from /api/health, model status, glossary version, model_calls (polled
    every 5 s). Checked: after a restart, opening App UI strings + Templates and rendering left model_calls at 0.
    Plain-English errors only (FastAPI's detail; 409 render -> "not localized yet: press Localize"; network failure
    -> "Cannot reach the LinguaGrid server").
  - Tested in Chrome against a COPY of data/linguagrid.db on port 8001 (so no test edit touched the reviewed data):
    every tab, no console errors, every request same-origin; 375 px wide (iframe) - tabs scroll sideways, controls
    wrap. `npm run build` passes (tsc + vite); oxlint: 6 warnings left (fast-refresh hints, setState in effects).
  - **Gotcha found while testing:** a glossary save from the UI rewrites data/glossary.csv (live file, also when the
    server runs on a copied database). `git checkout data/glossary.csv` on this laptop writes CRLF (core.autocrlf=true),
    which changes glossary_version (945873c5aa instead of e2534729af) and so invalidates the whole machine TM. Convert
    the file back to LF after a checkout. **Fixed:** .gitattributes now has `data/*.csv text eol=lf` (checked: delete +
    `git checkout` of data/glossary.csv gives LF and e2534729af).
- P6 (2026-12-05): offline proof, phone view /m, service-worker update fix, build stamp.
  - **scripts/offline_check.py**: installs a network guard BEFORE importing engine/server (socket.create_connection,
    socket.socket.connect/connect_ex, socket.getaddrinfo refuse every non-loopback host and RECORD the attempt, so a
    library that swallows the error still fails the check; a self-test proves example.com is refused). Then the real
    server (model load + warm-up) on a SQLite-backup copy of data/linguagrid.db through TestClient: health; translate
    raw / no_glossary / full (en -> 5); full + confidence; field_app sync (sw forced to re-translate 19 keys); chat
    replay with auto-detect (ml, ml, hi, sw); render 3 templates x ml/ar/hi (0 model calls); HTML + DOCX document
    jobs; /docs; / and /m. Plus two static checks of web/dist: (a) **no external http(s) URL** - only the www.w3.org
    XML namespace names and two text-only strings are allowed, each printed with its reason:
    `https://react.dev/errors/` (React's production error-message link, never fetched) and
    `https://bit.ly/wb-precache` (Workbox error text in sw.js, never fetched); protocol-relative src/href/url("//")
    also fail; (b) every .woff2 in web/dist/assets is in the precache list of sw.js (44/44). Result: **16/16 passed,
    0 blocked network attempts** (evidence/offline_check.txt). Nothing needed fixing: no runtime download, CDN,
    font or telemetry call was found (FastAPI telemetry was already off, /docs already local).
  - **Phone view /m** (web/src/phone/PhoneApp.tsx; main.tsx picks it by path, no router): six big language buttons
    (choice remembered), the field-app phone mock (now shared: components/PhoneMock.tsx, also used by the App UI
    strings tab), "Reports & forms" = the three templates rendered with their example values, "Refresh from laptop".
    On load it shows the localStorage copy at once, then fetches every saved bundle (GET /api/bundles/{lang}) and every
    localized template rendered for every language (POST render without values = example values; no model call),
    with an 8 s timeout, and saves it (key `linguagrid.phone.v1`, ~21 KB). Word templates are left out on the phone.
    Status line: green "Live from laptop · saved <time>" or amber "Laptop not reachable · saved copy from <time>";
    "✓ Ready offline (reload works)" once the service worker is active, or "reload needs the laptop" where there is
    no service worker (hotspot LAN IP = not a secure context). Template rendering on the phone shows the example
    values only (the Babel formatting lives on the server; live "Fill" stays a laptop feature).
  - **Service worker / PWA** (web/vite.config.ts, web/src/lib/pwa.ts): **measured on the S24: vite-plugin-pwa 2.0.0's
    generated sw.js did NOT call skipWaiting** (only a SKIP_WAITING message listener), so after a rebuild the new
    worker sat "waiting" and the phone kept showing the old build even after reloads - that was the stale screen.
    Now `workbox.skipWaiting` + `clientsClaim` are set explicitly, registerSW({ immediate: true }) comes from
    `virtual:pwa-register` (injectRegister false, no registerSW.js), and a `controllerchange` listener reloads every
    open tab once (registerSW alone reloaded only the tab that found the update; a second tab stayed old - also
    measured). Verified on the S24: rebuild, reload ONE tab -> both tabs show the new stamp. globPatterns list
    `**/*.woff2` explicitly (the .woff copies are no longer precached: every current browser uses woff2);
    navigateFallback index.html, denylist /api /docs /openapi.json /static/; cleanupOutdatedCaches. Manifest: PNG
    icons 192/512 (+ maskable) so Chrome offers "Install LinguaGrid" (seen on the S24), scope /, start_url /m.
  - **Server cache headers** (web_ui in server/app.py): index.html (also for /m), sw.js, workbox-*.js and
    manifest.webmanifest -> `Cache-Control: no-cache`; assets/* (hashed names) -> `max-age=31536000, immutable`;
    explicit content types for .webmanifest / .js / .woff2 (Windows' registry can lack them). Test:
    test_ui_cache_headers_let_a_new_build_replace_the_old_one.
  - Build stamp `__BUILD_ID__` (vite `define`: local build time + `git rev-parse --short HEAD`) in the footer of / and
    /m. Polish: components/ErrorBoundary.tsx wraps both pages (a crash shows "Something went wrong... Reload", details
    only in the console). Warm-up at startup, timed spinners, empty states and plain-English errors already existed.
  - Phone (S24 over USB, Chrome): evidence/phone.png = /m in Malayalam with "Live from laptop" + "✓ Ready offline".
    Arabic: right-to-left, Arabic dates, ₹53,884.50. Tip for testing without touching the phone: `adb forward tcp:9222
    localabstract:chrome_devtools_remote` exposes Chrome DevTools; reload/evaluate only the localhost:8000 tabs.
  - **Unplug test passed (user, on the S24):** USB cable pulled, Chrome pull-to-reload of /m: the page loaded
    from the service worker (no dinosaur), status turned amber "Laptop not reachable · saved copy", Arabic
    flipped right-to-left, Malayalam and Tamil drew in the Noto fonts (no boxes), the Malayalam maintenance quote
    showed ₹1,25,000, footer still "Build 2026-12-05 21:17". After re-plugging, `adb reverse` must be run again.
  - **Arabic bidi fix (after P6, user's request):** the weekly-report heading showed "Kakkanad Rooftop, —" / "Kochi"
    on the S24. Now every filled-in value in a RIGHT-TO-LEFT render is a bidi isolate (engine/templates.py
    `isolate_values`): HTML text -> `<bdi>value</bdi>` (value HTML-escaped first); a value inside a tag (attribute,
    comment) or a text-only element (<title>, <textarea>, <option>, <script>, <style>) and every Markdown value ->
    FSI U+2068 ... PDI U+2069 (no tag ever lands in an attribute). Left-to-right languages and docx are unchanged.
    The web side: lib/markdown.ts turns FSI...PDI into <bdi>; the phone mock (App UI preview and /m) wraps its
    example values in <bdi> for Arabic; CSS `bdi { display: inline-block; max-width: 100% }` keeps a value in one
    piece (the comma glitch was a line wrap INSIDE the site name - isolation alone renders the same order), and /m
    report headings are a bit smaller (h1 1.3rem) so "— Kakkanad Rooftop, Kochi" fits. Checked on the S24:
    evidence/phone_ar_heading.png ("تقرير صحة الشمس الأسبوعي —" / "Kakkanad Rooftop, Kochi"). Tests:
    test_arabic_weekly_report_isolates_the_site_name_in_the_heading, test_arabic_html_values_use_bdi_in_text_and_marks_in_attributes.
  - Known, not fixed: HEAD requests to UI
    paths answer 405 (route is GET only; browsers never send HEAD for these).

- P8 (2026-12-05): docs for the judges. No code changed.
  - README.md rewritten (was the starter-kit text): pitch, 5-command setup, **first-run prep on a fresh clone**
    (data/*.db is git-ignored: App UI strings "Load sample" + "Translate / sync", Templates "Localize into all
    languages" x3, before opening /m on the phone), demo commands, Mermaid architecture, pipeline table with the three
    modes, reused components with licences (read from package metadata; incl. the vendored Swagger UI, Apache-2.0),
    what we built, limitations, roadmap.
  - docs/HOW_IT_WORKS.md: the playbook's "Judges' explainer" draft corrected to what was built - phone over USB or
    hotspot (offline reload only over USB), language detection = script + Swahili stop-words (fastText only a
    tie-break), 43 glossary rules (21 dnt / 20 rewrite / 2 replace; dnt rules are brands/units/IDs, not measured
    failures), pattern memory, raw NLLB drops {{customer}} in ml/ta/ar (not "a Hindi word" everywhere), 0.15 s per
    sentence batched (not "about a second"), 85/85 qualified (17 tokens x 5 languages, 82 before the retry),
    offline_check 16/16, 221 tests. Not built, said plainly: Expo app (P7), phone-side filling (phone shows example
    values; no Word templates on the phone), native review of Arabic and Swahili (incl. the inverter rule), NLLB is
    CC-BY-NC.
  - DEMO.md synced with the real UI labels ("Sample sentence" + "Load sample", "Compare (Raw · Glossary off ·
    LinguaGrid)", "Translate / sync", "Add key", "Load sample · replay", "Localize into all languages", "Arabic-Indic
    digits (٠-٩)"). Fixed: a cell edit goes through PUT /api/bundles/{lang}; ₹1,25,000 is the maintenance-quote total
    (not the weekly report); the LinguaGrid column DOES use memory (only Glossary off never does); raw {{customer}}
    per language taken from evidence/compare_modes.txt [5].
  - (Corrected in the wrap-up below: the old compare_modes.txt only had a stale HEADER; its rows were current.)
- Wrap-up after P8 (2026-12-05):
  - evidence/compare_modes.txt regenerated with the current pipeline (glossary e2534729af, 43 rules, 60 seed rows;
    the script always uses a temporary TM, never data/linguagrid.db). The P2-era file is kept as
    evidence/compare_modes_p2.txt. Result: **only the header line differs** - every raw / no_glossary / full row is
    byte-identical, so the DEMO.md and explainer quotes still hold.
  - **scripts/prepare_demo.py** (new): makes a fresh clone demo-ready straight through engine/ with no server -
    `TranslationMemory.import_csv` (insert-only), `i18n_json.localize_json` for field_app into the five targets
    (incremental: hash-matched keys and human cell edits are reused), `seed_samples` + `TemplateStore.localize` only
    for languages a template is missing. The model is loaded lazily (LazyBackend), so a run with nothing to do never
    loads it. Source for the bundle: the saved English bundle if there is one, else the sample file (`--from-sample`
    forces the file). Real-model run on an empty temp database: 60 seeds, 19 keys x 5 languages, 3 templates x 5
    languages, 0 issues, 23 model calls, 28 s; second run 0.8 s, 0 model calls, everything reused; data/linguagrid.db
    untouched (same size and time). tests/test_prepare_demo.py (3 fast tests, fake model, temp database): fresh DB
    becomes demo-ready; a second run keeps a cell edit, a UI correction of a seeded sentence, a key added in the UI
    and the template versions, with 0 model calls; `--from-sample` drops a UI-only key. README.md and DEMO.md point to it.
  - The background server on port 8000 was stopped at the end of the session (start it again with run.bat).

## Measurements worth quoting (fill in from tests)
- Seconds per sentence on this laptop (raw NLLB, CTranslate2 int8, beam 2, batches of 4, 5 target languages):
  intra_threads 4 = **0.24-0.25 s** (best) · 3 = 0.27 · 5 = 0.29 · 8 = 0.31-0.52 · 10 = 0.45 · 14 = 0.49.
  More threads are slower because they land on the 125H's E-cores, so use intra_threads=4.
  Single sentence, unbatched: ~0.5 s. Model load: 0.8 s.
- Token survival with the full pipeline (scripts/measure_p1.py, evidence/p1_pipeline_measure.txt; the 10 probe
  sentences of evidence/probe_markers.py with real tokens, 17 tokens per language, mode=no_glossary):

  | lang | [N] primary only | after retry ladder | ZZ retry used | split | needs_review | s/sentence (batched) |
  |---|---|---|---|---|---|---|
  | hi | 16/17 | 17/17 | 1 ("You saved ₹1,250…") | 0 | 0 | 0.12 |
  | ml | 16/17 | 17/17 | 1 ("Call {{support_phone}}…E-21") | 0 | 0 | 0.16 |
  | ta | 16/17 | 17/17 | 1 ("You saved ₹1,250…") | 0 | 0 | 0.14 |
  | ar | 17/17 | 17/17 | 0 | 0 | 0 | 0.16 |
  | sw | 17/17 | 17/17 | 0 | 0 | 0 | 0.19 |
  | all | **82/85** (same as evidence) | **85/85** | 3 | 0 | 0 | **0.15** |

  The ZZNZZ retry failed over on exactly the three segments evidence/retry_ladder_output.txt predicted and rescued
  all three, so the split fallback was never needed. Times include masking, validation and the retries.
- Raw vs full on "Hello {{customer}}, SolYield … %s.": raw loses `{{customer}}` in all 5 languages
  ({{ग्राहक}}, {{ഉപഭോക്താവ്}}, {{வாடிக்கையாளர்}}, {{عميل}}, {{mteja}}); full keeps it in all 5.
- Reverse direction (full mode, sentence-split): ml "My solar panel's running low today. What's the matter?",
  ml "Display shows E-21.", hi "Thank you, do I have to pay anything?", sw "Thank you very much. Do the panels need
  cleaning too?". Detection on the chat sample: ml, ml, hi, sw (Swahili via stop-words); technicians all en.
- Tests passing (wrap-up): 224 collected; 190 fast tests `-m "not slow"` passed (~31 s, +3 test_prepare_demo.py). The 34
  slow tests are unchanged and passed in the P8 full run.
- Tests passing (P8, re-run): 221 passed in 3 min 34 s.
- Tests passing (P6 + Arabic bidi fix): 221 passed - `pytest` ~3.5 min; 187 fast tests `-m "not slow"`.
- Tests passing (P5b): 184 fast tests `-m "not slow"` (~16 s; +1 tests/test_samples.py).
- Tests passing (P5a): 217 passed - `pytest` ~1.5 min; 183 fast tests `-m "not slow"` (~16 s).
- Tests passing (P4): 184 passed, 0 xfail — `pytest` ~2 min; 151 fast tests without the model: `-m "not slow"` (~6 s).
  P4: rendering the weekly report in all 6 languages takes < 0.1 s after one localize (real model: ~40 s for the
  five languages on an empty TM; the quote and the form ~8 s each).
  The P3 real-model tests (tests/test_formats.py, slow) take ~60 s: field_app in 5 languages + resync, chat
  replay, both HTML samples + the weekly report in ml and ar, the DOCX fixture in ml and ar.

## Agent / quota log
| Time | Agent | Phase | Note |
|---|---|---|---|
| 2026-12-05 | Claude Code (Opus 5.5) | wrap-up | compare_modes refreshed (rows unchanged), scripts/prepare_demo.py + 3 tests; 190 fast pass; server stopped |
| 2026-12-05 | Claude Code (Opus 5.5) | P8 | README, docs/HOW_IT_WORKS.md, DEMO.md synced with the UI; 221 pass; P7 not built |
| 2026-12-05 | Claude Code (Opus 5.5) | P6 | offline_check 16/16, /m phone view + cache, SW update fix (measured on S24), build stamp; 219 pass |
| 2026-12-05 13:05 | Claude Code (Opus 5.5) | P0 | setup done and tested; Expo scaffold next |
| 2026-12-05 13:15 | Claude Code (Opus 5.5) | P0 | Expo scaffold done; P0 complete (Wi-Fi path waits on manual steps) |
| 2026-12-05 | Claude Code (Opus 5.5) | P1 | engine core done; 51 tests pass + 1 xfail (glossary, P2); next P2 |
| 2026-12-05 | Claude Code (Opus 5.5) | P2 | glossary + confidence + seed TM + compare script; 82 tests pass; waiting for native review |
| 2026-12-05 | Claude Code (Opus 5.5) | P2 | native review applied (hi danda, ml chillu, string IDs, 19 seed lines); 104 tests pass; next P3 |
| 2026-12-05 | Claude Code (Opus 5.5) | P2 | string IDs ar/sw only, ta கம்பி->ஸ்ட்ரிங், +ar 6 / sw 5 seeds; ml [1]-[2] restored; 105 tests pass |
| 2026-12-05 | Claude Code (Opus 5.5) | P3 | formats + bundles; ⁇/quote/symbol/unit fixes; DC/AC dnt; 144 tests pass; next P4 |
| 2026-12-05 | Claude Code (Opus 5.5) | P3 | review fixes: Word run grouping, bCs/iCs twins, unbalanced-tag split, whole-text human lookup; 149 pass |
| 2026-12-05 | Claude Code (Opus 5.5) | P5b | web UI, 6 tabs, tested in Chrome on a DB copy; CLAUDE.md API synced; next P6 |
| 2026-12-05 | Claude Code (Opus 5.5) | P5a | API + 32 TestClient tests; insert-only seed; human pattern entries; offline /docs; 217 pass; next P5b |
| 2026-12-05 | Claude Code (Opus 5.5) | P4 | template review 2: 10 ml seeds, noun-only quote rules, solar system rule; 184 pass |
| 2026-12-05 | Claude Code (Opus 5.5) | P4 | template review: 5 ml seeds, glossary quote -> price quotation; 183 pass |
| 2026-12-05 | Claude Code (Opus 5.5) | P4 | ml review round 2 (24 seed rows, ZWNJ rule, TM key + post-fix version); templates + locale_fmt; 182 pass; next P5a |

### 13 Dec 15:40 - final checks + numbers
- All suites green (554 fast, 96 slow, verify_offline, ui_smoke 47/47); benchmark = median of 3 runs, paragraph case.
- Docs updated to the final numbers (README, SUBMISSION, DEMO, cram sheet, CLAUDE.md); AI-voice disclosure added.
- Next: final freeze (zip, verify in C:\hack\verify_final, tag), then the demo video outside the repo.
