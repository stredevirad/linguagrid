# LinguaGrid: offline translation and proposal localization for solar operations

SolYield AI Hackathon 2026, **Challenge 1: Offline AI Translation & Intelligent Content Localization**.
English ↔ **Malayalam** and English ↔ **Hindi**, both directions; English ↔ Tamil as the optional third language.
Everything runs on a laptop CPU with the network off.

## Repository notice

- New intellectual property in this repository is assigned to the Organiser under the hackathon Terms. No
  open-source licence is granted for this repository.
- `sample_content/` is the organisers' starter kit, included for evaluation only.
- Third-party components keep their own licences: see [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- The git tag `submission-final` marks the code freeze. The submitted revision is the HEAD given in the submission
  form; it differs from the tag only by a docs-only cleanup after the freeze.

## For judges

**What it is.** A desktop app (one window, three tabs) with a reusable Python translation module behind it:

| Tab | Brief | What you can do |
|---|---|---|
| **Proposals** | Phase 1 | Pick a starter-kit template + customer + language → **Localize**. Only missing or changed strings are translated, and missing category labels become drafts. Edit any paragraph or label: it is saved as *approved* and never overwritten. Export/import the variant and the dictionary as two JSON files. Render any other customer with **0 model calls**, even after **Unload model** |
| **Playground** | Phase 2 | Paste text or import a UTF-8 .txt, pick the direction (installed packs only), domain, hint and protected terms. See **context OFF vs ON** side by side, plus the **Baseline (raw model)**. Each run shows its measured latency. A flagged sentence is first **auto-repaired** if a safer translation passes every check (badge "auto-repaired"); otherwise the warning sits next to its sentence, with **Edit** or **Use source text for this sentence**. Optional **chunk mode** translates streamed fragments sentence by sentence |
| **Packs** | Packs/module | Install / activate / remove language packs. Shared model assets are installed once and kept while any pack needs them. Edit each pack's dictionaries (domains, glossary, categories) |

**Compliance at a glance**

| Rule (brief) | How LinguaGrid meets it | Evidence |
|---|---|---|
| Scored inference on the device; external internet blocked | The model runs **in-process** on the CPU. No network calls at runtime | `scripts/verify_offline.py` blocks the network and runs every flow: [evidence/verify_offline.txt](evidence/verify_offline.txt) |
| Local static hosting OK, **no server-side inference** | The app is a pywebview **desktop window**. The UI calls the engine through the JS bridge, in memory (no port, no HTTP server). `dev_server.bat` is a developer tool only | `tests/test_desktop.py`; verify_offline checks that no socket is bound |
| No proprietary/paid API; commercial use + redistribution | IndicTrans2 distilled 200M (**MIT**), CTranslate2 (MIT); all packages listed | [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) |
| Scored translation **uncached** | `engine/api.translate` never uses a translation memory; `metrics.cached` is always false | `tests/test_t1_engine.py`, benchmark asserts |
| Missing pack → explicit warning, never a cloud request | `pack_missing` warning; nothing is downloaded at runtime | `tests/test_t1_engine.py`, verify_offline |
| Mobile path; no mobile benchmark claims | Expo dev build + Hermes + ONNX Runtime Mobile path, **not yet run on a device** | [docs/MOBILE_INTEGRATION.md](docs/MOBILE_INTEGRATION.md) |

### Setup (once, online) and run (offline)

Requirements: Windows 10/11 (Edge WebView2 is preinstalled on Windows 11), Python 3.11, Node.js 20+ (setup only),
CPU only. Tested on an Intel Core Ultra 5 125H with 16 GB RAM. The app peaks at about **1.2 GB RAM**. Disk: 1.7 GB
of models + about 0.3 GB of Python packages.

```powershell
setup.bat          # venv + pinned packages + web build + models (SHA-256 checked) + language packs + offline check
LinguaGrid.bat     # the app - turn Wi-Fi off first
```

Without internet for the models, copy the two model folders from a USB stick:
`setup.bat --offline-models D:\models`. macOS/Linux: `./setup.sh`, then `./linguagrid.sh`.

Other checks:
- `.venv\Scripts\python scripts\verify_offline.py`: every flow runs with the network blocked; it ends with
  "OFFLINE OK - no inference server".
- `.venv\Scripts\python scripts\benchmark.py` → [evidence/benchmark.md](evidence/benchmark.md).
- `.venv\Scripts\python -m pytest -m "not slow"` runs 554 tests in about 80-130 s without the model. `-m slow`
  runs the real-model tests (96 pass; 17 legacy tests are skipped).
- `.venv\Scripts\python app_desktop.py --check` is a headless self-test.

### Model download: exact sources (`scripts/setup_models.py`, every file SHA-256 checked)

| Asset | Hugging Face repo @ revision | Files (size, SHA-256 of model.bin) | Licence |
|---|---|---|---|
| `en-indic` | [adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M](https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M) @ `ee04de9a86e42920ac310a0fe5a1505c85671b68`, folder `en-indic-200m-ct2/ctranslate2_model` | model.bin 847,151,318 B `2b4b4c195008f27e97f39be503f470b583c22fd670e67a9a886431df61348eba` + config, vocabularies, SentencePiece `vocab/model.SRC`/`.TGT` | MIT |
| `indic-en` | [adalat-ai/ct2-rotary-indictrans2-indic-en-dist-200M](https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-indic-en-dist-200M) @ `524aade4f724dccbc6cd5ffb5e3c5c832a2baee4`, folder `indic-en-200m-ct2/ctranslate2_model` | model.bin 847,167,702 B `a88c1c56918d267c4003279b2b3d4ed47f7e18a859d38ebb8491da6c422e4de8` + the same set | MIT |

The SHA-256 of all 12 files is in `scripts/setup_models.py` and `packs/assets.json`. The weights are the official
AI4Bharat IndicTrans2 distilled 200M checkpoints (MIT) converted to CTranslate2. We quantise them to int8 in memory
when loading (`compute_type="int8"`), so there is **no custom model artifact** to distribute.

## Results (measured, [evidence/benchmark.md](evidence/benchmark.md))

Warm, **uncached**, end-to-end (`engine/api.translate`: split, context, protection, model, post-fixes, retries,
safeguards). Inputs are every sentence and every passage of the starter kit's T01–T05 **source** files. Baseline =
the bare model on identical inputs. Intel Core Ultra 5 125H, 16 GB, Windows 11, beam 2, 6 threads. Final build,
median of 3 benchmark runs on a warm laptop with Windows Defender active: the bare model was 6-21% slower than in
the morning run ([evidence/benchmark_before_13dec.md](evidence/benchmark_before_13dec.md)); the engine's own overhead
stayed at 3.5-7 ms per message.

| Direction | short message median / P95 | passage median | safeguard errors baseline → LinguaGrid (sentences run; passages run) |
|---|---|---|---|
| en → ml | 153 / 417 ms | 370 ms | 16 → 0; 16 → 0 |
| ml → en | 87 / 144 ms | 191 ms | 5 → 0; 5 → 0 |
| en → hi | 170 / 304 ms | 310 ms | 16 → 0; 16 → 0 |
| hi → en | 82 / 170 ms | 173 ms | 6 → 0; 6 → 0 |
| en → ta (optional) | 155 / 352 ms | 334 ms | 16 → 0; 16 → 0 |
| ta → en (optional) | 89 / 184 ms | 194 ms | 5 → 0; 5 → 0 |

- **Paragraphs** ([evidence/paragraph_latency_final.md](evidence/paragraph_latency_final.md)): a typical 3–4 sentence
  paragraph (60–66 English words) takes 362–369 ms median Indic → English, 540 ms en → hi and 1.1 s en → ml; the
  259-word paragraph 2.1–2.6 s. The < 500 ms paragraph target is **not** met for English → Indic. In chunk mode
  the first translated sentence appears after 0.15–0.4 s.
- **Cold init:** 1.0–1.1 s per model with the OS file cache warm, 4.5–6.4 s for both after a reboot. +521–524 MB RSS
  after loading both; peak process 1.17 GB during the whole benchmark.
- **Size:** two shared model assets, downloaded once: model.bin 847.2 MB per direction (847,151,318 B en-indic, 847,167,702 B indic-en); the whole model folder incl. vocabularies is 856.2 / 856.3 MB (MB = 10^6 bytes). The Packs tab's "856 MB" is that whole
  folder; older benchmark run files print it as 817 "MB", which is MiB. A language pack is 21–52 KB (manifest +
  dictionaries). The inference runtime (ctranslate2 + sentencepiece + indic-nlp + pysbd + babel) is 101 MB.
- **Context contrast:** 33/33 checks pass (brief §9 sentences), plus 64/64 per-term cases for 17 ambiguous terms
  in both directions ([evidence/context_terms.md](evidence/context_terms.md)) and **0 false fires** on 102
  sentences where no rule may fire, e.g. "price range", "trip to Munnar", "string of lights", "cell phone", "bus
  ticket" ([evidence/context_false_positives.md](evidence/context_false_positives.md)).
- **Unseen-style text:** 160 sentences written today in the 4 required directions (not from the starter kit): 0
  inputs with a safeguard error, 0 solar terms leaked into general text
  ([evidence/hidden_like_after_rule11.md](evidence/hidden_like_after_rule11.md), final engine).
- **Auto-repair:** "Do not export power to the grid unless the battery is above 20%." (en → ml; the first
  translation said "if … do not export") is fixed by the n-best step in 3/3 calls in each of the 3 final benchmark runs, 0.46–0.55 s median for the whole
  call ([evidence/benchmark_final_r2.md](evidence/benchmark_final_r2.md), "Auto-repair path").
- **T04** "The string is damaged." gives a PV string under solar
  (ml പി. വി. സ്ട്രിങ്, hi पी. वी. स्ट्रिंग, ta பி. வி. ஸ்ட்ரிங்) and a thread under sewing (നൂൽ / धागा / நூல்). With no
  context it gets an "ambiguous term" note. The other sentences from brief §9 are in the same file.
- **What the baseline gets wrong** on these inputs (the value errors are all caught by the safeguards; see evidence/benchmark.md):
  "-2.5 kW" becomes "- 2.5 kilowatt" (sign lost), "125.4 kWh" becomes "125.4 kilowatt per hour" in Hindi (a
  different unit), "INV-03" becomes "INV - 03" or "आईएनवी - 03", "SOC" is spelled out as "S. O. C.", Tamil "7.5%"
  becomes "7 . 5 %", and "string" becomes a cord (hi डोरी) or a necklace string (ta சரம்).
- Desktop numbers only: these are **not** mobile benchmarks.

## Architecture

```
web/ (React UI)  --window.pywebview.api.request()-->  app_desktop.py (bridge, in memory, no socket)
                                                       └─ server/*_routes.py (FastAPI app, called in-process)
engine/  (pure Python library - the "module")
  api.py          translate({text, sourceLanguage, targetLanguage, context}) -> {text, warnings, metrics}
  context.py      domain plan from packs/<locale>/domains.json (sense pre-edits, hints, ambiguity notes)
  pipeline.py     protect -> translate -> restore -> post-fix -> validate + retry ladder (per sentence, batched)
  safeguards.py   numbers/sign, units, IDs, protected terms, negation, conditions, direction, dates -> warnings
  repair.py       auto-repair of a flagged sentence (n-best, rewrites, clause split) before a warning is shown
  postfix.py      17 deterministic fixes for measured model quirks (RULES_VERSION "17")
  chunks.py       optional chunk mode: streamed fragments -> complete sentences, translated in order
  proposals.py    Phase 1 renderer, Decimal totals, variant + dictionary store
  packs.py        language packs: list / import (SHA-256) / activate / remove; shared assets kept while needed
  backends/indictrans2_ct2.py   the model adapter (CTranslate2 + SentencePiece, script unification)
packs/<locale>/   pack.json (manifest: directions, dependencies, model paths, sizes, SHA-256, licences),
                  glossary.json + categories.json (starter kit), domains.json (editable context dictionary)
```

UI, rendering, the model adapter and storage are separate modules. The same `engine/` is importable without any
web code: `from engine.api import translate`.

**How context works.** Before an English sentence goes to the model, an ambiguous word is rewritten into the phrase
that the model translates in the chosen sense. In solar, "string" becomes "PV string", "plant" becomes "solar power
plant" and "generation" becomes "electricity generation". In battery management, "the charge" becomes "the battery
charge level". In billing, "charge" becomes "fee". With the sewing hint, "string" becomes "thread". For Malayalam or
Hindi → English, the English output is post-edited instead, only when the source contains the cue word (e.g.
ബ്രേക്കർ → "circuit breaker", ട്രിപ്പ → "protective trip"). 17 ambiguous terms are covered in both directions; every
rule has guards for its other readings ("trip to Munnar", "cell phone", "panel discussion" stay as they are). General
text gets **no** rewrites, so unrelated text never receives solar terms. Each phrase was chosen by measurement
([evidence/context_probe_it2.txt](evidence/context_probe_it2.txt)). Pre-editing the English keeps the target grammar
intact, because Malayalam, Hindi and Tamil attach case endings to the noun.

**How values are kept.** Placeholders, numbers with units and sign, IDs (INV-03, DEMO-PV-1001) and protected terms
are hidden behind markers before translation and restored after. The marker style was picked by measurement:
`ZZ0ZZ` survived 81/84 times against 68/84 for `[0]` ([evidence/marker_survival_it2.txt](evidence/marker_survival_it2.txt)).
If a marker goes missing, the sentence is retried with another marker style, then split around the value (flagged
amber), and finally flagged red. A token is never dropped silently. For Indic → English nothing is masked: the
model copies Latin-script values unchanged, and the safeguards check them afterwards.

## Model choice

Summary of the measurements behind this table: [docs/MODEL_SELECTION.md](docs/MODEL_SELECTION.md).

| Model | Licence | Why |
|---|---|---|
| **IndicTrans2 distilled 200M** (chosen) | MIT | Built for Indian languages; model.bin 847.2 MB per direction; ~80–170 ms per sentence warm on CPU; +523 MB RAM |
| NLLB-200 distilled 600M | CC-BY-NC 4.0 | Rejected: non-commercial licence (the rules require commercial use + redistribution) |
| MADLAD-400 3B MT (int8) | Apache-2.0 | Used before the brief, then replaced: 2.97 GB download, 5.2 GB peak RAM while loading, ~1.2 s per sentence batched |
| M2M100 1.2B | MIT | Rejected: only 21/85 placeholder markers survived; Malayalam and Tamil output was nonsense |

## Improvements over the bare model (what we added)

1. **Domain context** that changes the interpretation (`engine/context.py`, editable `domains.json` per pack).
2. **Critical-information safeguards** with visible warnings and a per-sentence fallback (`engine/safeguards.py`).
3. **Value protection + retry ladder** (`engine/protect.py`, `pipeline.py`).
4. **Post-fixes** for measured model quirks (`engine/postfix.py`, 17 rules): tokeniser spaces ("INV - 03",
   "4: 30 PM"), the danda, Malayalam chillus, a dropped "?", spaced hyphens, stray marker pieces, "error.Pay" → "error. Pay",
   and a stray "Â" (the model's own vocabulary contains mojibake pieces; our I/O is UTF-8 throughout,
   `tests/test_encoding_roundtrip.py` round-trips ₹, dashes, NBSP and curly quotes through every export).
5. **Auto-repair before flagging** (`engine/repair.py`): a flagged sentence is re-tried (n-best at beam 4, then a
   meaning-preserving rewrite of "unless"/"until", then a clause split) and a candidate is kept only if every
   safeguard passes against the original. Otherwise the warning stays, with Edit / Use source.
6. **Chunk mode** (`engine/chunks.py`): fragments arriving one by one are buffered into sentences and translated in
   order; the time to the first translated segment is reported.
7. **Messy real-world input** (`engine/normalize.py`, `engine/segment.py`, round 2 of unseen text): Devanagari /
   Malayalam digits are read as 0–9, an ALL-CAPS English sentence is sentence-cased for the model, list markers and
   emojis are kept out of the sentence, a dot inside an e-mail/URL/decimal never ends a sentence, and phone numbers,
   dd-mm-yyyy dates, degrees, ohms and CamelCase brands ("SolYield") are protected
   ([evidence/hidden_like_2_after_caps_guard.md](evidence/hidden_like_2_after_caps_guard.md): 165 SMS-style, caps, typo,
   list, emoji, URL/e-mail/phone, Urdu-origin and Devanagari-digit inputs in 6 directions incl. Tamil, 0 safeguard
   errors).
8. **Localized dates**: a protected "31 January 2027" is written "2027 ജനുവരി 31" in Malayalam (kept verbatim if
   the user protected it).
9. **Phase 1 workflow**: generic renderer, exact Decimal totals, approved variants, label drafts, zero-model render.

## Limitations (honest)

- **Native review is still needed.** The glossary `preferredTranslations` and the category labels made by the
  engine are marked `draft` ([evidence/glossary_review_pending.md](evidence/glossary_review_pending.md)). Some are
  wrong: "soiling" → മണ്ണ് means "soil".
- **Safeguards are rule-based.** They do catch real meaning changes: "Do not export … **unless** the battery is
  above 20%" became "**if** … above 20%, do not export" in Malayalam, and that was flagged as `conditional_lost`.
  But they only check numbers, units, IDs, and negation, condition and direction cue words. They cannot prove that
  a fluent sentence means the same thing: T01 "decrease **by** 20%" became "decreased **to** 20%" in Malayalam, and
  no rule caught it.
- **Context covers the words we measured**: string, plant, generation, grid export/import, and 17 terms checked in
  both directions (array, breaker, capacity, cell, charge, credit, discharge, earth, fault, load, net metering,
  panel, service, string, ticket, trip; bill for Indic → English). Rules were chosen for precision: meter and
  "bill" (English) have no rule because the model already reads them right. Other ambiguous words pass through
  unchanged; add them in `domains.json`.
- The 200M model's English output is sometimes clumsy ("Do not restart the device until the insulation has fixed
  the defect").
- **The mobile app is not built.** `mobile/` is an Expo scaffold. No phone numbers are claimed.
- Legacy features from before the brief (app strings, chat, documents, weekly-report templates, translation memory)
  are still in the code behind a "Legacy" switch. They are not part of this submission.

## Background IP & AI-use disclosure

- **Before the event, 5–12 Dec 2026** (commits `ad3db71` … `1c2c6b3`, all on 5 Dec): the participant, using AI coding
  assistants (Claude Code, Gemini CLI), built the engine core (CTranslate2 loading, sentence splitting, placeholder
  protection and validation, retry ladder, post-fix rules 1–6, locale formatting), the glossary/translation-memory
  machinery, the web UI shell (now the legacy tabs) and the evaluation scripts.
- **13 Dec 2026, 07:25–08:30 IST, before the brief was released** (commits `8ebacda` … `2500142`), with Claude Code:
  a MADLAD-400 backend (since replaced), the pywebview desktop bridge, the offline-verification and licence scripts,
  setup scripts, and early docs.
- **13 Dec 2026, after the brief (08:30 onwards; from commit `5c09bc2`, the git history is the record)**, with
  Claude Code:
  - the switch to IndicTrans2 200M (backend, script unification, marker and beam/thread tuning)
  - language packs and manifests (`engine/packs.py`, `packs/`)
  - the `translate()` module API (`engine/api.py`)
  - the domain context engine (`engine/context.py`, `domains.json`)
  - the critical-information safeguards (`engine/safeguards.py`)
  - post-fix rules 7–17 and date localization
  - all of Phase 1 (`engine/proposals.py`, routes, Proposals tab)
  - the Playground and Packs tabs, auto-repair (`engine/repair.py`), chunk mode (`engine/chunks.py`), the 17-term
    context rules in both directions and their precision set
  - benchmarks, stress sets (`eval/`), the mobile integration document and these docs.
- **Credits and reuse:** IndicTrans2 / IndicTransToolkit by AI4Bharat (MIT): model weights and the tagging/script
  conventions. CTranslate2 conversions by adalat-ai (MIT). Ideas for CTranslate2 + SentencePiece + Indic sentence
  splitting from [ymoslem/DesktopTranslator](https://github.com/ymoslem/DesktopTranslator) (MIT). Indic NLP Library
  (MIT). Every other dependency is in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md). Starter-kit data
  (templates, customers, dictionaries, evaluation texts) is from the organisers and is used as provided.

## Project files

- `app_desktop.py` (the app), `engine/` (the module), `web/` (UI).
- `server/`: an in-process API that the desktop bridge calls; it is not a network server. `dev_server.*` is a
  developer tool and the app does not use it.
- `packs/`: language packs.
- `sample_content/proposals` and `sample_content/evaluation`: the organisers' starter kit, copied.
- `examples/`: exported ml and hi variants and dictionaries.
- `evidence/`: measurements. `evidence/ui_smoke/` keeps 8 key screenshots and the full step report.
- `eval/`: stress sets. Also `scripts/` and `tests/`.
- Root `glossary.csv` and `seed_tm.csv` are factory defaults; `data/` holds the active copies.
- Docs: [DEMO.md](DEMO.md) (video script), [SUBMISSION.md](SUBMISSION.md), [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md),
  [docs/MODEL_SELECTION.md](docs/MODEL_SELECTION.md), [docs/MOBILE_INTEGRATION.md](docs/MOBILE_INTEGRATION.md),
  [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- History logs: [DECISIONS.md](DECISIONS.md), `PROGRESS.md`. `CLAUDE.md` is the coding agent's working file; it is
  kept because code comments refer to it.
