# Written test preparation: 25 technical questions with answers from the code

## Cram sheet (read this last, just before the test)

1. **Pipeline (engine/api.translate):** 1 pack check (`pack_missing`, never a download) → 2 sentence split → 3 context (English pre-edit "string"→"PV string"; xx→en: English post-edit only with a cue word) → 4 protect values behind `ZZ0ZZ` markers → 5 one batched model call → 6 restore + 17 post-fix rules + dates → 7 validate + retry ladder → safeguards → auto-repair.
2. **Why IndicTrans2 200M (MIT):** built for Indic; 0.82 GB per direction; ~80–170 ms/sentence; +523 MB RAM. NLLB-200 = CC-BY-NC (non-commercial, banned). M2M100 1.2B = 21/85 markers survived, ml/ta nonsense. MADLAD-400 3B = 5.2 GB peak RAM, ~1.2 s/sentence.
3. **Script unification:** IndicTrans2 sees every Indic language in Devanagari. ml/ta are transliterated to Devanagari (chillus expanded to consonant + virama first) and back; danda → "." for ml/ta.
4. **Retry ladder:** marker lost → retry with the other marker style (`#0`) → split around the value (amber) → `needs_review` (red). A value is never dropped silently.
5. **Safeguards:** numbers + sign, units, IDs, protected terms, negation, conditions (if/unless/until), direction (import/export, charge/discharge), dates → error / warning / info, each with Edit / Use source.
6. **Auto-repair (engine/repair.py):** only for an error; tries n-best (beam 4) → meaning-preserving rewrite ("unless" → "except when", "not … until" → "before") → clause split; a candidate is kept only if EVERY safeguard passes against the ORIGINAL source; else the warning stays.
7. **Context precision:** 17 terms both directions, 64/64 cases; 0 false fires on 102 "must not fire" sentences; general domain gets no rules. Rules with no measured benefit (meter, English bill) were dropped.
8. **Phase 1 money:** Decimal from the JSON text, never float. line = qty × unitPrice (round); subtotal = Σ included lines; discount = subtotal × % / 100 (round); tax = (subtotal − discount) × % / 100 (round); total = subtotal − discount + tax. ROUND_HALF_UP to 2 places (2.675 → 2.68). Indian grouping ₹1,57,394.30 (Babel).
9. **Phase 1 store:** variant per template+locale+source version; edits are `approved` and never overwritten; labels by canonical ID; render = 0 model calls, works after Unload model.
10. **Headline numbers (evidence/benchmark.md):** short median en→ml 153 ms, ml→en 87, en→hi 170, hi→en 82 (median of 3 runs; engine overhead 3.5–7 ms); typical paragraph 0.36–1.1 s; peak 1.17 GB; safeguard errors baseline 10–32 → 0; contrast 33/33; 554 fast + 96 slow tests; 325 unseen-style inputs, 0 errors.
11. **Offline proof:** scripts/verify_offline.py blocks the network, runs every flow: 0 blocked attempts, 0 server sockets; the UI reaches the engine via pywebview's JS bridge in memory (no HTTP server).

Each answer below names the file and function to open. Read the function once while reading the answer.

## The model

**1. Which model do you use, and why that one?**
IndicTrans2 distilled 200M (AI4Bharat, MIT licence), in two directions: `en-indic` and `indic-en`. We run CTranslate2
conversions with int8 quantisation on the CPU. Why:
- It is trained for Indian languages.
- It is 0.82 GB per direction.
- It takes about 80–170 ms per sentence warm, and loading both models adds about 523 MB of RAM.
What we rejected:
- NLLB-200: non-commercial licence (CC-BY-NC).
- MADLAD-400 3B: 5.2 GB peak RAM and about 1.2 s per sentence.
- M2M100: lost placeholder markers.
Sources: README "Model choice", `evidence/benchmark.md`.

**2. How is a sentence turned into model input?**
`engine/backends/indictrans2_ct2.py`, `translate_batch()`:
1. Normalise the text with Indic NLP.
2. Transliterate Malayalam or Tamil into Devanagari (`to_devanagari`).
3. Cut it into SentencePiece pieces (`sp_src.encode`).
4. Put two language tags in front, e.g. `["eng_Latn", "mal_Mlym", "▁The", ...]`.
CTranslate2's `translate_batch` decodes with beam 2. We then decode the pieces and transliterate back
(`from_devanagari`).

**3. Why transliterate Malayalam and Tamil into Devanagari?**
IndicTrans2 was trained with "script unification": every Indic language is written in Devanagari inside the model,
so that related words share vocabulary. Malayalam chillus (ൽ, ൻ …) have no Devanagari letter. We first expand each
one into consonant + virama (`_CHILLU_EXPAND`) and remove the joiners. On the way back, the danda "।" becomes "."
and native digits become 0–9.

**4. How do you keep memory and time down?**
- Each model loads only when a direction first needs it (`IndicTrans2Backend.load`), and `unload()` frees it
  (the Packs/Proposals "Unload model" button, `POST /api/model/unload`).
- int8 weights.
- Beam 2 and 6 threads, measured in `evidence/it2_tuning.md`.
- Decoding is capped at `2 × input tokens + 16`, so a confused output cannot run to 256 tokens.
- One batched call translates all the sentences of a request.

**5. Where do the model files come from, and how do you know they are the right ones?**
`scripts/setup_models.py` downloads each file from a fixed Hugging Face commit and checks its SHA-256. Both are
listed in `ASSETS` and in `packs/assets.json`. At runtime, a missing model raises `ModelMissingError`. Nothing is
ever downloaded at runtime.

## The Phase 2 module API

**6. What does `translate()` take and return?**
`engine/api.py`, `translate(request)`.
- Input: `{text, sourceLanguage, targetLanguage, context: {domain, hint, protectedTerms}, baseline?}`.
- Output: `{text, warnings, segments, context, metrics}`.
- `metrics` holds `latencyMs`, `inferenceMs`, `coldStart`, `cached` (always false), `segments`, `retries`,
  `autoRepaired`, `repairAttempts` and `repairMs`.
- Each warning has `type`, `severity` (error / warning / info), `message`, and the `segment` it belongs to.

**7. Walk through what `translate()` does to one request.**
1. Check that the language pack is installed (`packs.require`). If not, return a `pack_missing` warning.
2. Split the text into sentences (`segment.split`).
3. Build the context plan (`context.build`) and pre-edit each English sentence (`plan.prepare_source`).
4. Call `pipeline.localize_batch(...)` with `memory=False`: protect → translate → restore → post-fix → validate,
   with the retry ladder.
5. Run the target fixes (`plan.finish_target`) and `localize_dates`.
6. Run the safeguards (`safeguards.check`) and add the ambiguity notes (`plan.notes_for`).
7. If a sentence has an error, try auto-repair (`repair.repair_sentence`): n-best, rewrites, clause split; keep a
   candidate only if every safeguard passes against the original.
8. Rejoin the sentences with the original spacing (`segment.join`).

**8. What is "baseline" mode?**
`baseline: true` sends the same sentences to the bare model: `localize_batch(mode="raw")`, with no context,
protection or post-fixes. The safeguards then only *report* on the output. The Playground's "Baseline" checkbox
and `scripts/benchmark.py` use it to compare on identical inputs. Result: 10–32 safeguard errors for the
baseline, 0 for LinguaGrid.

**9. Why is the scored translation not cached, and how do you prove it?**
The brief scores uncached inference. `translate()` passes `memory=False`, so the translation memory is never read
or written, and `metrics.cached` is always `False`. `scripts/benchmark.py` asserts `cached is False` and
`coldStart is False` on every timed run. Phase 1 is different: there, approved variants are stored on purpose.

## Context (Phase 2)

**10. How does context change the interpretation of "The string is damaged"?**
`engine/context.py`, `build()` and `ContextPlan.prepare_source()`. The pack's `domains.json` lists senses per
domain:
- solar: the pattern `(?<!PV )(?<!solar )(?<!panel )\bstring\b` (not already "PV string") → "PV string"
- with the hint "sewing": → "thread"
The English sentence is rewritten *before* translation, so the model translates an unambiguous phrase and the
Malayalam grammar stays intact. Results:
- solar: പി. വി. സ്ട്രിങ്ങിന്…
- sewing: നൂലിന്…
- general: no rewrite, plus an `ambiguous_term` info note (`notes_for`).

**11. Why pre-edit the English instead of replacing words in the Malayalam output?**
Malayalam, Hindi and Tamil attach case endings to the noun (സ്ട്രിങ്ങിന്, നൂലിന്). Replacing a word after
translation breaks those endings. The rewrite phrases were chosen by measurement
(`evidence/context_probe_it2.txt`). The one target-side fix is Tamil சரம் → ஸ்ட்ரிங், and it is used only when
the solar "string" sense was applied (`finish_target`).

**12. How do you make sure general text does not get solar terms?**
- The `general` domain has no senses, so nothing is rewritten.
- A hint's senses only apply when its keywords appear in the hint.
- `test_t2_context.py` checks that general text comes through unchanged.
- The rewrite never touches a protected span (the `spans` check in `prepare_source`).

**13. Can a user change the domain rules without code?**
Yes. Packs tab → edit `domains.json` (or glossary/categories) → save. The request goes to
`PUT /api/packs/{locale}/files/{name}` in `server/event_routes.py`, which rejects invalid JSON or regexes with
a 400 error. The next `translate()` reads the file again (`_load_pack_file`).

## Critical-information safeguards

**14. What do the safeguards check?**
`engine/safeguards.py`, `check(source, output, src, tgt, plan)`:
- numbers, including sign: `number_missing`, `sign_changed`, `number_added`
- units (`unit_missing`)
- IDs and codes (`id_altered`)
- protected terms (`protected_missing`)
- for English → xx: negation (`negation_lost`), conditions such as if / until / unless (`conditional_lost`),
  direction words such as import/export and charge/discharge (`direction_flipped` / `direction_unverified`), and
  month names (`date_altered`)
- for xx → English: the same checks the other way round.

**15. How do you detect negation in Malayalam or Hindi without false alarms?**
`_cue_in(text, cues)` matches cue words at word level. The cue lists live in each pack's `domains.json`, with a
small syntax:
- `-x` matches a suffix (Malayalam -രുത്, as in "do not")
- `x-` matches a prefix
- `!w` excludes a word (ml അല്ലെങ്കിൽ means "otherwise", not "not")
- everything else must match a whole word.
Before this syntax, Hindi न matched inside उत्पादन and raised false warnings.

**16. Why do direction checks for "charge" apply only in battery and solar text?**
In billing, "service charge" is a fee, not an energy flow. `_check_en_to_xx` skips charge/discharge unless the
domain is `battery_management` or `solar`, or the sentence also says "discharge".

**17. What can the user do when a safeguard fires? Give a real example.**
In the Playground (`web/src/tabs/PlaygroundTab.tsx`), each warning is shown under its sentence, with two buttons:
- **Edit**: fix the translation by hand.
- **Use source text for this sentence**: put the original sentence back.
The warning stays visible, so nothing wrong is hidden. (The baseline column is read-only.)

Real example: "Do not export power to the grid unless the battery is above 20%." (en → ml, battery) came out as "if
the battery is above 20%, do not export", which is the opposite rule. The English has "unless", but no
conditional cue for "unless" was found in the Malayalam, so `conditional_lost` was raised as an error.

## Protection and the retry ladder

**18. How are placeholders, numbers and IDs kept unchanged?**
`engine/protect.py`, `mask()`: each protected span (`{{x}}`, numbers with units and sign, IDs such as INV-03,
protected terms) is replaced by a marker. The primary marker is `ZZ0ZZ`; the retry uses `#0`. After translation,
`canonicalize()` reads the markers back, also accepting `ZZ0ZZZ`, and `restore()` puts the original values back.
The style choice came from `evidence/marker_survival_it2.txt`: ZZ survived 81/84 times, # 78/84 and [N] 68/84.

**19. What is the retry ladder?**
`engine/pipeline.py`, `translate_with_ladder()`. Only failing sentences move on to the next rung:
1. primary (zz markers)
2. `zz_retry` (the other marker style)
3. `split`: translate the pieces between markers separately (amber warning: check the word order)
4. `needs_review`: keep the best attempt, put any missing token back at the end, and mark it red.
A value is never dropped silently.

**20. Why is nothing masked from Indic to English?**
Masking Malayalam sentences broke them: T01 ml→en came out garbled. The model copies Latin-script values (INV-03,
kWh) unchanged on its own, so `translate()` passes `mask_values=False` and no extra patterns for xx→en. The
safeguards still check every number and ID afterwards (DECISIONS.md).

**21. Name some post-fix rules and why each exists.**
`engine/postfix.py` (RULES_VERSION "9"). Each fixes a measured model habit:
- `detokenize`: "INV - 03" → "INV-03", "4: 30" → "4:30", "What 's" → "What's".
- `fix_question_mark`: restores a "?" the model dropped.
- `fix_hyphens`.
- `fix_malayalam_chillu`.
- `fix_hindi_full_stop`.
In the backend, "⁇" (an unknown piece) becomes "?" when the source had a "?".

## Phase 1 proposals

**22. How are the proposal totals computed exactly?**
`engine/proposals.py`:
- `money()` turns a value into `Decimal(str(value))`, never a float, and rounds it to 2 places with
  `ROUND_HALF_UP`.
- `totals()`: each line = qty × unit price, rounded. subtotal = sum of lines. discount = subtotal × %, rounded.
  tax = (subtotal − discount) × %, rounded. total = subtotal − discount + tax.
- `battery_inspection` is left out when the customer has no battery (`included_services`).
- Tests check the totals by hand, e.g. C-006 = 157394.30.

**23. How are approved edits never overwritten?**
A variant (`data/proposals/variants/<template>/<locale>/<version>.json`) stores, for each string key: `source`,
`sourceHash`, `text`, and `status` (machine / approved). `plan_localize()` reuses a string when its English hash
is unchanged, or when it is approved for the same English. Only new or changed strings go to the model.
`approve_string()` and `approve_label()` set `status: "approved"`.

**24. How does rendering another customer make zero model calls?**
`render()` only fills the stored translations:
- variables: `format_variable` with Babel/`locale_fmt` (₹1,25,000, localized dates)
- category labels: `label()` from the dictionary, looked up by canonical ID such as `ground_mounted`, never by the
  English text.
The backend is never imported. `test_t3_proposals.py` replaces `get_backend` with one that raises and still
renders. `verify_offline.py` unloads the model first and checks that the call counter does not change.

## Packs and the app

**25. What happens when the ml pack is removed, and why is no server running inference?**
`engine/packs.py`, `PackManager.remove()`:
- moves the pack folder to a backup;
- keeps the shared model assets while any installed pack (hi, ta) still needs them (`assetsKept`);
- leaves saved variants and dictionaries alone.
After that, translating to ml returns `pack_missing`, and hi keeps working.

The app is `app_desktop.py`: a pywebview window. The UI calls `window.pywebview.api.request(...)`, which reaches
`DesktopApi.request()`, which calls the FastAPI app *in memory* through Starlette's TestClient: no socket, no
port. `scripts/verify_offline.py` blocks the network, records every `bind`/`listen`, and reports 0 server sockets.
