# LinguaGrid — offline translation & localization engine (SolYield AI Hackathon, Challenge 1, 13 Dec 2026)

> **Release cleanup (13 Dec 2026):** HANDOFF.md, GEMINI.md, OFFICIAL_RULES.md, SUBMISSION_STATUS.md, docs/WRITTEN_TEST_PREP.md and superseded evidence files (MADLAD/Arabic/Swahili probes and artefacts, most UI screenshots) were removed from the tree. Mentions of them below refer to the git history.

You are working on a hackathon entry. Read this file, then HANDOFF.md (current state), DECISIONS.md (judgment calls)
and OFFICIAL_RULES.md section C (the brief + rubric; it wins over this file). EVENT_PLAN.md (git-ignored, private)
holds the task list T1-T7 and time gates. notes/ (git-ignored) holds the obsolete pre-brief plans and the playbook.

## The brief in one screen (OFFICIAL_RULES.md C)
- Languages: English <-> Malayalam (required) and Hindi (required), both directions; Tamil optional (+1).
  Arabic/Swahili are NOT in scope (old code still knows them; the UI and docs do not offer them).
- Phase 1 (25 pts): proposal localization from the starter kit (sample_content/proposals/): one generic renderer,
  Decimal totals, enum labels by canonical ID, approved variants that are never overwritten, export/import JSON,
  render another customer with ZERO model calls, works with the model unloaded.
- Phase 2 (50 pts): free-text translate({text, sourceLanguage, targetLanguage, context}) -> {text, warnings, metrics};
  context must change the interpretation (T04 "The string is damaged": solar vs sewing vs none); general text must not
  get solar terms; critical-information safeguards (numbers + sign, units, IDs, protected terms, negation,
  conditions, direction words, dates) raise visible warnings with edit / use-source fallback.
- Latency/size/memory (15) and packs/module (10). Scored inference UNCACHED. No server-side inference.
- Evaluation texts (sample_content/evaluation) are SOURCES only: never feed the parallel target files or
  expectedChecks to inference, never hardcode a translation.

## Hard constraints
- Works with the network cable pulled. Nothing at runtime calls the internet. No paid APIs, no keys.
- Native Windows 11, Intel Core Ultra 5 125H, 16 GB RAM, CPU only. Python 3.11 + Node 20. pathlib.
- Every model/dependency allows commercial use + redistribution (THIRD_PARTY_LICENSES.md, scripts/licenses.py).
- NO server runs inference. The app is a desktop window (app_desktop.py, pywebview, `LinguaGrid.bat`): the engine runs
  in-process; the UI calls `window.pywebview.api.request(...)` which hands the call to the FastAPI app in memory
  (Starlette TestClient, no socket). `dev_server.bat` (uvicorn :8000) is a DEVELOPER TOOL ONLY.
- Never run two model-loading processes at once (16 GB RAM).

## Model: IndicTrans2 distilled 200M (MIT), CTranslate2, int8 on CPU
- Two assets, shared by all packs (packs/assets.json; downloaded by scripts/setup_models.py, pinned + SHA-256):
  en-indic = adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M @ ee04de9; indic-en = ...-indic-en-dist-200M @ 524aade.
  Loaded lazily per direction; `unload()` frees them (Packs/Proposals "Unload model").
- engine/backends/indictrans2_ct2.py: tokens = [src_tag, tgt_tag] + SentencePiece pieces; script unification
  (ml/ta are transliterated to Devanagari for the model and back; atomic chillus expanded first; danda -> "." for
  ml/ta). Beam 2, 6 threads (evidence/it2_tuning.md), decode length capped at 2x input + 16.
- Measured (evidence/benchmark.md): cold load 4.5-6.4 s for both after a reboot, +523 MB RSS, peak 1.17 GB;
  warm ~80-170 ms median per short sentence (final build, median of 3 runs).
- Rejected: NLLB-200 (CC-BY-NC licence), MADLAD-400 3B (5.2 GB peak RSS, ~1.2 s/sentence), M2M100 1.2B
  (21/85 placeholder markers survived; Malayalam/Tamil nonsense). Old weights are in _to_delete/.

## Architecture (Challenge 1 path)
```
engine/api.py          translate(request) - the module API (Phase 2); translate_texts() batches many short texts
engine/context.py      domain plan from packs/<locale>/domains.json: English sense pre-edits (en -> xx), English
                       post-edits "toEnglish" (xx -> en, cue word in the source), hints, ambiguity notes
engine/safeguards.py   source vs output checks -> warnings (error / warning / info)
engine/pipeline.py     localize_batch(): protect -> translate -> restore -> post-fix -> validate + retry ladder
                       (memory=False for everything scored; mask_values=False for Indic -> English)
engine/protect.py      placeholders, numbers+units (with sign), IDs (INV-03, DEMO-PV-1001) -> markers
engine/postfix.py      rules 1-17 (RULES_VERSION "17"): detokenise, danda, chillus, "?" restore, hyphens, stray
                       marker symbols/fragments, comma-read-as-colon, space after a sentence end, stray "Â", " | " / "′" for a comma, "− 5" -> "−5"
engine/repair.py       auto-repair before flagging: n-best (beam 4), meaning-preserving rewrites, clause split;
                       accepted only if every safeguard passes against the original source
engine/chunks.py       optional chunk mode: buffered fragments -> complete sentences translated in order
engine/proposals.py    Phase 1: renderer, Decimal totals, variant + dictionary store (data/proposals/)
engine/packs.py        PackManager: list / import (folder or zip, SHA-256 checked) / activate / remove
engine/locale_fmt.py   Babel number/date/currency formatting (Indian grouping)
server/event_routes.py /api/v2/translate, /api/v2/samples, /api/packs..., /api/model, /api/model/unload
server/proposal_routes.py  /api/proposals/...
web/src/tabs/          ProposalsTab, PlaygroundTab, PacksTab (+ legacy tabs behind the "Legacy" switch)
packs/<locale>/        pack.json (manifest), glossary.json + categories.json (kit), domains.json (ours, editable)
data/packs/installed/  installed copies (git-ignored); data/proposals/ variants + dictionaries (git-ignored)
examples/              committed example exports (ml + hi variant and dictionary)
```
Legacy (overnight build, not in scope, don't refactor): TM, glossary.csv, bundles, chat, documents, templates,
phone page. Their real-model tests are skipped "legacy, not in Challenge 1 scope" (tests/conftest.py LEGACY_SLOW).

## Phase 2 pipeline per sentence (engine/api.translate)
1 pack check (missing -> `pack_missing` warning, never a network call) · 2 sentence split · 3 context: rewrite an
ambiguous English word into the measured unambiguous phrase (solar: string -> "PV string", plant -> "solar power
plant", generation -> "electricity generation", grid export -> "export of electricity to the grid"; battery:
"the charge" -> "the battery charge level"; billing: charge -> fee; hint sewing: string -> thread; general: nothing)
· 4 protect (en -> xx only) with markers ZZNZZ then #N (81/84 and 78/84 survival, evidence/marker_survival_it2.txt)
· 5 translate (one batched call) · 6 restore, post-fix, Tamil target fix (சரம் -> ஸ்ட்ரிங் for PV string), localize
month-name dates · 7 validate + retry ladder (other marker style, then split = amber, then needs_review = red) ·
8 safeguards · 9 auto-repair of flagged sentences (engine/repair.py; badge "auto-repaired", else the warning
stays with Edit / Use source). xx -> en: toEnglish post-edits for technical domains. baseline=True = bare model,
safeguards only report. Precision set: eval/context_false_positives.jsonl must give 0 rule fires.

## Working rules for the coding agent
- After EVERY task: fast tests (`.venv\Scripts\python -m pytest -m "not slow"`), commit "event: Tn ...", push,
  overwrite HANDOFF.md (done / in progress / next / broken), log judgment calls in DECISIONS.md.
- Never delete user data (data/*.db, seed_tm.csv, glossary.csv, evidence/); move unwanted files to _to_delete/.
- Write files with non-ASCII text via the Write/Edit tools or Python; verify Indic text by code points.
- Never modify the starter kit (event_docs/, git-ignored); copy what you need.
- Boring, readable code with plain-English docstrings: the participant must explain it in a handwritten test.
- Reuse credit: ymoslem/DesktopTranslator (MIT), IndicTrans2 / IndicTransToolkit (MIT). No code from unlicensed or
  GPL/AGPL repos.
