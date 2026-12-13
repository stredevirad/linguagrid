# HANDOFF — 13 Dec 2026 08:31 IST

Steps done: 1, 2, 3 (code, tests, verify_offline PASS), 4.1-4.3, 4.5 (hardware_profile.md), 6 (all docs).
In progress:
- Step 5: `eval/run_eval.py` running in background since 08:23 (chain2). evidence/eval_report.md currently holds a
  DRY-RUN placeholder until it finishes - do not cite those numbers.
- Step 4.4: fresh clone at %LOCALAPPDATA%\Temp\lg_fresh (git clone 08:29); venv + pip install -r requirements-lock.txt
  + npm ci/build running. Next there: setup_models.py --offline-models C:\hack\linguagrid\models\madlad400-3b-mt-ct2-int8,
  then prepare_demo + export_phone_pack + fast tests.
- Step 3.7: GUI window (LinguaGrid.bat) not yet opened - waits for eval (never two model processes).
Broken: nothing known. verify_offline: "OFFLINE OK - no inference server".
Next 3 actions: (1) when eval finishes, write eval/README.md + README "Measurable improvements" table;
(2) finish fresh-clone rehearsal and record times in DECISIONS/hardware_profile; (3) Step 7 final verification +
MORNING_BRIEF.md.
