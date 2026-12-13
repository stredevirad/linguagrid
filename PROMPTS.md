# Phase prompts (paste one per session; `/clear` between phases)

Every phase ends the same way: tests pass, app runs, PROGRESS.md updated, commit, push. That is what makes a
handover to another agent safe. Any agent can also be told simply: "Do phase PN exactly as written in PROMPTS.md."

---------------------------------------------------------------------------------------------------------------------
## P0 — Setup (tonight, while online)

```text
Read CLAUDE.md, OFFICIAL_RULES.md and PROGRESS.md. Do phase P0 only. We are on native Windows 11 (PowerShell),
Python 3.11 (`py -3.11`), Node 20. The goal of P0 is that NOTHING needs to be downloaded tomorrow.

1. Python: create .venv and a pinned requirements.txt: ctranslate2, sentencepiece, fasttext-wheel, pysbd,
   indic-nlp-library, fastapi, uvicorn[standard], python-multipart, python-docx, babel, sacrebleu, beautifulsoup4,
   pytest, httpx. Install. fasttext's model.predict() crashes on NumPy 2; we will call model.f.predict() instead
   (see CLAUDE.md "Language detection"), so no NumPy pin is needed. If fasttext-wheel does not install within 5
   minutes, drop it and note in PROGRESS.md that detect.py must use the Swahili stop-word heuristic. Do NOT install
   Lingua (no Malayalam).
2. scripts/setup_models.py: download the NLLB zip and lid.176.ftz from the URLs in CLAUDE.md with a progress bar,
   verify the NLLB sha256, unzip to models/, skip anything already present. Run it.
3. Web scaffold (so npm works offline tomorrow): `npm create vite@latest web -- --template react-ts`, then install
   and pin: tailwindcss (+ its Vite plugin), vite-plugin-pwa, react-router-dom, i18next, react-i18next, and
   @fontsource/noto-sans, @fontsource/noto-sans-devanagari, @fontsource/noto-sans-malayalam,
   @fontsource/noto-sans-tamil, @fontsource/noto-sans-arabic. Import the fonts in main.tsx and make a placeholder page
   that renders "നമസ്കാരം · नमस्ते · வணக்கம் · مرحبا · Habari" in those fonts. `npm run build` must succeed.
4. Ask me whether to scaffold the stretch Expo app now. If yes: `npx create-expo-app@latest mobile --template
   blank-typescript`, then `npx expo install i18next react-i18next @react-native-async-storage/async-storage`.
5. Minimal server/app.py: GET /api/health and static serving of web/dist; run.bat and run.sh start uvicorn on
   0.0.0.0:8000 and print the laptop's LAN IPs and the URLs to open on a phone.
6. scripts/smoke_translate.py "text": loads the model with CTranslate2 (CPU, int8, intra_threads tuned for 14 cores),
   prints the translation into hi, ml, ta, ar, sw with timings. Run it on:
   Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.
7. Add README "Setup" and "Credits" sections (DesktopTranslator MIT, NLLB CC-BY-NC 4.0, fastText lid.176 CC-BY-SA 3.0).
8. Print a short checklist for ME to do by hand and tell me when to do it: S24 hotspot with mobile data off; laptop
   joins; set that Wi-Fi network's profile to Private in Windows Settings; allow Python through the firewall on
   Private networks; open http://<laptop-ip>:8000/api/health on the phone; then enable USB debugging on the S24,
   run `adb devices` and `adb reverse tcp:8000 tcp:8000`, and open http://localhost:8000/api/health on the phone.
   If adb is not installed, install Android platform-tools (ask me first).
9. Update PROGRESS.md (how to run, what works, next step), git add -A, commit "P0 setup", push.
Ask me before installing anything system-wide.
```

---------------------------------------------------------------------------------------------------------------------
## P1 — Engine core (tonight)

```text
Read CLAUDE.md and PROGRESS.md. Do phase P1 only: the engine/ package, no web code.

Build backends/base.py, backends/nllb_ct2.py (load once, batch, beam 2, max_decoding_length 256, warm-up call),
langs.py, detect.py, segment.py, protect.py, postfix.py, validate.py, tm.py and pipeline.py exactly as described in
CLAUDE.md "Pipeline", "Language detection" and "Known model behaviour":
- localize_batch(texts, src, tgt, mode="full"|"no_glossary"|"raw") returning per segment
  {text, issues, from_memory, fallback_split, needs_review, protected_tokens}.
- protect.py: [N] markers as primary, ZZNZZ as the alternate, numeral normalisation (०-९ ٠-٩ ൦-൯ ௦-௯) inside markers.
- The step-6 retry ladder in that exact order: ZZNZZ retry, then split-around-token as last resort (flag
  fallback_split), then needs_review. Never silently drop a token.
- tm.py: SQLite at data/linguagrid.db with an exact tier and a pattern tier keyed as in CLAUDE.md; human entries win;
  raw and no_glossary modes never read or write it. Until P2, glossary_version is the constant "none".
For CTranslate2 + SentencePiece loading, NLLB language prefixes, fastText (model.f.predict) and Indic sentence
splitting, adapt code from https://github.com/ymoslem/DesktopTranslator (engine.py, utils/paragraph_splitter.py;
MIT) and credit it in comments.

Tests (tests/test_pipeline.py; mark real-model tests "slow"): every item in "Known model behaviour"; the three
sentences that failed with [N] in evidence/probe_retry_ladder.py must come back with all tokens in full mode;
"Generated 412.5 kWh today" then "Generated 518.2 kWh today" -> the second is served from the pattern tier with no
model call; raw mode returns the model's untouched output; detect.py on the four owner messages in
sample_content/chat_session.json returns ml, ml, hi, sw.
Paste a short results table for all five languages into PROGRESS.md "Measurements". Commit "P1 engine core", push.
```

---------------------------------------------------------------------------------------------------------------------
## P2 — Glossary, confidence, seed TM + native review (tonight)

```text
Read CLAUDE.md and PROGRESS.md. Do phase P2 only.
1. engine/glossary.py: load data/glossary.csv (copy from the repo root if missing) with the columns and match types in
   CLAUDE.md "Glossary"; longest rewrite first; word_cs for acronyms; regex rules compiled once; replace rules only for
   their languages and only when `condition` appears in the English source. glossary_version = short hash of the
   file, now used in the TM keys. Wire into steps 2, 3 and 5 of the pipeline.
2. data/seed_tm.csv (copy from the root if missing) loads at startup as source='human' entries.
3. engine/quality.py: optional back-translation to English + chrF (sacrebleu) -> confidence 0-100; segments with
   needs_review get 0.
4. scripts/compare_modes.py: for the sentences in evidence/probe_jargon.py plus the {{customer}} sentence, print a
   table per language with three columns: raw / no_glossary / full. Save to evidence/compare_modes.txt.
5. Tests: unit tests for every rule type without the model; with the model, full mode must not contain the
   crop/botanical words seen in evidence/jargon_output.txt, and "report generation" must NOT be rewritten.
6. STOP and tell me: "Review time." Show me the Malayalam, Hindi and Tamil rows of compare_modes.txt. I will
   correct bad lines; write my corrections into data/seed_tm.csv (and glossary.csv if I give a term rule), rerun
   compare_modes.py, and show me the diff.
Update PROGRESS.md, commit "P2 glossary + review", push.
```

---------------------------------------------------------------------------------------------------------------------
## R1 — Re-plan once the official rules are out (first thing on the day)

```text
I pasted the organisers' official problem statement and evaluation criteria into OFFICIAL_RULES.md. Read it, then
CLAUDE.md, PROGRESS.md and DEMO.md. Do not write code yet. Tell me in a short list: (a) anything in our plan that
breaks their rules (tech stack, offline, submission format), (b) any requirement we do not cover yet, (c) how to change
phases P3-P8 and DEMO.md to score highest on their criteria within about 10 hours. When I say go, update CLAUDE.md,
PROGRESS.md, PROMPTS.md and DEMO.md together so they stay consistent.
```

---------------------------------------------------------------------------------------------------------------------
## P3 — Formats + bundles

```text
Read CLAUDE.md and PROGRESS.md. Do phase P3 only: engine/formats/ (text, i18n_json, chat, html_md, docx) and
engine/bundles.py. Each adapter extracts segments, calls pipeline.localize_batch once per language, and rebuilds the
original structure.
- i18n_json: nested keys kept; only string values translated; plural keys (_one/_other) kept; {{placeholders}}
  protected. Incremental sync: given existing_targets[lang], keep every existing translation whose English source did
  not change (track source hashes in bundles.py), translate only new or changed keys, drop deleted keys; report
  translated_keys and reused_keys. Save each result as the latest bundle (bundle_name, lang) in SQLite; editing one key
  updates the bundle and writes a human TM entry. Test with sample_content/field_app.en.json (add a key, change a key,
  delete a key).
- chat: [{role, text}] -> detect each message's language (detect.py), translate to the other side's language, keep
  the original. Test with sample_content/chat_session.json.
- html_md: HTML via BeautifulSoup: text nodes plus alt/title/placeholder only; never tags, other attributes, code,
  script, style; dir="rtl" and lang on the root for Arabic. Markdown: headings, bold, lists, tables and {{variables}}
  kept. Test with sample_content/*.html and weekly_report.template.md.
- docx: python-docx paragraphs and table cells; runs with different formatting translated as groups, else whole
  paragraph into the first run; RTL for Arabic. Build tests/fixtures/sample_report.docx and round-trip it.
Tests for every adapter. Update PROGRESS.md, commit "P3 formats", push.
```

---------------------------------------------------------------------------------------------------------------------
## P4 — Templates + local formatting

```text
Read CLAUDE.md and PROGRESS.md. Do phase P4 only.
1. engine/templates.py: template = name, kind (markdown/html/docx/form), source language, body with {{variables}},
   variables with types (text, number, money, date, kwh, percent); stored in SQLite. localize(id) translates the body
   once into all targets through the right format adapter (variables protected) and stores each version.
   render(id, lang, values) fills variables with no model call.
2. engine/locale_fmt.py (Babel): en_IN, hi_IN, ml_IN, ta_IN with lakh/crore grouping and ₹; ar (RTL; setting for
   Arabic-Indic vs Latin digits); sw_KE with KSh; long local dates; kWh and % keep their unit.
3. Seed three templates from sample_content (weekly report markdown, maintenance quote html, service request form
   html) with realistic values for a site in Kochi.
4. Tests: render the weekly report in all 6 languages in under 1 s total after localization; ₹1,25,000 grouping in
   en_IN; Arabic output has dir=rtl.
Update PROGRESS.md, commit "P4 templates", push.
```

---------------------------------------------------------------------------------------------------------------------
## P5a — API

```text
Read CLAUDE.md and PROGRESS.md. Do phase P5a only: server/app.py implementing EXACTLY the endpoints, fields and modes
in CLAUDE.md "API" on top of the engine (no translation logic in the server). Load and warm the model at startup; run
translation in a thread pool; in-memory job list for documents; CORS open to the local network. /api/health reports
offline: true (the engine has no outbound HTTP client; P6 adds a script that proves it).
TestClient tests for every endpoint, including: mode=raw vs full on the {{customer}} sentence; PUT /api/tm then the
same sentence returns the human text; POST /api/localize/json then GET /api/bundles/ml after restarting the app
returns the saved bundle; existing_targets only re-translates changed keys.
Update PROGRESS.md, commit "P5a API", push.
```

---------------------------------------------------------------------------------------------------------------------
## P5b — Web UI

```text
Read CLAUDE.md and PROGRESS.md. Do phase P5b only: the React app in web/ (already scaffolded in P0 with Tailwind,
fonts, PWA plugin and i18next — do not install new packages unless unavoidable, and ask first).
Build the tabs in CLAUDE.md "Web UI" in this order, finishing and testing each before the next: Translate (with the
Compare switch: raw / no_glossary / full columns), App UI strings (grid, inline edit -> PUT /api/bundles/{lang}, which also writes the human TM entry,
incremental re-sync, phone preview with Arabic RTL, export), Chat (replay button), Templates, Documents,
Glossary & Memory (TM edits -> PUT /api/tm).
Design: calm white background, one solar-amber accent, large readable type, works at 360-412 px wide. Green OFFLINE
badge in the header. Protected tokens highlighted; amber for fallback_split; red for needs_review. Every tab has
"Load sample" so the demo never needs typing.
run.bat/run.sh build the UI if web/dist is missing, then start the server. Test every tab in a browser.
Update PROGRESS.md, commit "P5b web UI", push.
```

---------------------------------------------------------------------------------------------------------------------
## P6 — Offline proof, phone view, polish

```text
Read CLAUDE.md (especially "Phone") and PROGRESS.md. Do phase P6 only.
1. scripts/offline_check.py: run the full demo flow (translate all three modes, app JSON, chat, template render,
   HTML) with networking blocked inside the process (patch socket.create_connection to refuse any non-localhost host)
   and print a pass/fail table. Fix anything that reaches the internet (fonts, CDNs, runtime downloads, telemetry).
2. Phone view at /m: mobile-first page with the field-app mock (language switcher incl. Arabic RTL) and template
   rendering. On first load it fetches every language's bundle and every localized template and stores them in
   localStorage; afterwards it works from that cache when the server is unreachable. Configure vite-plugin-pwa so the
   app shell (/m, JS, CSS, fonts) is precached by a service worker and installable.
   Note: the service worker only runs on a secure context, so the offline-reload demo uses USB:
   `adb reverse tcp:8000 tcp:8000` and http://localhost:8000/m on the phone. Over the hotspot (LAN IP) localStorage
   still works but reloads need the laptop.
3. If the S24 is connected (`adb devices`), run adb reverse, open the URL with
   `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m` (Chrome, not
   the S24 default Samsung Internet), and save a screenshot with
   `adb exec-out screencap -p > evidence/phone.png`. Then tell me to unplug the cable and reload, and confirm with me
   that it still works.
4. Speed and polish: warm-up at startup, spinners with timings on long jobs, empty states, plain-English errors, no
   stack traces in the UI.
Update PROGRESS.md, commit "P6 offline + phone", push.
```

---------------------------------------------------------------------------------------------------------------------
## P7 — (stretch) Expo React Native app

```text
Read CLAUDE.md and PROGRESS.md. Do phase P7 only; stop and tell me if it takes more than 90 minutes.
In mobile/ (scaffolded in P0), build a small "Solar Field Assistant" Expo app that runs in Expo Go on my S24 — no
native modules, no dev build: dashboard card (today's energy output, open service requests), one issue screen,
settings with a language picker (en/hi/ml/ta/ar/sw) and an editable server URL (default http://localhost:8000 for
adb reverse; the LAN IP also works). On language change it fetches GET /api/bundles/{lang}?name=field_app, caches it
in AsyncStorage so it keeps working without the laptop, and renders with i18next; Arabic switches to RTL layout.
Start with `npx expo start --offline` and tell me exactly how to open it on the phone.
Update PROGRESS.md, commit "P7 expo app", push.
```

---------------------------------------------------------------------------------------------------------------------
## P8 — Docs and the judges' explainer

```text
Read CLAUDE.md, PROGRESS.md, DEMO.md and the code. Do phase P8 only, writing for a non-technical judge.
1. README.md: one-paragraph pitch, setup in 5 commands, how to run the demo, a Mermaid architecture diagram, the
   pipeline with its three modes, what is reused (with licences) and what we built, limitations, roadmap
   (commercial-licence backend; on-device inference on Android).
2. docs/HOW_IT_WORKS.md: start from the draft I paste below; correct every claim to match what we built; fill in
   the real numbers from PROGRESS.md "Measurements"; remove anything we did not build; keep it short and jargon-free.
3. DEMO.md: update every step to match the real UI (button names, sample names), and remove steps for features we cut.
Commit "P8 docs", push.

<paste the Judges' explainer tab here>
```

---------------------------------------------------------------------------------------------------------------------
## H0 — Claude is at ~90% of the weekly quota: write the handover (run IN CLAUDE, before switching)

```text
I'm about to switch to another coding agent because my quota is nearly gone. Stop feature work now.
1. If you are mid-change: finish it only if that takes one small step; otherwise revert the half-done part.
2. Run the tests and start the app once. Commit and push everything that works.
3. Overwrite HANDOFF.md with, in this order: the time; the phase in progress and exactly which items of its prompt
   are done / not done; what works (with the commands to prove it); what is broken or flaky (with the error text);
   decisions you made that are not in CLAUDE.md and why; files the next agent must not rewrite; the next three
   concrete steps. Keep it under 60 lines.
4. Add a row to the "Agent / quota log" table in PROGRESS.md. Commit "handoff", push. Reply with only "Handoff
   written" and the commit hash.
```

---------------------------------------------------------------------------------------------------------------------
## H1 — Gemini 4 Hydrogen takes over (run IN GEMINI CLI)

Start it from the project folder with `gemini`, sign in with the Jio AI Pro Google account, and choose
Gemini 4 Hydrogen from `/model` (pick whatever coding model the menu offers if the name differs).

```text
You are taking over a hackathon project from Claude Code, which ran out of quota. The demo is in a few hours, so
reliability beats new ideas.

First, read these files completely: GEMINI.md, CLAUDE.md, HANDOFF.md, PROGRESS.md, PROMPTS.md, DEMO.md,
OFFICIAL_RULES.md. Then run `git status`, `git log --oneline -15`, the test suite, and start the app once.

Rules for you, in addition to CLAUDE.md:
- Do not change the architecture, the API in CLAUDE.md, the pipeline modes (full / no_glossary / raw), the [N] marker
  choice, the retry ladder or the glossary format. They come from measurements in evidence/. If you think one is
  wrong, tell me and wait.
- Do not rewrite or "clean up" files that work. Do not rename things. Do not add dependencies without asking; we are
  offline tomorrow and npm/pip may not work.
- Windows 11, native PowerShell, Python 3.11 in .venv, Node 20. Use run.bat to start.
- One phase at a time. After each: tests pass, app runs, PROGRESS.md updated, commit, push, and add a row to the
  "Agent / quota log".

Before writing any code, reply with: (1) what works, (2) what is broken, (3) the phase and the exact next step from
HANDOFF.md, (4) anything in HANDOFF.md that contradicts the code. Then wait for me to say "go".
```

After it answers and you say go, continue with: `Do phase PN exactly as written in PROMPTS.md.`

---------------------------------------------------------------------------------------------------------------------
## H2 — Back to Claude (if quota resets or you kept some for emergencies)

```text
Gemini worked on this project since your last session. Read CLAUDE.md, HANDOFF.md and PROGRESS.md, run
`git log --oneline -15`, the tests and the app. Review Gemini's commits for bugs, especially anything that could drop
placeholders, call the internet, break the API contract in CLAUDE.md or break the demo in DEMO.md. List problems
before fixing anything.
```

---------------------------------------------------------------------------------------------------------------------
## Emergency prompts (work in either agent)

X1 — stuck on a bug:
```text
Stop adding features. Reproduce this bug with the smallest possible command, find the root cause, fix it with the
smallest change, and add a test that would have caught it. If the fix would take more than 20 minutes, propose a
simpler workaround that keeps the demo working and ask me before choosing. The bug: <paste the error>
```

X2 — two hours before judging:
```text
Feature freeze. Run the full test suite, scripts/offline_check.py and every step of DEMO.md yourself, in order. Fix
only what breaks the demo. Do not refactor, rename or restyle anything. Report a pass/fail table, commit
"pre-demo fixes", push.
```

X3 — explain a file to me (for judge questions):
```text
Explain engine/<file>.py to me as if I am a second-year student who will be questioned by judges. In under 15 lines:
what problem it solves, how it works step by step, one example input and output, and the one question a judge is
most likely to ask about it with a good answer. Do not change any code.
```

## Day-of (13 Dec) — when the submission guidelines arrive

D1 — compare the guidelines to the repo (paste the guidelines first):
```
The organisers just published the submission guidelines. I pasted them at the bottom of OFFICIAL_RULES.md
(section C). Read OFFICIAL_RULES.md, SUBMISSION.md, README.md ("For judges"), MORNING_BRIEF.md and HANDOFF.md.
1. List every requirement in the new guidelines (format, deadline, video, repo visibility, licence file, hardware,
   how judges will run it, evaluation criteria). For each: already met (cite file/test), partly met, or missing.
2. Give me a timed plan for the gaps, most important first (disqualification risks first), with what I must do by
   hand (video, form, phone test) vs what you can do.
3. Do not change code yet. Wait for my OK on the plan.
```

D2 — fix gaps step by step (after the plan is agreed):
```
Do gap #N from the plan. Small steps: change, run `.venv\Scripts\python -m pytest -m "not slow"`, and if the change
touches the engine also `.venv\Scripts\python scripts\verify_offline.py`. Update SUBMISSION.md's compliance matrix,
commit with "day: <gap>", push, update HANDOFF.md. Then stop and tell me what changed.
```

D3 — final freeze (60 minutes before the deadline):
```
Freeze. Run: the fast tests, verify_offline.py, eval/run_eval.py only if the engine changed since the last report,
prepare_demo.py, export_phone_pack.py. Check README "For judges" and SUBMISSION.md match reality (numbers, file
names, commands). Make sure nothing in the repo is CC-BY-NC/GPL (THIRD_PARTY_LICENSES.md) and that the playbook PDF
and any personal files are NOT committed. Commit "final", push, and print the exact submission checklist.
```
