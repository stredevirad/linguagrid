# HANDOFF — 13 Dec 2026 09:05 IST (EVENT_PLAN.md is the brief; OVERNIGHT_PLAN.md is obsolete)

Done: STEP A/B; T1 core — IndicTrans2 200M backend (engine/backends/indictrans2_ct2.py: lazy per direction, unload(),
script unification with chillu/danda fixes), setup_models.py (2 assets pinned + sha256, verified), packs
(packs/<locale>/ + packs/assets.json via scripts/build_packs.py; engine/packs.py list/import/activate/remove + CLI),
engine/api.py translate() (memory=False, metrics), server/event_routes.py (/api/v2/translate, /api/packs, /api/model),
post-fix rule 7 detokenise, marker styles per backend (IT2: ZZ then #), tuning (beam 2, 6 threads,
evidence/it2_tuning.md), marker + context probes (evidence/*_it2.txt). 258 fast tests pass.
In progress: slow-test suite on IndicTrans2 (old MADLAD raw assertions will fail -> rewrite or skip as legacy).
Next: T2 — packs/<locale>/domains.json (senses measured in evidence/context_probe_it2.txt), engine/context.py senses +
target replaces + ambiguity warnings, engine/safeguards.py, glossary drafts, Playground tab + 3-tab nav (Proposals,
Playground, Packs; legacy toggle).
Broken: nothing known. Not done from T1: final-"?" post-fix (IT2 drops it in ml/hi).
