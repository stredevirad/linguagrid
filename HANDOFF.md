# HANDOFF — current state for whoever continues (Claude or Gemini). Brief: OVERNIGHT_PLAN.md (wins over CLAUDE.md)

**Updated:** 13 Dec 2026 07:35 IST

## Steps done
- STEP 1 Orient ✓ — baseline: full suite 224/224 green (154 s, NLLB). OFFICIAL_RULES.md written from
  Guidelines.docx (verbatim) + plan §1. DECISIONS.md created. DB backed up (data/backups/linguagrid-20261213-0732.db).
  Steps 2–6 had NOT been started before tonight (no MADLAD, no desktop app, fastText still in use).

## Step in progress
- STEP 2 (MADLAD swap). Sub-state: model files downloading into models/madlad400-3b-mt-ct2-int8/ (small files done;
  model.bin 2,949,874,427 bytes, sha256 df0eb5ec1b781e7d979493715d81ab5ddc5afc86ed4ea6b010658a10bf8227bf, resumable:
  `curl -sSL -C - -o model.bin https://huggingface.co/SoybeanMilk/madlad400-3b-mt-ct2-int8_float16/resolve/9e4271d719749689f9b5e885f8206de8727be126/model.bin`).
  `<2ml>` etc. are single SentencePiece pieces in spiece.model (checked).

## Broken
- nothing yet

## Next 3 actions
1. engine/backends/madlad_ct2.py + backend id in the TM cache key (pipeline.py `version`, line ~207).
2. Malayalam ZWJ-chillu → atomic-chillu post-fix + tests, bump postfix.RULES_VERSION.
3. When model.bin is complete: verify sha256, smoke test, tune threads → evidence/madlad_tuning.txt.

## Notes
- MADLAD peaks ~5 GB RAM at load: never run two model-loading processes at once.
- prepare_demo / bundle sync reuse existing targets upstream of the TM: changing the cache key alone will NOT
  re-translate the demo; a force/relocalize path is needed (Step 2.6).
