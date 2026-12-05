# LinguaGrid: offline translation and localization for solar operations

LinguaGrid translates what a solar O&M platform sends to people into **Hindi, Malayalam, Tamil, Arabic and Swahili**
(and back into English). It works on app screens, technician–owner chat, reports, quotes, forms, Word, HTML and
Markdown documents. It runs **entirely on a laptop CPU with the network cable pulled**: no paid API, no cloud, no API
key.

A bare translation model breaks `{{customer}}` placeholders, drops `412.5 kWh` and reads "plant yield" as a crop
harvest. LinguaGrid wraps Meta's NLLB-200 model in a seven-step pipeline that hides what must not change, fixes solar
jargon with an editable glossary, checks every sentence, retries when something goes missing and remembers human
corrections. Reports become reusable templates: translate once, then fill them in every week with local number
formats (₹1,25,000), with no model call. A phone page (`/m`) saves everything on the phone and keeps working after
the laptop is unplugged.

Built for the SolYield AI Hackathon, Challenge 1. For a plain-English walkthrough, see
**[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)**. The 5-minute demo script is in [DEMO.md](DEMO.md).

## Setup (once, while online)

Windows 11 + PowerShell, from the project folder. Needs Python 3.11 and Node 20 or newer (tested with Node 26).
Run these five commands:

```powershell
py -3.11 -m venv .venv                          # or: uv venv --python 3.11 --seed .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\setup_models.py    # NLLB-200 600M int8 (582 MB, SHA-256 checked) + fastText lid.176.ftz
cd web; npm ci; npm run build; cd ..
.\run.bat                                       # macOS/Linux/Git Bash: ./run.sh
```

After setup, nothing is downloaded at runtime: the model, the Python and npm packages and the Noto fonts are all
local. `run.bat` serves the web UI and the API on `http://0.0.0.0:8000`, prints the LAN addresses, and builds
`web/dist` first if it is missing. The API docs (a local Swagger UI) are at http://localhost:8000/docs.

**First run on a fresh clone.** The database (`data/linguagrid.db`) is not in git, so a new clone has no translated
app bundle or templates yet. Make it demo-ready with one command (offline, no server needed, about 30 s):

```powershell
.venv\Scripts\python scripts\prepare_demo.py
```

It does three things:
- It imports the human translations from `data/seed_tm.csv`.
- It syncs the field_app bundle into hi, ml, ta, ar and sw.
- It localizes the three sample templates into every language.

It is safe to run again:
- It never overwrites a correction made in the UI.
- Keys added in the App UI strings tab are kept (`--from-sample` resyncs to the sample file instead).
- It only translates what is missing. When nothing is missing, it doesn't even load the model.

Use `--db <file>` to prepare another database. The same can be done by hand in the UI: in **App UI strings** press
"Load sample", then "Translate / sync", and in **Templates** press "Localize into all languages" for each template.
After that, everything is served from SQLite and starting the server makes no model calls.

## Running the demo

- Laptop: http://localhost:8000/. The tabs are Translate · App UI strings · Chat · Documents · Templates ·
  Glossary & Memory, and every tab has a "Load sample" button.
- Phone over USB (gives the offline reload):
  `adb reverse tcp:8000 tcp:8000`, then open http://localhost:8000/m **in Chrome**:
  `adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d http://localhost:8000/m`
- Phone over the phone's hotspot (mobile data off): open the `http://<laptop-ip>:8000/m` address that `run.bat`
  prints. Set that Wi-Fi network to *Private* in Windows, or the firewall blocks port 8000. Saved content still works
  over the hotspot, but reloading needs the laptop, because Chrome only runs the service worker on localhost or
  https.
- Offline proof: `.venv\Scripts\python scripts\offline_check.py` blocks all non-local network access inside the
  process and runs the whole demo flow. The last run gave **16/16 passed, 0 network attempts**
  ([evidence/offline_check.txt](evidence/offline_check.txt)).
- Tests: `.venv\Scripts\python -m pytest` runs **224 tests** (~3.5 min with the real model). Add `-m "not slow"` to
  run the 190 tests that need no model (~30 s).

## Architecture

```mermaid
flowchart LR
    subgraph Clients["Clients (same API)"]
        UI["Web UI: 6 tabs<br/>React + Vite"]
        PH["Phone page /m<br/>PWA + localStorage"]
    end
    subgraph Server["server/app.py (FastAPI, port 8000)"]
        API["/api/... endpoints"]
    end
    subgraph Engine["engine/ (pure Python library)"]
        FMT["formats/: text, i18n JSON,<br/>chat, HTML + Markdown, DOCX"]
        TPL["templates.py + locale_fmt.py<br/>fill with no model call"]
        PIPE["pipeline.py<br/>localize_batch"]
        GL["glossary.py<br/>data/glossary.csv"]
        TM["tm.py + bundles.py<br/>SQLite memory"]
        BK["backends/nllb_ct2.py<br/>NLLB-200 600M int8, CTranslate2"]
    end
    UI --> API
    PH --> API
    API --> FMT
    API --> TPL
    TPL --> FMT
    FMT --> PIPE
    PIPE --> GL
    PIPE --> TM
    PIPE --> BK
```

The engine has no web code, so it can be used on its own as a library
(`from engine.pipeline import localize_batch`). The model sits behind a small interface
(`translate_batch(texts, src, tgt)` in `engine/backends/base.py`), so it can be swapped without touching the rest.

## The pipeline and its three modes

`localize_batch(texts, src, tgt, mode)` runs these steps for every sentence:

| Step | `full` | `no_glossary` | `raw` |
|---|---|---|---|
| 1. Exact memory lookup (human corrections win over machine answers) | yes | – | – |
| 2. Glossary rewrite of the English ("soiling" → "dust on the panels") | yes | – | – |
| 3. Protect: placeholders, tags, numbers + units, money, codes, URLs, brand names → `[0]`, `[1]`… | yes | yes (no glossary terms) | – |
| 3b. Pattern memory on the masked sentence ("Generated [0] today.") | yes | – | – |
| 4. Translate (batched NLLB, beam 2) | yes | yes | yes |
| 5. Restore tokens, fix measured model quirks, glossary replace rules | yes | yes (no replace rules) | – |
| 6. Validate + retry ladder: `[N]` → `ZZNZZ` markers → split (amber) → needs review (red) | yes | yes | – |
| 7. Store in memory (only when validation is clean) | yes | – | – |

- `raw` is the bare model, and `no_glossary` is the safety layer without glossary or memory. The Translate tab's
  **Compare** switch shows raw, no_glossary and full side by side. `no_glossary` never reads or writes memory, so
  the comparison is always live.
- Measured ([evidence/p1_pipeline_measure.txt](evidence/p1_pipeline_measure.txt)): the `[N]` markers kept 82 of 85
  protected tokens on the first try (17 tokens × 5 languages). The `ZZNZZ` retry rescued the other 3, giving
  **85/85**, so the split fallback was never needed. **0.15 s per sentence** batched (0.12–0.19 s by language) on
  an Intel Core Ultra 5 125H with 4 threads. The marker style was chosen after comparing 7 styles
  ([evidence/marker_survival.txt](evidence/marker_survival.txt)).
- Raw vs full on `Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.`: raw breaks
  `{{customer}}` in all 5 languages (hi `{{ग्राहक}}`, sw `mteja}}`, and it is dropped in ml/ta/ar). full keeps it
  ([evidence/compare_modes.txt](evidence/compare_modes.txt)).
- Language detection: script first (Devanagari, Malayalam, Tamil and Arabic scripts are unique). For Latin script,
  Swahili stop-words decide en vs sw, and fastText `lid.176.ftz` is only a tie-breaker, because it misreads short
  Swahili.

## What is reused and what we built

**Reused (open source):**

| Component | Licence | Used for |
|---|---|---|
| NLLB-200 distilled 600M (Meta AI), int8 CTranslate2 conversion | **CC-BY-NC 4.0** (non-commercial) | the translation model |
| fastText `lid.176.ftz` (Meta AI) | CC-BY-SA 3.0 | en/sw tie-break in language detection |
| [ymoslem/DesktopTranslator](https://github.com/ymoslem/DesktopTranslator) | MIT | CTranslate2 + SentencePiece loading, the `model.f.predict` NumPy 2 workaround, Indic sentence-splitting idea; the converted model and lid.176 are downloaded from it |
| CTranslate2 · SentencePiece | MIT · Apache-2.0 | running the model on CPU |
| pysbd · Indic NLP Library | MIT · MIT | sentence splitting |
| python-docx · BeautifulSoup | MIT · MIT | Word and HTML formats |
| Babel | BSD-3-Clause | dates and local number symbols |
| sacrebleu | Apache-2.0 | chrF confidence score |
| FastAPI · Uvicorn | MIT · BSD-3-Clause | the server |
| Swagger UI 5.36.0, committed in `server/static/swagger/` | Apache-2.0 | offline `/docs` page |
| React, Vite, Tailwind, i18next, vite-plugin-pwa | MIT | the web UI and phone page |
| Noto fonts via @fontsource | SIL OFL 1.1 | Devanagari, Malayalam, Tamil and Arabic text, bundled offline |

The exact versions are pinned in `requirements.txt` (full lock: `requirements-lock.txt`) and `web/package.json`.

**Built for this hackathon:**
- The pipeline (`engine/pipeline.py`, `protect.py`, `validate.py`, `postfix.py`) with the retry ladder.
- The solar glossary: 43 rules in `data/glossary.csv` (21 never-translate, 20 English rewrites, 2 target-side
  fixes). Most rewrites and both fixes come from measured failures or the native review; the other rewrites
  cover variants of the same terms.
- The translation memory (exact + pattern tiers, human entries win) with 60 human-approved sentences in
  `data/seed_tm.csv` (56 from the ml/hi/ta native review; 2 ar + 2 sw fixes of obvious errors, not
  native-checked).
- Format adapters for i18next JSON with incremental sync, chat, HTML, Markdown and DOCX.
- Templates with Indian lakh grouping, Arabic-Indic digits and bidi-safe Arabic values.
- The API, the six-tab web UI, the offline phone page, `scripts/offline_check.py` and the tests.

## Limitations

- **The NLLB licence is non-commercial (CC-BY-NC 4.0).** This is fine for a prototype, but production needs another
  model.
- **Arabic and Swahili have not been reviewed by a native speaker**, including the Arabic "inverter" replace rule.
  Malayalam, Hindi and Tamil were reviewed, and their corrections are in the seed memory.
- **The phone does not translate or fill in templates.** Translation runs on the laptop. The phone page shows saved
  app strings and the templates with their example values, and live "Fill" is a laptop feature. Word templates are
  not cached on the phone.
- **The Expo React Native app (stretch phase P7) was not built.** `mobile/` is only a scaffold.
- Short UI labels and rare technical sentences are NLLB's weak spot. They need human review, which the red flags,
  Compare view and memory support.
- DOCX output has not been opened in Microsoft Word yet, and hyperlink text inside Word files stays in the source
  language.
- Hindi typed in Latin letters ("Hinglish") is out of scope. Arabic plural forms beyond `_one`/`_other` are not
  generated.
- Document jobs are kept in memory and lost on restart.

## Roadmap

1. **A commercial-licence backend.** Implement `TranslationBackend` with Mozilla Firefox Translations models
   (MPL-2.0: hi, ml, ta and ar exist and run on Android) or TranslateGemma (Gemma terms). The rest of the pipeline
   stays the same.
2. **On-device inference on Android.** NLLB already runs on phones in the open-source RTranslator app. Combined with
   the glossary and memory exported as files, this would let the phone translate without the laptop.
3. An Expo app that reads `GET /api/bundles/{lang}` and caches it, as the phone page does today.
4. A native-speaker review of Arabic and Swahili, and glossary terms learned from SolYield's own documents.

## Project files

- `engine/`: the library (pipeline, glossary, memory, formats, templates, locale formatting)
- `server/app.py`: FastAPI; the API contract is in `CLAUDE.md` → "API"
- `web/`: React UI and phone page (`web/src/phone/`)
- `data/glossary.csv`, `data/seed_tm.csv`: the **live** glossary and human translations. The copies in the repo root
  are the original starter kit and are out of date.
- `sample_content/`: SolYield-style demo inputs; `evidence/`: measurements and probe scripts; `scripts/`: setup,
  offline check, measurement and demo scripts; `tests/`: pytest suite
- `PROGRESS.md`: what works, measurements, how to run; `DEMO.md`: the demo script
