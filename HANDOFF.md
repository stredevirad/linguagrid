# HANDOFF - 13 Dec 2026 ~10:15 IST (EVENT_PLAN.md is the task list; OVERNIGHT_PLAN.md is obsolete)

Done (all committed + pushed):
- T1 IndicTrans2 200M backend, packs + manifests, engine/api.translate(); T2 context engine (domains.json),
  safeguards, Playground + Packs tabs (3-tab UI + Legacy toggle); T3 Phase 1 proposals (engine/proposals.py, routes,
  Proposals tab, examples/); review fixes (localized dates, post-fixes, lazy placeholders); glossary drafts.
- T4 docs/MOBILE_INTEGRATION.md (Packs UI was done in T2).
- T5 scripts/benchmark.py -> evidence/benchmark.md + .json: warm uncached median 72-146 ms per short message,
  cold 1.2 s/model (cache warm), +523 MB, peak 1.17 GB, safeguard errors baseline 10-32 -> 0 in all 6 directions,
  context contrast 33/33.
- T6 README "For judges" (model URLs/revisions/SHA-256, results, architecture, model choice, limitations,
  Background IP & AI-use disclosure), SUBMISSION.md, DEMO.md (5-min video script), docs/HOW_IT_WORKS.md,
  docs/WRITTEN_TEST_PREP.md (25 Q&A), THIRD_PARTY_LICENSES (IndicTrans2 rows), verify_offline.py for Challenge 1
  (evidence/verify_offline.txt: OFFLINE OK).
Tests: fast 295 passed; slow 20 passed + 17 skipped (legacy).
- T7 freeze: OVERNIGHT_PLAN.md, PROMPTS.md and the playbook PDF moved to git-ignored notes/ (the default; the user
  has not answered). They are still in the pushed git HISTORY - purging needs a history rewrite + force push, which only
  the user should decide. Source_Code.zip = `git archive --format=zip -o exports/Source_Code.zip HEAD` of the commit
  that contains this file (the final SHA is `git log -1`). Checked: the zip has sample_content, packs, examples, lock
  files; it has no EVENT_PLAN/notes/_to_delete/event_docs/models/db and no email; the fast tests pass inside the
  extracted zip (295). Any later commit -> rebuild the zip and take the new SHA.
In progress: nothing.
Next (optional, before 18:30): the user clicks through LinguaGrid.bat and records DEMO.md; native review of the drafts.
Broken/known: glossary/label drafts need native review (evidence/glossary_review_pending.md); T01 ml "decrease by 20%"
  -> "to 20%" is not caught by any safeguard; the desktop window itself has not been clicked through by a person
  today (app_desktop.py --check passes) - run LinguaGrid.bat once before recording.
