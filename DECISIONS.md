# DECISIONS — judgment calls made without the user (one line each: time · decision · why · how to undo)

> **History log, not current docs.** Everything that mentions NLLB-200, MADLAD-400, M2M100, fastText, Arabic or Swahili below is pre-brief history (rejected models / legacy features). The current system is described in README.md and docs/HOW_IT_WORKS.md.

- 13 Dec 07:25 · The "overnight" run actually started at 07:25 IST (clock checked with `date`), ~1 h before the
  hackathon starts. Working on past 08:30 in the plan's never-cut order (Step 2 → 3 → 4.1–4.4 → 7.3), with
  MORNING_BRIEF.md kept current at every step end · the plan says compliance first and the 12-hour build allows it ·
  stop the agent at any time; every step is its own commit.
- 13 Dec 07:30 · R1/M1/M2/M3 were never run (git log ends at "Wrap-up … prepare_demo.py", no MADLAD/desktop code) →
  Steps 2–6 all start from scratch · checked code, not just commit messages · n/a.
- 13 Dec 07:30 · Committed `Guidelines.docx` (official rules source) but NOT the playbook PDF
  ("SolYield Hackathon Playbook … .pdf"): it is personal strategy text and the repo may go public for submission ·
  `git add` it if you want it in the repo.
- 13 Dec 07:31 · `.gitignore` gained `data/backups/` and `_to_delete/` (the old `data/*.db` rule did not cover
  `data/backups/*.db`) · remove the two lines.
- 13 Dec 07:31 · DB backed up to `data/backups/linguagrid-20261213-0732.db` before the cache-key change · copy it back
  over `data/linguagrid.db` to undo Step 2's TM changes.
- 13 Dec 07:26 · MADLAD downloaded with plain `curl -C -` (resumable HTTPS, no new dependency) from revision
  `9e4271d719749689f9b5e885f8206de8727be126`; `scripts/setup_models.py` will do the same in Python with sha256
  checks · pinning a commit hash means the files can never change under us.
- 13 Dec 07:45 · MADLAD threads: default `min(8, CPU cores)` (measured 8 > 6 > 4, 12 no better; evidence/madlad_tuning.txt),
  `LINGUAGRID_THREADS` overrides · the 3B model is memory-bound so more cores help, unlike NLLB · set the env var.
- 13 Dec 07:40 · Machine-TM key = glossary hash + post-fix version + model id (`madlad400-3b@9e4271d`), no schema
  change · NLLB machine answers can never be reused; human entries (no key) still win · revert engine/pipeline.py
  `machine_tm_version`.
- 13 Dec 07:40 · New `scripts/prepare_demo.py --relocalize` (re-translates bundle + templates; human TM still wins) ·
  needed because bundle sync reuses saved targets upstream of the TM · n/a.
- 13 Dec 08:12 · Re-localized the LIVE DB directly (no separate run on a copy first) · time; the 07:32 backup
  (data/backups/linguagrid-20261213-0732.db) is the safety net · copy the backup back.
- 13 Dec 08:10 · Two slow tests asserted NLLB's specific raw mistakes; rewritten with MADLAD's measured raw mistakes
  (hi उपज, ar نبات, sw mazao, ta மலம் "faeces" for soiling, "generation" → human generation in hi/ml/ta/sw); the
  {site_name}/kWh test now checks full mode (raw MADLAD keeps them) · plan 2.7 · git history.
- 13 Dec 07:50 · Phone pack is written to `data/phone-pack/` (git-ignored), not `web/dist/phone-pack/` as the plan
  said · `npm run build` empties web/dist and would wipe it; serve_phone.py maps /phone-pack/ to that folder · change
  DEFAULT_OUT in scripts/export_phone_pack.py.
- 13 Dec 07:50 · `run.bat`/`run.sh` renamed `dev_server.bat`/`.sh` with a "DEVELOPER TOOL ONLY" header; the submitted
  launcher is `LinguaGrid.bat` (desktop) + `PhoneServer.bat` (static) · rules forbid an inference server · git mv back.
- 13 Dec 07:50 · Desktop bridge uses Starlette's TestClient over the unchanged FastAPI app (in-memory ASGI, no
  socket). Document upload through the bridge returns only when the translation is finished (TestClient runs the
  background task inside the call); the UI simply waits · keeps every route and test unchanged · n/a.
- 13 Dec 08:15 · fastText removed: en/sw tie-break is now "word shape" (≥85% of words end in a vowel → sw) and a
  single Swahili-list word inside English-shaped text no longer makes it Swahili · CC-BY-SA licence doubt + it
  misread Swahili anyway · git history of engine/detect.py.
- 13 Dec 08:16 · Moved to `_to_delete/` (git-ignored; delete by hand): models/nllb-200-distilled-600M-int8/,
  models/lid.176.ftz, engine/backends/nllb_ct2.py (also removed from git; history keeps it).
- 13 Dec 08:29 · Fresh-clone rehearsal ran the setup.bat steps one by one (same commands, from Git Bash) instead of
  double-clicking setup.bat, so each step could be timed and the eval could keep the only model slot · setup.bat is
  a straight list of those commands · run `setup.bat --offline-models <dir>` in a new clone to check the .bat itself.
  Times: clone 0:10, venv+pip (lock) 3:33, npm ci+build 0:51, model copy+sha256 0:13, fast tests 229 passed 2:03.
- 13 Dec 08:45 · Event brief released; OVERNIGHT_PLAN.md obsolete (user). The MADLAD eval was stopped before
  finishing. eval/results.json (committed in 7d9fa39) and evidence/eval_report.md held DRY-RUN numbers from a fake
  backend: both moved to `_to_delete/dry_run/*.DRY_RUN_NOT_REAL.*` and results.json removed from git, so no fake
  number can be submitted. (Git history of 7d9fa39 still has the file; HEAD and Source_Code.zip will not.)
- 13 Dec 08:45 · EVENT_PLAN.md, event_docs/, the playbook PDF and notes/ added to .gitignore (not committed) until
  the user decides what may be public · undo: remove those .gitignore lines.
- 13 Dec 08:55 · EVENT_PLAN T1: IndicTrans2 distilled 200M (MIT, adalat-ai CT2 repos pinned ee04de9 / 524aade,
  sha256 of all 12 files in scripts/setup_models.py) replaces MADLAD. models/madlad400-3b-mt-ct2-int8 and
  engine/backends/madlad_ct2.py moved to `_to_delete/` (delete by hand). DB backed up to
  data/backups/linguagrid-20261213-0846-pre-it2.db (TM key changes: new model id + RULES_VERSION 7).
- 13 Dec 09:00 · Script unification lives inside the backend (pipeline stays language-agnostic). Measured:
  indicnlp's transliterator leaves Malayalam atomic chillus (U+0D7A-0D7F) and the danda unmapped → chillus are
  expanded to consonant+virama before ml→Devanagari; danda → "." and native digits → 0-9 after Devanagari→ml/ta.
  This is part of the model recipe, so the raw baseline gets it too; detokenise is a post-fix (customized only).
- 13 Dec 09:05 · Marker styles are per backend. IndicTrans2 (evidence/marker_survival_it2.txt, 12 sentences × ml/hi/ta):
  ZZ0ZZ 81/84, #0 78/84, [0] 68/84, <ID0> 0/84, {0} 18/84 → primary ZZNZZ, retry #N. Default for other backends
  stays [N] then ZZNZZ. Rung name "zz_retry" kept for compatibility (means "second marker style").
- 13 Dec 09:05 · Protect: codes now allow several hyphenated parts (DEMO-PV-1001), and a sign belongs to a number with
  a unit (-2.5 kW). Bare numbers stay unprotected (more markers = more chances to drop one); the T2 safeguards check
  them instead.
- 13 Dec 09:10 · Packs: distributable packs/<locale>/ (from the starter kit + pack.json built by scripts/build_packs.py),
  installed copies in data/packs/installed/ (git-ignored), state in data/packs/state.json. Remove backs the pack folder
  up to data/packs/removed/ and never touches proposals/dictionaries; a model asset is deleted only with
  remove_unused_assets=True and no other installed pack needing it (UI never passes True).
- 13 Dec 09:10 · Arabic/Swahili stay in engine/langs.py as data (legacy tabs/tests use them) but no pack, no model:
  IndicTrans2Backend raises a clear error for them. Starter-kit Swahili texts are not copied into sample_content/.
- 13 Dec 09:12 · setup.bat steps 5/6 changed: prepare_demo (legacy bundles) and export_phone_pack (legacy phone page)
  replaced by "install language packs" and a Phase 1 sample-data check. The legacy scripts still exist.

## 13 Dec (T2, ~09:30) — context engine + safeguards
- Phase 2 context uses per-pack `domains.json` (senses = English pre-edits measured in evidence/context_probe_it2.txt,
  hint senses e.g. sewing, ambiguous-word notes, target replaces, safeguard cue lists). The legacy data/glossary.csv
  rewrites are NOT used in Phase 2 (they were tuned for NLLB/MADLAD and conflict, e.g. "solar power plant" -> "solar site").
- General text gets no senses at all (generalization rubric line). Without a domain, ambiguous words get an info note.
- Indic -> English: values are NOT masked (mask_values=False, no extra_protect). Measured: ml/hi -> en baseline kept
  every number/ID on T01-T05, while masking caused a fallback_split on T01 ml (word salad) and lost the "if" in T05 ml.
  The safeguards still compare every number/ID/protected term afterwards and warn.
- Safeguard cue matching is word-level (Hindi न must not match उत्पादन); "-x" suffix cues for ml/ta verb endings,
  "!w" exclusions (ml അല്ലെങ്കിൽ = "or").
- max_decoding_length capped at 2x input tokens + 16 (a confused retry cannot run to 256 tokens).
- Post-fix rule 8: restore a dropped final "?" (measured in ml/hi). detokenise also joins English clitics ("What 's").

## 13 Dec (T5/T6, ~10:00) — benchmarks, docs
- Benchmarks (scripts/benchmark.py): short messages = every sentence of the T01-T05 SOURCE files (16 per English
  side), passages = the 5 files whole, 3 repeats each, context = the sample's suggested context. One untimed warm-up
  per direction; every timed run asserts cached=false and coldStart=false. Cold init is measured separately with a
  fresh backend (OS file cache warm: 1.2 s/model; after reboot 4.5-6.4 s for both, evidence/it2_tuning.md).
  Memory via scripts/memory.py (Windows GetProcessMemoryInfo) - no psutil dependency added.
- A user-protected date ("31 January 2027" in protectedTerms) is kept verbatim; localize_dates only rewrites month
  dates the user did not protect (the benchmark showed protected_missing errors otherwise).
- verify_offline.py rewritten for Challenge 1 (Phase 2 in 4 directions, T04, Phase 1 render with the model unloaded,
  pack removal on a temp copy). The legacy checks (chat, documents, phone pack export) were dropped from it.
- Pre-event docs that describe MADLAD/Arabic/Swahili/legacy features (PITCH, QA_PREP, MORNING_BRIEF, eval/README)
  moved to _to_delete/docs_pre_event/ (git-ignored, not deleted). README / SUBMISSION / HOW_IT_WORKS / DEMO rewritten.

## 13 Dec (round 2, ~13:30) - unseen text, engine only
- 13 Dec 13:30 · ALL-CAPS English is sentence-cased for the model (acronym keep-list, digits, protected terms) · the
  model read capitals as names ("INVERTER" -> investor) · remove normalize.sentence_case from normalize.prepare.
- 13 Dec 13:30 · CamelCase words are protected as brands in en -> xx (SolYield stays Latin) · the model transliterated or
  misspelled it · drop "brand" from protect.PROTECT_PATTERNS. A brand written in capitals ("SOLYIELD") is still not
  recognised.
- 13 Dec 13:40 · Paragraph latency target (500 ms) not met for en -> xx (~1.9 s for 259 words); not chasing it with beam 1
  (measured worse) or smaller batches (measured slower). Chunk mode gives the first sentence in ~0.2 s.
