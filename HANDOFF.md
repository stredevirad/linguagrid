# HANDOFF — current state for whoever continues (Claude or Gemini). Brief: OVERNIGHT_PLAN.md (wins over CLAUDE.md)

**Updated:** 13 Dec 2026 08:25 IST. Run started 07:25 (not overnight). Judgment calls: DECISIONS.md.

## Steps done
- STEP 1 ✓ (OFFICIAL_RULES.md, DECISIONS.md, DB backup data/backups/linguagrid-20261213-0732.db).
- STEP 2 code ✓: engine/backends/madlad_ct2.py is the default and only backend (NLLB moved to _to_delete/);
  model id in the machine-TM key (pipeline.machine_tm_version); ml ZWJ-chillu → atomic post-fix (RULES_VERSION 6);
  setup_models.py downloads/copies MADLAD with sha256 (rev 9e4271d…); prepare_demo.py --relocalize; threads
  default min(8, cores) (evidence/madlad_tuning.txt). Slow suite on MADLAD: 34/34 after fixing 2 NLLB-specific tests.
- STEP 3 code ✓ (not yet GUI-verified): app_desktop.py (pywebview + in-process TestClient bridge), web/src/api.ts
  bridge, Documents download via base64, /m reads /phone-pack/pack.json only, scripts/export_phone_pack.py
  (→ data/phone-pack/), scripts/serve_phone.py (stdlib static server; test proves it imports no engine),
  LinguaGrid.bat / linguagrid.sh / PhoneServer.bat; run.bat → dev_server.bat (dev only). tests/test_desktop.py 6/6.
  scripts/verify_offline.py (whole demo through the bridge, network blocked, bind/listen recorded).
- STEP 4.1 ✓: fastText removed (detect.py word lists + word-shape tie-break, tests added), requirements updated,
  pywebview 6.2.1 pinned, lock regenerated.

## Step in progress
- Background chain (scratchpad chain.sh): probe_markers_madlad → compare_modes → prepare_demo --relocalize (LIVE DB)
  → export_phone_pack → verify_offline. Results land in evidence/marker_survival_madlad.txt,
  evidence/compare_modes.txt, evidence/verify_offline.txt.

## Broken / not done
- GUI window not launched yet (Step 3.7). CLAUDE.md/README/docs still describe NLLB (Steps 2.9 / 6).
- Not done: evidence/ml_review_pending.md (2.8), THIRD_PARTY_LICENSES.md (4.2), setup.bat/sh (4.3),
  fresh-clone rehearsal (4.4), hardware_profile.md (4.5), Step 5 eval, Step 6 docs, Step 7.

## Next 3 actions
1. When the chain finishes: check verify_offline passes; write evidence/ml_review_pending.md from the live DB.
2. Launch LinguaGrid.bat once; then THIRD_PARTY_LICENSES.md + setup.bat/setup.sh + fresh-clone rehearsal.
3. Update CLAUDE.md (model, desktop app, detection), then Step 5 eval.

## Notes
- MADLAD: ~1.2 s/sentence batched, ~3 s single, peak 5.2 GB RAM at load, 2.9 GB steady. Never run two model
  processes at once.
