# LinguaGrid: submission summary (SolYield AI Hackathon 2026, Challenge 1)

An offline desktop app and Python module that translate English ↔ Malayalam and English ↔ Hindi (English ↔ Tamil
is the optional third pair) with IndicTrans2 distilled 200M (MIT) on the CPU. It has three parts:
- **Proposals** (Phase 1): starter-kit templates, exact totals, approved variants that are never overwritten, and a
  render with zero model calls.
- **Playground** (Phase 2): context-aware free-text translation with critical-information safeguards.
- **Packs**: language packs that can be installed and removed.

Start with [README.md](README.md) "For judges". Measurements are in [evidence/benchmark.md](evidence/benchmark.md).

## Compliance matrix ([OFFICIAL_RULES.md](OFFICIAL_RULES.md) section C)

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
| Phase 1 proposals (25) | `engine/proposals.py`, `server/proposal_routes.py`, `web/src/tabs/ProposalsTab.tsx`, `examples/`, `tests/test_t3_proposals.py` |
| Phase 2 quality (20) | `engine/api.py`, `engine/pipeline.py`, `engine/postfix.py`; outputs in `evidence/benchmark.md` |
| Phase 2 context (15) | `engine/context.py`, `packs/<l>/domains.json`; 33/33 contrast checks in `evidence/benchmark.md`, `evidence/context_contrast.md` |
| Critical information (10) | `engine/safeguards.py`; Playground Edit / Use-source fallback; 0 safeguard errors customized vs 10–32 baseline |
| Generalization (5) | General domain gets no rewrites; protected terms and IDs are kept in any text |
| Latency / size / memory (15) | `evidence/benchmark.md`: 72–146 ms median per short message, +523 MB, peak 1.17 GB |
| Packs / module (10) | `engine/packs.py`, `packs/`, Packs tab; `from engine.api import translate` |

## Limitations

See README "Limitations". In short: the glossary drafts still need native review, the safeguards are rule-based,
context covers only the measured ambiguous words, and the mobile app is not built.
