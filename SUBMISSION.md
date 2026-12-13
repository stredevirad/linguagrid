# LinguaGrid: submission summary (SolYield AI Hackathon 2026, Challenge 1)

An offline desktop app and Python module that translate English ↔ Malayalam and English ↔ Hindi (English ↔ Tamil
is the optional third pair) with IndicTrans2 distilled 200M (MIT) on the CPU. It has three parts:
- **Proposals** (Phase 1): starter-kit templates, exact totals, approved variants that are never overwritten, and a
  render with zero model calls.
- **Playground** (Phase 2): context-aware free-text translation with critical-information safeguards, auto-repair
  of flagged sentences, and an optional chunk mode.
- **Packs**: language packs that can be installed and removed.

Start with [README.md](README.md) "For judges". Measurements are in [evidence/benchmark.md](evidence/benchmark.md).

## Compliance matrix (the organisers' brief and submission guide)

| Rule | How we comply | Evidence |
|---|---|---|
| Scored inference local, network blocked | The model runs in the app process (CTranslate2, CPU). Nothing at runtime opens a non-local connection | `scripts/verify_offline.py` → `evidence/verify_offline.txt` (0 blocked attempts) |
| Static hosting allowed, no server-side inference | pywebview window; UI → `window.pywebview.api.request` → `DesktopApi.request` → FastAPI app in memory. 0 server sockets in the engine process. `dev_server.bat` is developer-only | `app_desktop.py`, `tests/test_desktop.py` |
| No proprietary / paid AI; commercial use + redistribution | IndicTrans2 200M (MIT) + CTranslate2 conversion (MIT); all packages listed. NLLB-200 (CC-BY-NC) was rejected | `THIRD_PARTY_LICENSES.md` |
| Exact model sources | Hugging Face repo, commit, and SHA-256 per file | README "Model download", `scripts/setup_models.py`, `packs/assets.json` |
| Scored translation uncached | `engine/api.translate` uses no translation memory (`memory=False`); `metrics.cached` is false, asserted in tests and benchmarks | `tests/test_t1_engine.py`, `scripts/benchmark.py` |
| Evaluation texts are sources only | Only the source-language files are read; target files and expectedChecks are never sent to inference (`/api/v2/samples` drops expectedChecks) | `server/event_routes.py`, `scripts/benchmark.py` |
| Missing pack → explicit warning | `pack_missing` warning, no download | `engine/api.py`, verify_offline |
| Phase 1: works with the model unloaded, 0 model calls to render | `POST /api/model/unload`, then render: the call counter does not change | `tests/test_t3_proposals.py`, verify_offline |
| Mobile: integration path, no fake mobile benchmarks | Expo dev build + Hermes + ONNX Runtime Mobile plan, not verified on a device | `docs/MOBILE_INTEGRATION.md` |

## Rubric map

| Area (points) | Where |
|---|---|
| Phase 1 proposals (25) | `engine/proposals.py`, `server/proposal_routes.py`, `web/src/tabs/ProposalsTab.tsx`, `examples/`, `tests/test_t3_proposals.py`; 150/150 template × customer × language renders with independently computed totals, 10 malformed-customer variations without a crash (`evidence/proposal_matrix.md`) |
| Phase 2 quality (20) | `engine/api.py`, `engine/pipeline.py`, `engine/postfix.py`, `engine/repair.py`; outputs in `evidence/benchmark.md`; 160 unseen-style sentences with 0 safeguard errors (`evidence/hidden_like_after_precision.md`) |
| Phase 2 context (15) | `engine/context.py`, `packs/<l>/domains.json`; 33/33 contrast checks (`evidence/benchmark.md`), 64/64 cases for 17 terms in both directions (`evidence/context_terms.md`), 0/102 false fires (`evidence/context_false_positives.md`) |
| Critical information (10) | `engine/safeguards.py` + `engine/repair.py`; Playground Edit / Use-source fallback; 0 safeguard errors customized vs 10–32 baseline |
| Generalization (5) | General domain gets no rewrites (0 leaks in the stress set); protected terms and IDs are kept in any text |
| Latency / size / memory (15) | `evidence/benchmark.md`: 82–170 ms median per short message (en/ml/hi, median of 3 runs), +523 MB, peak 1.17 GB |
| Packs / module (10) | `engine/packs.py`, `packs/`, Packs tab; `from engine.api import translate` |

## Background IP (built before the event start, 13 Dec 2026 08:30 IST)

Everything committed before 08:30 IST on 13 Dec 2026 is background IP: commits `ad3db71` … `2500142` (5 Dec and
13 Dec 07:32–08:30). It is:
- the engine core: CTranslate2 loading, sentence splitting, placeholder protection and validation, the retry ladder,
  post-fix rules 1–6, locale formatting (Babel);
- the glossary / translation-memory machinery, the web UI shell (now the "Legacy" tabs) and the evaluation scripts;
- the pywebview desktop bridge, the offline-verification and licence scripts, setup scripts and early docs;
- a MADLAD-400 backend that was replaced on event day (not in the submission's runtime).

Everything from commit `5c09bc2` (08:43) onwards was built during the event; the git history is the record. Details:
README "Background IP & AI-use disclosure".

## AI tools used

- **Claude Code** (Anthropic): writing code, tests, scripts and docs, under the participant's direction, before and
  during the event.
- **Gemini CLI** (Google): used in the pre-event build (`GEMINI.md` was its context file).
- No AI service is used at runtime. The only model in the product is IndicTrans2 200M, running locally.
- **Agent working files:** GEMINI.md, HANDOFF.md and SUBMISSION_STATUS.md were removed from the final tree for
  clarity. They remain in the git history, which is the record of pre-event vs event work. CLAUDE.md and PROGRESS.md
  stay in the tree because code comments refer to them. The Background-IP commit ranges above are unchanged.
- The git tag `submission-final` marks the code freeze. The submitted revision is the HEAD given in the submission
  form; it differs from the tag only by a docs-only cleanup after the freeze.
- **Demo video:** Demo narration uses an AI-generated voice; UI actions in the demo are scripted for a steady
  recording; all translations shown are live model output.

## Third-party models and libraries (full list with versions: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md))

| What | Licence |
|---|---|
| IndicTrans2 distilled 200M en-indic + indic-en weights (AI4Bharat) | MIT |
| CTranslate2 conversions (adalat-ai/ct2-rotary-indictrans2-*-dist-200M) | MIT |
| ctranslate2 (inference runtime) | MIT |
| sentencepiece (tokenizer) | Apache-2.0 |
| indic-nlp-library (normalisation, sentence splitting, script conversion) | MIT |
| pysbd (English sentence splitting) | MIT |
| babel (number / date / currency formatting) | BSD-3-Clause |
| fastapi, pydantic, starlette (in-memory API) | MIT / MIT / BSD-3-Clause |
| pywebview + pythonnet (desktop window) | BSD-3-Clause / MIT |
| Microsoft Edge WebView2 Runtime (preinstalled on Windows 11) | Microsoft licence, free to use and redistribute with apps |
| React, react-dom, react-router, i18next (web UI) | MIT |
| Noto Sans fonts (@fontsource) | OFL-1.1 |
| Dev-only, not shipped: pytest (MIT), sacrebleu (Apache-2.0), Vite/TypeScript/Tailwind build tools, Playwright for Python (Apache-2.0, UI smoke test) | permissive |
| Code ideas: ymoslem/DesktopTranslator | MIT |

Rejected for licence reasons: NLLB-200 (CC-BY-NC 4.0), fastText lid.176 (CC-BY-SA 3.0). The starter-kit data
(templates, customers, dictionaries, evaluation texts) is the organisers' and is used as provided.

## Limitations

See README "Limitations". In short: the glossary drafts still need native review
([evidence/native_check.md](evidence/native_check.md) lists the top 20 items), the safeguards are rule-based,
context covers only the measured ambiguous words, and the mobile app is not built.
