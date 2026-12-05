# PROGRESS — read this first, update it at the end of every phase

Status legend: [ ] not started · [~] in progress · [x] done and tested

## Phases (prompts in PROMPTS.md)
- [ ] P0 Setup (tonight, online): Python venv + pip, model + lid downloads, web/ scaffold with ALL npm packages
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
(fill in)

## What works right now
(fill in)

## Known issues / next step
(fill in)

## Measurements worth quoting (fill in from tests)
- Seconds per sentence on this laptop:
- Token survival with full pipeline (tests/test_pipeline.py):
- Tests passing:

## Agent / quota log
| Time | Agent | Phase | Note |
|---|---|---|---|
