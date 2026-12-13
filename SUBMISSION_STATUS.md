# Submission status: FINAL (13 Dec 2026, 15:40 IST)

| | |
|---|---|
| Zip | `exports/Source_Code.zip` (git-ignored; built with `git archive --format=zip -o exports/Source_Code.zip HEAD`) |
| Commit | Source_Code.zip is built from the HEAD of main at submission time (SHA given in the submission form). Tag submission-final (d9106e8) marks the code freeze; later commits change only docs/status files. |
| Status | **FINAL** |

**Verified in a clean folder (`C:\hack\verify_final`, no links):** the zip was extracted, the models were copied in
(1.71 GB, a real copy), `npm ci` + `npm run build` in web/, `python -m engine.packs install-defaults` (ml, hi, ta
active), fast tests **554 passed**, `scripts\verify_offline.py` **OFFLINE OK - no inference server** (0 blocked network
attempts, 0 server sockets). In the repo the same commit passed the slow suite (96 passed, 17 legacy skips) and
`scripts\ui_smoke.py` (47/47, 0 console errors).

**Contents:** source (engine/, server/, web/ without node_modules or dist, app_desktop.py), language packs
(packs/), starter-kit inputs (sample_content/), tests/, scripts/, eval/, evidence/, examples/, docs, setup
scripts. Checked absent: notes/, _to_delete/, EVENT_PLAN.md, OVERNIGHT_PLAN.md, PROMPTS.md, any .db, .env, .pdf,
model weights (.bin), models/, node_modules, data/proposals and installed packs. The models are downloaded by
`setup.bat` (SHA-256 pinned).

**Headline numbers (evidence/benchmark.md, median of 3 runs):** short message median en → ml 153 ms, ml → en 87,
en → hi 170, hi → en 82 (engine overhead 3.5-7 ms); typical 60-66-word paragraph 0.36-1.1 s; +523 MB RAM, peak
1.17 GB; safeguard errors baseline 5-16 → 0 per direction; context contrast 33/33, 64/64 term cases, 0/102 false
fires; 325 unseen-style inputs in 6 directions, 0 safeguard errors.

Earlier: candidate 1 (12:16, commit ab4b30a, SHA-256 2d80d1a3...) is superseded.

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
- **Commit SHA:** the HEAD of main at submission time (given in the form); tag `submission-final` (d9106e8) marks the code freeze.
- **Hardware tested:** Intel Core Ultra 5 125H, 16 GB RAM, Windows 11, CPU only, no GPU.
- **Offline:** yes; nothing at runtime calls the internet and no server runs inference (scripts/verify_offline.py).
- **Tests:** 554 fast + 96 real-model tests; GUI smoke 47/47.

## Risks

- The repository is private: judges need access, or the zip is the submission.
- Setup needs internet once (pip, npm, 1.7 GB of models). Offline copy: `setup.bat --offline-models D:\models`.
- The glossary and label drafts are not reviewed by a native speaker (evidence/native_check.md, 20 items).
- Latency depends on machine load: the final runs were 6-21% slower than the morning run with the bare model
  equally slower (engine overhead unchanged). The < 500 ms paragraph target is missed for English → Indic.
- The safeguards are rule-based; a fluent meaning shift outside their checks ("decrease by" vs "to") is not caught.
- The mobile app is a documented path only (docs/MOBILE_INTEGRATION.md).
