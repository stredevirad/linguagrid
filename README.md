# LinguaGrid: offline translation and localization for solar operations

## For judges

**What it is.** A desktop app that localizes what a solar O&M platform sends to people — app screens, technician ↔
site-owner chat, weekly reports, quotes, service forms, Word / HTML / Markdown files — into **Hindi, Malayalam, Tamil,
Arabic and Swahili** (and back to English), on a laptop CPU with **Wi-Fi off**. Around an open model it adds the
"intelligent" part: placeholder/tag/number protection with a retry ladder, a solar glossary, a translation memory
that learns from human fixes, reusable templates, and a phone page that keeps working after the laptop is unplugged.

**Compliance at a glance** (details and evidence per rule: [SUBMISSION.md](SUBMISSION.md))

| Rule | How LinguaGrid meets it |
|---|---|
| All inference on the local device; works with the network disabled | Model runs in-process on the CPU; `scripts/verify_offline.py` runs the whole demo with the network blocked ([evidence/verify_offline.txt](evidence/verify_offline.txt)) |
| "A local static file server is allowed, but it must not execute AI inference" | The app is a **desktop window** (`LinguaGrid.bat`): the UI calls the engine through pywebview's JS bridge, in-process, **no inference server, no port**. The phone gets **static JSON files** from a stdlib file server that never imports the engine (test: `tests/test_desktop.py`) |
| Models and dependencies permit commercial use + redistribution | **MADLAD-400 3B (Apache-2.0)**; every Python/npm package listed in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md). NLLB-200 (CC-BY-NC) and fastText lid.176 (CC-BY-SA) were removed |
| Improve with glossaries, translation memory, placeholder protection… ; show measurable improvement | No fine-tuning; measured raw model vs pipeline: [evidence/eval_report.md](evidence/eval_report.md) (headline below) |

**Requirements.** Windows 10/11 (Edge WebView2 runtime is preinstalled on Windows 11; older Windows:
https://developer.microsoft.com/microsoft-edge/webview2/). Python 3.11, Node.js 20+ (setup only). **RAM: 16 GB
tested; the app process peaks at ~5.2 GB while loading the model and stays at ~2.9 GB, so 8 GB machines should work
with other apps closed.** Disk: ~3 GB model + ~1 GB Python/npm packages. CPU only, no GPU.

**Setup (once, online) and run (offline):**

```powershell
setup.bat                       # venv + pinned packages + web build + model (2.97 GB, sha256-checked) + demo data + offline check
                                # no internet for the model? setup.bat --offline-models D:\madlad400-3b-mt-ct2-int8
LinguaGrid.bat                  # the app (turn Wi-Fi off first if you like)
```

macOS/Linux: `./setup.sh` then `./linguagrid.sh` (pywebview needs GTK or Qt on Linux).

**Verify offline:** `.venv\Scripts\python scripts\verify_offline.py` → table + "OFFLINE OK - no inference server".
**Evaluation:** `.venv\Scripts\python eval\run_eval.py` → [evidence/eval_report.md](evidence/eval_report.md).
**Demo script:** [DEMO.md](DEMO.md). **Plain-English explainer:** [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Measurable improvements

<!-- EVAL_HEADLINE -->

## Why this exists

A bare translation model breaks `{{customer}}` placeholders (MADLAD writes `{{ग्राहक}}`, `{{عميل}}`, `{{mteja}}`),
transliterates brand names (SolYield → "सोलइल्ड"), turns "plant yield" into a crop harvest, "soiling" into "faeces"
(Tamil) and "inverter" into "transformer" (Arabic). LinguaGrid wraps the model in a seven-step pipeline that hides what
must not change, fixes solar jargon with an editable glossary, checks every sentence, retries when something goes
missing and remembers human corrections. Reports become reusable templates: translate once, then fill them every
week with local number formats (₹1,25,000) and no model call.

Built for the SolYield AI Hackathon, Challenge 1.

## How to run, in detail

- **The app:** `LinguaGrid.bat`. Loads the model (~10 s), then opens a window with six tabs: Translate · App UI
  strings · Chat · Documents · Templates · Glossary & Memory. Every tab has "Load sample".
- **Phone (offline after unplugging):** in the app, App UI strings → **Export phone pack**. Then `PhoneServer.bat`
  (a static file server on port 8000: files only, no model), `adb reverse tcp:8000 tcp:8000`, and open
  `http://localhost:8000/m` in Chrome on the phone:
  `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`.
  The page stores the pack in localStorage and installs a service worker, so after unplugging it still reloads,
  switches languages (Arabic right-to-left) and shows the templates.
- **Demo data:** `setup.bat` runs `scripts/prepare_demo.py` (imports human translations, localizes the field-app
  bundle and the three templates). Re-running is cheap; `--relocalize` redoes everything after a model change (human
  corrections still win).
- **Tests:** `.venv\Scripts\python -m pytest -m "not slow"` (~230 tests, no model, ~1 min) or all tests with the real
  model (~10 min).
- **Developer server (NOT part of the submission):** `dev_server.bat` runs the same FastAPI app over HTTP on :8000
  with Swagger docs at `/docs`. The rules forbid a server that runs inference, so the submitted app never uses it.

## Architecture

```mermaid
flowchart LR
    subgraph Desktop["LinguaGrid.bat — one process, no inference server"]
        UI["Web UI (React) in a pywebview window<br/>static files from 127.0.0.1"]
        BR["DesktopApi.request()<br/>JS bridge, in-process"]
        API["server/app.py routes<br/>(FastAPI app, called in memory)"]
        subgraph Engine["engine/ (pure Python library)"]
            FMT["formats/: text, i18n JSON,<br/>chat, HTML + Markdown, DOCX"]
            TPL["templates.py + locale_fmt.py"]
            PIPE["pipeline.py localize_batch"]
            GL["glossary.py"]
            TM["tm.py + bundles.py (SQLite)"]
            BK["backends/madlad_ct2.py<br/>MADLAD-400 3B int8, CTranslate2"]
        end
    end
    PACK["data/phone-pack/*.json<br/>(export, no model call)"]
    PS["PhoneServer.bat<br/>static files only"]
    PH["Phone /m<br/>PWA + localStorage"]
    UI --> BR --> API --> FMT --> PIPE
    API --> TPL --> FMT
    PIPE --> GL
    PIPE --> TM
    PIPE --> BK
    API -. export .-> PACK --> PS --> PH
```

The engine has no web code (`from engine.pipeline import localize_batch`). The model sits behind one interface
(`translate_batch(texts, src, tgt)` in `engine/backends/base.py`), so it can be swapped without touching the rest.

## The pipeline and its three modes

| Step | `full` | `no_glossary` | `raw` |
|---|---|---|---|
| 1. Exact memory lookup (human corrections win over machine answers) | yes | – | – |
| 2. Glossary rewrite of the English ("soiling" → "dust on the panels") | yes | – | – |
| 3. Protect: placeholders, tags, numbers + units, money, codes, URLs, brand names → `[0]`, `[1]`… | yes | yes (no glossary terms) | – |
| 3b. Pattern memory on the masked sentence ("Generated [0] today.") | yes | – | – |
| 4. Translate (batched MADLAD, beam 2) | yes | yes | yes |
| 5. Restore tokens, fix measured model quirks, glossary replace rules | yes | yes (no replace rules) | – |
| 6. Validate + retry ladder: `[N]` → `ZZNZZ` markers → split (amber) → needs review (red) | yes | yes | – |
| 7. Store in memory (only when validation is clean) | yes | – | – |

- The Translate tab's **Compare** switch shows raw, no_glossary and full side by side; no_glossary never touches
  memory, so the comparison is always live.
- `[N]` markers survive 84/85 protected tokens on MADLAD ([evidence/marker_survival_madlad.txt](evidence/marker_survival_madlad.txt));
  the ladder handles the rest and never drops a token silently.
- Malayalam post-fixes (from the native review): atomic chillus (MADLAD writes the old ZWJ form), broken-chillu
  repair, ZWNJ in ഓഫ്‌ലൈൻ. Hindi: sentence-final `.` → `।`.
- The machine memory is keyed by glossary version + post-fix version + model id, so changing any of them never
  reuses a stale answer; human translations always win.
- Language detection: script first (Devanagari, Malayalam, Tamil, Arabic). Latin script: Swahili vs English word lists,
  then a word-shape tie-break. No language-ID model.
- Speed (Core Ultra 5 125H, 8 threads): ~1.2 s per sentence batched, ~3 s for one sentence
  ([evidence/madlad_tuning.txt](evidence/madlad_tuning.txt)). Memory hits and template fills are instant.

## What is reused and what we built

**Reused (open source; full list with versions: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)):**
MADLAD-400 3B MT (Google, Apache-2.0) in a CTranslate2 int8 conversion (MIT) · CTranslate2 (MIT) · SentencePiece
(Apache-2.0) · pysbd, Indic NLP Library (MIT) · python-docx, BeautifulSoup (MIT) · Babel (BSD) · sacrebleu
(Apache-2.0) · FastAPI (MIT) · pywebview (BSD-3) · React, Vite, Tailwind, i18next, vite-plugin-pwa (MIT) · Noto
fonts (OFL) · ideas from [ymoslem/DesktopTranslator](https://github.com/ymoslem/DesktopTranslator) (MIT).

**Built for this hackathon:** the pipeline with the retry ladder (`engine/pipeline.py`, `protect.py`, `validate.py`,
`postfix.py`); the solar glossary (43 rules in `data/glossary.csv`); the translation memory with 60 human-approved
sentences (`data/seed_tm.csv`, 56 from the native ml/hi/ta review); format adapters (i18next JSON with incremental
sync, chat, HTML, Markdown, DOCX); templates with lakh grouping, Arabic-Indic digits and bidi-safe Arabic values; the
desktop bridge, the static phone pack, the offline verification and the evaluation.

## Limitations

- **Speed:** a 3B model on a laptop CPU is ~1.2 s/sentence batched. Memory and templates hide this for repeated
  content; a long new document takes minutes.
- **Arabic and Swahili have not been reviewed by a native speaker** (including the Arabic "inverter" replace rule).
  Malayalam, Hindi and Tamil were reviewed; their corrections are in the seed memory.
- **The phone does not translate.** It shows content localized on the laptop (app strings, templates with example
  values). Word templates are not on the phone.
- The Expo React Native app was not built (`mobile/` is a scaffold); the phone pack's `bundles/<lang>.json` files are
  i18next JSON that such an app can ship.
- Hinglish is out of scope. Document jobs are kept in memory and lost on restart.

## Roadmap

1. On-device translation on Android with a smaller commercial-friendly model (e.g. Mozilla's MPL-2.0 Firefox
   Translations models), reusing the glossary and memory exported as files.
2. An Expo app that ships the phone pack's i18next bundles.
3. Native review of Arabic and Swahili; glossary terms learned from SolYield's own documents.

## Project files

- `app_desktop.py` (the app), `engine/` (library), `server/app.py` (routes; HTTP only in dev), `web/` (UI + phone page)
- `data/glossary.csv`, `data/seed_tm.csv` (live glossary and human translations), `sample_content/` (demo inputs)
- `eval/` (evaluation), `evidence/` (measurements), `scripts/` (setup, verification, demo prep), `tests/`
- [SUBMISSION.md](SUBMISSION.md), [DEMO.md](DEMO.md), [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md),
  [docs/QA_PREP.md](docs/QA_PREP.md), [docs/PITCH.md](docs/PITCH.md), [DECISIONS.md](DECISIONS.md)
