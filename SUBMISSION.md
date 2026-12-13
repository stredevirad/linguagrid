# LinguaGrid — submission summary (SolYield AI Hackathon, Challenge 1)

LinguaGrid is an offline translation and localization engine for SolYield's world (solar sites, inverters, service
requests, weekly reports, AMC quotes) in English, Hindi, Malayalam, Tamil, Arabic and Swahili. It ships as a desktop
app (`LinguaGrid.bat`) with the model running in-process on the CPU, plus a static "phone pack" for the field app.

## Compliance matrix

Rules from [OFFICIAL_RULES.md](OFFICIAL_RULES.md) (Guidelines.docx + Challenge 1 text + 12 Dec announcement).

| # | Rule | How we comply | Evidence |
|---|---|---|---|
| 1 | "All translation … run on the local device. No remote inference, proprietary AI engines or paid inference APIs." | MADLAD-400 3B (open weights) runs in the app process via CTranslate2 on the CPU. No API keys anywhere. | `engine/backends/madlad_ct2.py`; `evidence/verify_offline.txt` |
| 2 | "The submitted application must work after external network access is disabled." | Everything (model, packages, fonts) is local after setup. `verify_offline.py` blocks every non-local connection inside the process, records any attempt, and runs the whole demo through the desktop bridge: 0 attempts. web/dist has no CDN URL. | `scripts/verify_offline.py` → `evidence/verify_offline.txt`; `scripts/offline_check.py` |
| 3 | "A local static file server is allowed, but it must not execute AI inference." | The desktop window gets its page from pywebview's static file server (127.0.0.1); every API call goes through `window.pywebview.api.request` → `DesktopApi.request` → the FastAPI app **in memory** (no socket). verify_offline records bind/listen: 0 server sockets in the engine process. The phone server (`scripts/serve_phone.py`, stdlib) serves files only and does not import the engine. `dev_server.bat` (HTTP API) is labelled developer-only. | `app_desktop.py`; `tests/test_desktop.py` (`test_bridge_opens_no_listening_socket`, `test_phone_server_never_imports_the_engine`, `test_phone_server_serves_files_and_nothing_else`) |
| 4 | "Models, voice assets and dependencies must permit the intended commercial use and redistribution." | MADLAD-400 weights Apache-2.0; ct2 conversion MIT; fonts OFL; all Python/npm packages listed with licences, generated offline. NLLB-200 (CC-BY-NC) and fastText lid.176 (CC-BY-SA) were removed on 13 Dec. | `THIRD_PARTY_LICENSES.md` (`scripts/licenses.py`) |
| 5 | "Download models and runtime assets in advance." | `setup.bat` downloads once (model pinned to a Hugging Face commit, sha256 per file) or copies from a folder (`--offline-models`). | `scripts/setup_models.py` |
| 6 | "Reproducible offline application for evaluation on the common judging hardware." | One setup command, pinned versions (`requirements-lock.txt`, `package-lock.json`), idempotent, ends with the offline check. Fresh-clone rehearsal recorded. | `setup.bat` / `setup.sh`; `evidence/hardware_profile.md` |
| 7 | "Improve results through glossaries, translation memory, placeholder protection, … preprocessing" | Exactly our pipeline: glossary rewrites/DNT/replace rules, exact + pattern translation memory, `[N]` protection with a retry ladder, measured post-fixes. | `engine/pipeline.py`; CLAUDE.md "Pipeline" |
| 8 | "Fine-tuning earns credit only when it delivers measurable improvements" | We do not fine-tune. We measure the pipeline against the raw model with memory disabled. | `eval/run_eval.py` → `evidence/eval_report.md` |
| 9 | Open-source model requirement (12 Dec) | MADLAD-400 is an open-weights Apache-2.0 model; our code is in this repo. | `THIRD_PARTY_LICENSES.md` |

## Features mapped to Challenge 1

| Challenge asks for | LinguaGrid |
|---|---|
| Application interfaces | App UI strings tab: i18next/React Native JSON, keys never translated, incremental sync (only new/changed keys go to the model), inline edits saved as human memory, phone mock incl. Arabic RTL, per-language JSON export |
| Chatbot conversations | Chat tab: technician (English) ↔ site owner (auto-detected ml/hi/ta/ar/sw), original under each message, one-click replay |
| Static content | Translate tab (+ Compare raw / no_glossary / full) and Documents tab (HTML, Markdown) |
| Forms, reports, proposals | Templates tab: weekly solar health report, maintenance quote, service request form |
| Save reusable templates | Localize once, then "Fill" any number of times with no model call; Indian lakh grouping, KSh, Arabic-Indic digits, bidi-safe Arabic values |
| Preserve formatting | Placeholder/tag/number protection with validation; DOCX run formatting, tables, RTL; HTML tags; Markdown |
| Customize | Glossary editor (DNT / rewrite / replace rules) and translation-memory editor; human edits win |
| Android / iOS (React Native) | Phone pack: static i18next bundles per language (`data/phone-pack/bundles/<lang>.json`) + a PWA page that works offline after unplugging |

## Limitations (honest list)

- ~1.2 s per sentence on a laptop CPU (3B model). Memory, pattern memory and templates make repeated content
  instant; new long documents take minutes.
- Arabic and Swahili were not reviewed by a native speaker. Malayalam, Hindi and Tamil were (seeded corrections).
- The phone shows pre-localized content; it does not translate on-device.
- No Expo app was built; the phone pack is the integration point.

## Roadmap

On-device Android translation with a smaller commercial-friendly model, an Expo app consuming the phone pack,
native review for Arabic/Swahili, glossary mining from SolYield documents.
