# HANDOFF - 13 Dec 2026 (autonomous round U1-I5 + FREEZE; Kirito busy all day)

Freeze procedure (unchanged from T7): Source_Code.zip = `git archive --format=zip -o exports/Source_Code.zip HEAD` of
the final commit; check it has no notes/, EVENT_PLAN/OVERNIGHT_PLAN/PROMPTS/playbook, *.db, models; extract to a temp
folder and run the fast tests + verify_offline there. Any later commit -> rebuild the zip and take the new SHA.

## Done today (all committed + pushed)
- U1 (10:16-10:30) GUI click-through: `scripts/ui_smoke.py` drives the real web/dist in the installed Edge
  (Playwright, dev-only) with the pywebview bridge injected and routed into an in-process DesktopApi on a temp copy
  of the data (no server for the API; real data/ untouched). 45 steps ALL PASS, 0 console errors, 0 failed requests:
  evidence/ui_smoke/report.md + one PNG per step. `scripts/desktop_smoke.py` opened the REAL pywebview window and ran
  one en->hi translation through window.pywebview.api.request (evidence/ui_smoke/desktop_window.txt). No S24 attached
  (adb devices empty) -> phone screenshots skipped.
  Fixed: Packs row of a removed pack said "available" -> "not installed · ready to install"; Playground now names
  every pack that is not installed / inactive / missing model files.

- U2 (10:27-10:40) glossary + label self-review -> evidence/glossary_review.md (term / old / new / back-translation /
  confidence / reason, "For native review after the event"). 9 ml + 9 hi glossary.json terms fixed (soiling = soil,
  derating = temperature drops, commissioning = commission, preventive = defence ...), status `ai-reviewed` / `draft`.
  Reviewed mountingType + serviceFrequency labels are pack seeds (serviceId stays engine-drafted). Kit-template bugs
  fixed at the cause: "Dear {{customerName}}," -> "{{customerName}}®" (marker spacing + post-fix rule 10 + safeguard
  `symbol_added`), ml "further operation" = surgery, Subtotal, Line total, Proposal reference, preventive maintenance,
  soiling, temperature derating (domains.json senses, ml + hi, general untouched). New info note `term_not_used`
  (glossary.json preferred translation not used, non-general domains). Context contrast 33/33, fast tests 297.

- I1 (10:40-10:52) stress set: eval/hidden_like.jsonl (160 new inputs, 4 directions, native + code-mixed ml/hi,
  general texts), scripts/hidden_like.py, evidence/hidden_like_report.md. Inputs with a safeguard error 18 -> 0, no
  general-text leaks. 9 systematic causes fixed (Indic->en value masking XX_EN_KINDS, day-month dates, comma read as
  colon, money trailing comma, 5 safeguard cue gaps). Fast tests 300.

- I2 (10:53-11:00) auto-repair before flagging: engine/repair.py (n-best at beam 4 via CTranslate2 num_hypotheses ->
  meaning-preserving rewrites unless->except when / if..not, do-not..until->before -> clause split), only for
  sentences with a meaning/value error or warning; accepted only if every safeguard passes against the ORIGINAL
  source. metrics.autoRepaired / repairAttempts / repairMs; segment.repair {method, fixed, before}; Playground shows a
  green AUTO-REPAIRED line + "n sentence(s) auto-repaired". tests/test_i2_repair.py (incl. the brief's "unless"
  sentence, real model, ml + hi). Benchmark rerun to evidence/benchmark_i2.md: no clean-latency regression (short
  medians en-ml 137.8, ml-en 68.8, en-hi 120.0, hi-en 64.2 ms vs 137.2/72.3/146.2/77.8 this morning), peak RSS
  1170 MB, 33/33 contrast, T01-T05 need 0 repairs.

- I3 (11:01-11:20) broader context, BOTH directions: 17 terms (load, trip, fault, panel, array, string, meter, net
  metering, breaker, earth/ground, cell, discharge, capacity, charge, bill/credit, service, ticket).
  en->xx: new English sense pre-edits in packs/ml|hi domains.json (rewrite may use \1 groups; guards for verb/unit/
  control panel/ground-mounted/fault code/trip to ...). xx->en: NEW "toEnglish" list in domains.json - English
  post-edits per domain, fired only when the source has the cue word (hi भार -> weight -> load; ml സ്ട്രിങ് -> PV string;
  ml ടിക്കറ്റ് അടയ്ക്കുക "Pay the ticket" -> "Close the service ticket"); a/an kept right. general: never changed.
  eval/context_terms.json (70 cases) + scripts/context_terms.py -> evidence/context_terms.md: 70/70 pass;
  tests/test_i3_context_terms.py (79 fast, 70 slow). Old contrast 33/33; stress set still 0 errors / 0 leaks;
  proposal strings: 0 changed (checked old vs new service-domain pre-edits on all 64 template/dictionary strings).
  Post-fix rule 12 drops a stray "zz" marker fragment. ui_smoke 46/46.

- I4 (11:21-11:27) proposal robustness: tests/test_i4_proposal_robustness.py (18 fast) + scripts/proposal_matrix.py
  (real model) -> evidence/proposal_matrix.md: 150/150 renders (5 templates x 10 customers x en/ml/hi) with totals
  recomputed independently (numbers AND formatted strings), no {{...}}, literals unchanged, 0 model calls, 1.9 ms per
  render. Fuzz (new block, condition on another field, unknown service ID, unknown enum, missing optional fields, USD,
  12,34,567.89, discount+tax, zero qty, bad/negative numbers): no crash, visible issue where something is off,
  deterministic output. New: proposals.number()/customer_issues()/humanize()/customer_enum_ids(); a new ID used by an
  imported customer gets an engine-drafted label at the next Localize; missing value shows "—"; info issues grey in UI.

- I5 (11:28-11:45) optional chunk mode + Tamil: engine/chunks.py (ChunkSession.feed/end, run), POST
  /api/v2/translate/chunks, GET /api/v2/chunk-sample, Playground "Chunk mode (optional)" panel. Buffers until a
  sentence is complete (splitter found the next sentence, or . ! ? । + whitespace), so "INV-", "125." and "-" are never
  translated alone; full api.translate per sentence (safeguards + auto-repair); in order; timeToFirstSegmentMs
  ~142-237 ms warm (evidence/chunks_tamil.md). Tamil: both directions checked, removing ta leaves ml/hi working
  (tests/test_i5_chunks_tamil.py, 6 fast + 5 slow). Post-fix rule 13: space after a glued full stop (-> English).
  ui_smoke playground 12/12 incl. chunk panel.

## In progress
- FREEZE (started early: I1-I5 all done; no feature work after this point).

## Next
- FREEZE steps 1-7, final report.

## Broken / known

## Decisions taken without Kirito
- U1: the UI test injects the same `window.pywebview.api` bridge the desktop window provides instead of starting
  dev_server.bat, so the click-through exercises the desktop transport and never runs an inference server.
- U1: the test imports a renamed copy of a kit template (`ui_smoke_annual`) and a new customer (`UI-SMOKE-C-11`,
  150 kWp, 5 % discount) to test unseen ids; edits keep the {{placeholders}}.
- U2: reviewed mountingType + serviceFrequency labels went into packs/<l>/categories.json as seeds (the model's
  one-word drafts were wrong: "ground is mounted", വാർഷികം = anniversary); the 6 serviceId labels stay missing so the
  engine still drafts labels on Localize (a rubric item). Nothing is marked `approved` - that is for a native speaker.
- U2: ml Subtotal uses the loanword സബ്-ടോട്ടൽ (the model already wrote സബ് ടോട്ടൽ in another template); the example
  variant's approved ഉപമൊത്തം was replaced by it.
- U2: the glossary is enforced only as an info note (term_not_used), never by forcing the term into the sentence:
  Malayalam/Hindi inflect nouns, so a fixed insert would break grammar.
- I1: Indic->English now hides codes/money/dates/°C from the model (it mangled them); plain numbers stay visible as
  before (they were copied fine and hiding them caused retries). Hindi keeps day-month dates visible (digits were
  kept and hiding hurt the postposition).
- I1: xx->en "until" check accepts to/for/yet/...: വരെ/तक are mostly "up to"/durations, a true lost "until" in that
  direction is rarer than the false alarms were (5 of 5 flagged were false).
- FINAL CHECKS (13 Dec 15:13-15:40): fast 554, slow 96 + 17 legacy skips, verify_offline OK, ui_smoke 47/47
  (screenshots refreshed). Benchmark x3 (benchmark_final_r1..r3) -> evidence/benchmark.md = median of the 3 runs:
  short medians en-ml 153, ml-en 87, en-hi 170, hi-en 82 ms (1.06-1.21x the morning; model-only slowed the same,
  engine overhead 3.5-7 ms unchanged; morning file kept as benchmark_before_13dec.md), errors 0, contrast 33/33,
  peak 1173 MB. paragraph_latency_final: typical 60-66-word paragraph ml-en 362, hi-en 369, en-hi 540, en-ml 1110 ms;
  259 words 2.1-2.6 s; chunk mode first sentence 0.15-0.4 s. DEMO.md outputs re-run: unchanged.
  Decisions taken without Kirito: (1) the short medians are not > 1.5x the morning, so today's median-of-3 is the
  main table (with the machine note and the overhead column) instead of keeping the morning table; (2) the typical
  paragraph Indic sources are the engine's own translations of the 5 English paragraphs (no native paragraphs of
  that length exist in the repo); (3) the demo recorder lives in C:\hack\deliverables (outside the repo, as asked),
  edge-tts in a separate venv C:\hack\_ttsvenv so it never enters the product.
- Round 2f (13 Dec ~13:40): sentence-casing of ALL-CAPS input and the SMS expansion never touch placeholders, tags,
  URLs or e-mails ({{SITE_ID}}, {AMOUNT}, https://x.in/pls). Round 2 (165 inputs, 6 directions) 0 errors.
  NEXT: 17:00 final re-freeze (see the plan below; use a NEW zip-check folder, remove junctions with cmd /c rmdir).
- Round 2e (13 Dec ~13:45): ta -> en, 15 Tamil sources in the round-2 styles: 0 errors. Rule 11 now also works when
  the source has its own colons (keeps that many, swaps only the extra ones): "51.2 kWp: 2 inverters" -> ", 2".
  Round 1 + round 2 (6 directions, 165 inputs) 0 errors, context 64/64, slow I3 + round-2 tests green.
- Safety fixes (13 Dec ~13:35, advisor review): "No." must have its dot to be read as a number ("no 5 kW inverters"
  stays a negation); "cant"/"wont" are not expanded or counted as negations ("cant" = panel tilt angle). Full slow
  suite 96 passed + 17 legacy skips; benchmark check run (hot machine) -> errors 0 x 6, contrast 33/33, overhead
  unchanged (evidence/benchmark_round2_check.md).
- Round 2d (13 Dec ~13:45, "hidden data will contain ₹ and dashes"): Indic -> English hides a spaced em/en dash
  ("dash" kind; it came back as a glued hyphen "₹1,23,456.50-payable"), rule 17 glues "− 5" back to "−5" when the
  source glued it (was a sign_changed error), rule 13 also after a hidden value / % ("°C.The"). Dash probe (8
  inputs, slow test) 0 errors; round 1, round 2 (5 directions), context 64/64 unchanged.
- Round 2c (13 Dec ~13:20): Tamil (optional) through the 30 English round-2 inputs: 2 false errors fixed at the
  cause - ta negation cue "-ில்லை" (செய்யவில்லை ends in the vowel sign, not இ) and month names ending in a virama
  are matched by their stem (டிசம்பர் -> டிசம்பரில்). 150 inputs, 5 directions, 0 errors. inter_threads 2/3 tried
  for paragraphs: inconclusive on a busy machine (Lenovo Vantage scan + Defender) and inter=3 changed outputs, so
  the measured 1 x 6 threads stays.
- Round 2b (13 Dec ~13:00): SMS shorthand expanded (pls, amt, dont -> don't; "dont" now counts as a negation),
  abbreviation dots (approx., Rs., Mr., No.) never end a sentence, "10.30 am" and "₹2,450/-" protected, rule 16
  (stray "′" -> comma), "No. 5" is not a negation. Round 1 + round 2 still 0 errors, context 64/64.
- Unseen-text round 2 (engine only, 13 Dec ~13:30): eval/hidden_like_2.jsonl (120: SMS, CAPS, typos, lists, a
  250-word paragraph, URLs/e-mails/+91 phones, "20 %", emojis, Manglish, Urdu-origin Hindi, Devanagari digits).
  Before: hi-en 3 inputs with errors (Devanagari digits), plus silent damage (e-mail cut by the ml splitter, "+ 91",
  emojis dropped / "†", list numbers glued, CAPS "INVERTER" -> "investor", 12° -> 12′, MΩ mangled, SolYield
  misspelled, " | " for commas). Fixes: engine/normalize.py (native digits, CAPS -> sentence case), segment.py (list
  markers + emoji runs as separators, no split inside e-mail/URL/decimal), protect.py (phone, brand, °/Ω,
  dd-mm-yyyy), safeguards (e-mail/URL must survive, ° and Ω units), postfix rule 15. After: 0 errors in all 4
  directions; round 1, context 64/64 and 0/102 false fires unchanged. Paragraph latency (contended machine):
  en->ml 1.86 s, en->hi 1.92 s for 259 words (target 500 ms NOT met; smaller batches are slower, beam 1 is worse),
  chunk-mode first sentence 150-270 ms (evidence/paragraph_latency.md).
- Candidate freeze 1 (13 Dec ~12:30): docs pass (README For judges, HOW_IT_WORKS, SUBMISSION.md with background IP /
  AI tools / licences, DEMO.md 5-minute script with every input re-run, cram sheet in docs/WRITTEN_TEST_PREP.md,
  stale CLAUDE.md + engine/api.py docstrings fixed, history headers over PROGRESS/DECISIONS/OFFICIAL_RULES B),
  evidence/native_check.md (20 items, ml first). ui_smoke 47/47 (and it no longer deletes old screenshots: the
  11 it deleted were restored from git). Benchmark re-run while Defender was busy -> evidence/benchmark_candidate1_run2.md
  (ml-en +18%, bare model equally slower, engine overhead unchanged); evidence/benchmark.md kept as this morning's.
- Precision pass (Kirito: precision beats recall): eval/context_false_positives.jsonl (102 items: 36 English
  sentences x ml/hi + 15 native ml + 15 native hi; voltage/price range, square meters, trip to Munnar, load the truck,
  string of lights, cell phone, ground floor, panel discussion, service charge, bus ticket, electricity bill, plant
  in my garden, tripped over, ...) -> 0 false fires (scripts/context_false_positives.py, evidence/
  context_false_positives.md; fast replay + slow real-model test). Rules dropped: meter, bill, broad service, broad
  trip noun, journey->trip; guards added to old rules (string, plant, generation, tripped, operation, billing charge,
  cell). Contrast now 64/64 cases (meter/bill removed), old contrast 33/33, stress set still 0 errors.
- Encoding root cause (13 Dec, Kirito asked): the stray "Â"/"®" are NOT our I/O - IndicTrans2's target vocabularies
  contain mojibake pieces (indic-en model.TGT 27959 "®", 28024 "Â", 28099 "Ã"; en-indic 121983 "Â", 121995 "®"),
  learnt from badly decoded training text; raw translate_batch already ends with "Â". Every read/write in engine/,
  server/, app_desktop.py names UTF-8 (audited by grep). Rule 14 narrowed to "Â" before NBSP / at the end, logged.
  tests/test_encoding_roundtrip.py: ₹ — ° – NBSP “” ’ + ml + hi through translate, TM, proposal export/import,
  desktop bridge, phone pack (7 fast + 2 real-model).
- A benchmark dry run taken while tests ran in parallel showed ~2x latency for baseline AND customized (CPU
  contention, not a regression); its files went to _to_delete/. The final benchmark runs on an idle machine.
- I5: chunk mode feeds fragments back to back and REPORTS when each sentence would be ready with the kit's 400 ms
  gaps (readyAtMs) instead of sleeping - honest numbers without slowing tests; both are shown.
- I4: large amounts and discount+tax raise no issue (nothing is wrong); they are checked for exact, deterministic
  formatting instead. A non-INR amount keeps the file's currency symbol with the reader's (Indian) digit grouping,
  as before ($1,57,394.30) - plus an info note that nothing is converted.
- I4: a non-number price/quantity counts as 0 with a warning instead of a 500 error.
- I3: Indic -> English context is an English post-edit (not a pre-edit of the Indic): English has no case endings,
  and a rule fires only if the source has its cue word. Tamil pack not extended (optional language, unmeasured).
- I3: billing "charge" stays "शुल्क"/fee in general Hindi too (the everyday reading is already the billing one), so
  the charge contrast case uses battery vs general.
- I3: net metering rewrite is skipped before credit/meter/bill ("net metering credit" got mangled otherwise).
- I2: a repaired candidate must pass the safeguards against the original sentence; rewrites never weaken a check.
  "do not A until B" -> "before B" is only tried when the sentence has a negation (otherwise it changes meaning).
- I2: the UI smoke test's "stays flagged" case is a user-protected Malayalam word in ml->en (it can never appear in
  English): deterministic, because real-model flags are now mostly auto-repaired.
- U1: Playwright installed into .venv as a dev-only tool (not in requirements.txt), noted in THIRD_PARTY_LICENSES.md.
