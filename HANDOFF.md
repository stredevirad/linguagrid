# HANDOFF — 13 Dec 2026 09:30 IST (EVENT_PLAN.md is the brief; OVERNIGHT_PLAN.md is obsolete)

Done:
- T1: IndicTrans2 200M backend, packs (packs/<locale>/ + engine/packs.py), engine/api.py translate(), tuning
  (beam 2, 6 threads), probes in evidence/.
- T2: per-pack domains.json (scripts/domain_seed.py seeds it once; packs re-imported into data/packs/installed),
  engine/context.py (senses, hints, ambiguity notes, ta target fix), engine/safeguards.py (numbers/sign/units/IDs/
  protected/negation/conditionals/direction/months, word-level cues), post-fix rule 8 (?), Indic->en unmasked
  (DECISIONS.md), baseline mode reports safeguard warnings, routes /api/v2/samples + /api/packs/{l}/files/{name} +
  /api/packs/{l}/install. UI: 3 tabs (Proposals placeholder, Playground, Packs) + Legacy toggle. Checked in Chrome.
  evidence/context_contrast.md (scripts/context_contrast.py) = §9 table + T04 in ml/hi/ta.
In progress: nothing.
Next: T3 Phase 1 proposals (engine/proposals.py renderer + Decimal totals + variant store + ProposalsTab.tsx).
Broken/known: glossary.json preferredTranslations drafts not yet filled (cut-list item for ta). Dates inside
  protected spans stay English in the output ("31 January 2027") - could be localized via Babel later.
