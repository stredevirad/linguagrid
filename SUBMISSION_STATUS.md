# Submission status: candidate 1 (13 Dec 2026, 12:16 IST)

| | |
|---|---|
| Zip | `exports/Source_Code.zip` (git-ignored; rebuild with `git archive --format=zip -o exports/Source_Code.zip HEAD`) |
| Size | 9,137,113 bytes (418 files) |
| SHA-256 | `2d80d1a322d836cc9af7591d918fa2509d0569d036899f7f52d6158403e42687` |
| Commit | `ab4b30a` (main). This file was committed after the zip, so it is not inside it |
| Status | **candidate 1**, not final. The final zip, its SHA-256 and the `submission-final` tag come at the 17:00 re-freeze |

**Verified in a clean folder:** the zip was extracted to a temp folder, `models\` linked to the downloaded models
and `web\node_modules` to the installed packages (no internet), then `npm run build`, `python -m engine.packs
install-defaults`, fast tests **532 passed**, `scripts\verify_offline.py` **OFFLINE OK - no inference server**
(0 blocked network attempts, 0 server sockets).

**Contents:** source (engine/, server/, web/ without node_modules or dist, app_desktop.py), language packs
(packs/), starter-kit inputs (sample_content/), tests/, scripts/, eval/, evidence/, examples/, docs, setup
scripts. Checked absent: notes/, _to_delete/, EVENT_PLAN.md, OVERNIGHT_PLAN.md, PROMPTS.md, any .db, .pdf, model
weights (.bin), data/proposals and installed packs. The models are downloaded by `setup.bat` (SHA-256 pinned).

## Pre-filled form answers

- **Project name:** LinguaGrid
- **One line:** An offline desktop translator and Python module for solar-company content (English ↔ Malayalam,
  Hindi, Tamil) that picks the right meaning from context, protects numbers, units and IDs, auto-repairs or flags
  any sentence where critical information changed, and localizes proposals with exact totals and no model at
  render time.
- **Languages:** English ↔ Malayalam and English ↔ Hindi (both directions, required); English ↔ Tamil (optional).
- **Models and licences:** IndicTrans2 distilled 200M en-indic + indic-en (AI4Bharat, MIT), CTranslate2
  conversions by adalat-ai (MIT), run with CTranslate2 (MIT) int8 on the CPU. Full list: THIRD_PARTY_LICENSES.md.
- **How to run:** `setup.bat` once with internet (Python 3.11 + Node 20: packages, web build, models with SHA-256
  check, language packs), then `LinguaGrid.bat` with the network off. Checks:
  `.venv\Scripts\python scripts\verify_offline.py`, `.venv\Scripts\python scripts\benchmark.py`.
- **Repository:** https://github.com/stredevirad/linguagrid (private: add the judges as collaborators or attach the zip).

## Risks

- The repository is private: judges need access, or the zip is the submission.
- Setup needs internet once (pip, npm, 1.7 GB of models). Offline copy: `setup.bat --offline-models D:\models`.
- The glossary and label drafts are not reviewed by a native speaker (evidence/native_check.md, 20 items).
- Latency numbers depend on machine load: a check run during a Windows Defender scan was up to 18% slower for
  ml → en, with the bare model equally slower (evidence/benchmark_candidate1_run2.md).
- The safeguards are rule-based; a fluent meaning shift outside their checks ("decrease by" vs "to") is not caught.
- The mobile app is a documented path only (docs/MOBILE_INTEGRATION.md).
