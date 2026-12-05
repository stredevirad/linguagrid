# PROGRESS — read this first, update it at the end of every phase

Status legend: [ ] not started · [~] in progress · [x] done and tested

## Phases (prompts in PROMPTS.md)
- [x] P0 Setup (tonight, online): Python venv + pip, model + lid downloads, web/ scaffold with ALL npm packages
      (incl. @fontsource Noto fonts, vite-plugin-pwa, i18next), optional mobile/ Expo scaffold, run.bat/run.sh,
      smoke test, hotspot "Private" profile + phone reaches /api/health, adb reverse check
- [ ] P1 Engine core: backends, langs, detect, segment, protect ([N] + ZZNZZ retry), postfix, validate,
      tm (exact + pattern), pipeline with modes full / no_glossary / raw + tests
- [ ] P2 Glossary + confidence + seed TM; compare script (raw vs no_glossary vs full); 10-min native review of ml/hi/ta
- [ ] P3 Formats: i18n JSON (+ incremental sync, bundles saved to SQLite), chat, HTML/Markdown, DOCX + tests
- [ ] P4 Templates + locale formatting (Babel)
- [ ] P5a API exactly as in CLAUDE.md + TestClient tests
- [ ] P5b Web UI: 6 tabs incl. Compare switch, inline edit -> PUT /api/tm
- [ ] P6 Offline proof script, phone view /m as PWA with localStorage cache, hotspot + adb reverse demo, polish
- [ ] P7 (stretch) Expo React Native app using /api/bundles/{lang}
- [ ] P8 Docs: README, docs/HOW_IT_WORKS.md (simple judges' explainer), sync DEMO.md with what was built

## How to run (keep this current)
- Start: `run.bat` (PowerShell/cmd) or `./run.sh` (Git Bash). Serves UI + API on http://0.0.0.0:8000 and prints the
  LAN URLs. Builds web/dist first if it is missing. API docs: http://localhost:8000/docs
- Rebuild the UI after changes: `cd web; npm run build`
- Raw model smoke test: `.venv\Scripts\python scripts\smoke_translate.py "text"` (`--bench` compares thread counts)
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
- Wi-Fi/hotspot path NOT tested yet. The laptop's current Wi-Fi ("Airtel_joshua") is Public. The process that listens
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
- Unused scaffold files the user may delete: web/src/App.css, web/src/assets/{hero.png,react.svg,vite.svg},
  web/public/icons.svg, web/README.md.
- Next: P1 engine core.

## Measurements worth quoting (fill in from tests)
- Seconds per sentence on this laptop (raw NLLB, CTranslate2 int8, beam 2, batches of 4, 5 target languages):
  intra_threads 4 = **0.24-0.25 s** (best) · 3 = 0.27 · 5 = 0.29 · 8 = 0.31-0.52 · 10 = 0.45 · 14 = 0.49.
  More threads are slower because they land on the 125H's E-cores, so use intra_threads=4.
  Single sentence, unbatched: ~0.5 s. Model load: 0.8 s.
- Token survival with full pipeline (tests/test_pipeline.py):
- Tests passing:

## Agent / quota log
| Time | Agent | Phase | Note |
|---|---|---|---|
| 2026-12-05 13:05 | Claude Code (Opus 5.5) | P0 | setup done and tested; Expo scaffold next |
| 2026-12-05 13:15 | Claude Code (Opus 5.5) | P0 | Expo scaffold done; P0 complete (Wi-Fi path waits on manual steps) |
