# LinguaGrid — offline translation & localization engine (SolYield AI Hackathon, Challenge 1)

You are building a hackathon entry. Read this file fully, then PROGRESS.md (and HANDOFF.md if it exists), then do
only the phase you were asked for. Phase prompts live in PROMPTS.md. The demo is in DEMO.md.

## The challenge (official text, summarised)
Build an open-source, OFFLINE multilingual translation engine for English, Hindi, Malayalam, Tamil, Arabic and Swahili.
Explore intelligent localization of: application interfaces, chatbot conversations, static content, and structured
templates (forms, reports, proposals). Customize, translate, PRESERVE FORMATTING, and SAVE REUSABLE TEMPLATES.
On-device AI only: no paid AI APIs, no cloud inference. Potential integration into Android and iOS apps (React Native).
12-hour build. Judges allow reuse of open-source code and preparing in advance.
> If the organisers publish detailed rules (tech stack, evaluation criteria), they are pasted in `OFFICIAL_RULES.md`.
> Those rules override anything here.

## Who the judges are
SolYield (CLIMAI Cleantech, Thiruvananthapuram, Kerala) — a solar & battery operations platform: unified dashboard,
automatic service issues assigned to O&M teams, weekly solar health reports, maintenance quotes, AMC reports, branded
customer portal, an AI assistant that is first contact for site issues. Inverter integrations: Enphase, SolarEdge,
Fronius, Sungrow, Solis, Growatt, SMA, GoodWe, Sofar. 40,000+ assets in 15 countries. Arabic + Swahili hint at Middle
East and East Africa customers. All demo content must look like THEIR world (solar sites, inverters, kWh, service
requests, reports), not generic "hello world". Malayalam quality matters most: the judges read it natively.

## Hard constraints
- Works with the network cable pulled. Nothing at runtime may call the internet. Everything (model, pip and npm
  packages, fonts) is downloaded in P0 while online.
- Runs on native Windows 11 (not WSL): Intel Core Ultra 5 125H (14 cores), 16 GB RAM, no NVIDIA GPU. CPU only.
- Python 3.11 + Node 20. Use pathlib; provide `run.bat` and `run.sh`.
- No paid APIs, no API keys. Open-source libraries only.
- One command starts everything: FastAPI serves the built web UI and the API on 0.0.0.0:8000.

## Architecture
```
linguagrid/
  engine/                # pure Python, no web code — reusable as a library
    backends/
      base.py            # TranslationBackend protocol: translate_batch(texts, src, tgt) -> list[str]
      nllb_ct2.py        # NLLB-200-distilled-600M int8 via CTranslate2 + SentencePiece (default)
    langs.py             # en hi ml ta ar sw <-> FLORES codes (eng_Latn hin_Deva mal_Mlym tam_Taml arb_Arab swh_Latn), RTL flag
    detect.py            # language detection (see "Language detection" below)
    segment.py           # sentence splitting (pysbd for en; indic-nlp-library for hi/ml/ta; regex fallback)
    protect.py           # mask/unmask with [N] markers; alternate ZZNZZ markers for retry; numeral normalisation
    glossary.py          # dnt / rewrite / replace rules from data/glossary.csv, with a glossary_version hash
    postfix.py           # NLLB quirks: visarga/aytham from ':' (ः ഃ ஃ) back to ':', spacing around restored tokens
    validate.py          # every protected token present exactly once; tags balanced; returns issues list
    tm.py                # SQLite translation memory: exact tier + pattern tier; human entries; seed import
    bundles.py           # latest localized app-string bundle per (bundle_name, lang), stored in SQLite
    quality.py           # optional back-translation + chrF (sacrebleu) -> confidence 0-100
    pipeline.py          # localize_batch(texts, src, tgt, mode) — see "Pipeline"
    formats/
      text.py            # plain text / paragraphs
      i18n_json.py       # nested i18next / React Native JSON; keys never translated; plural suffixes; incremental sync
      chat.py            # list of {role, text}; per-message language detection
      html_md.py         # HTML (text nodes + alt/title/placeholder only) and Markdown
      docx.py            # python-docx: paragraphs + table cells, run formatting kept
    templates.py         # reusable templates with {{variables}}, pre-translated per language, render with locale formatting
    locale_fmt.py        # Babel: numbers (en_IN lakh grouping), dates, currency; Arabic RTL; optional Arabic-Indic digits
  server/app.py          # FastAPI; serves web/dist at /; API under /api; OpenAPI docs at /docs
  web/                   # React + Vite + TypeScript + Tailwind + @fontsource Noto fonts; PWA (service worker); built to web/dist
  mobile/                # (stretch) Expo React Native app using /api/bundles/{lang}
  data/                  # linguagrid.db (SQLite), glossary.csv, seed_tm.csv, saved templates
  models/                # model folders (git-ignored)
  sample_content/        # SolYield-style demo inputs (provided)
  evidence/              # measured model behaviour (provided) — cite it, don't delete it
  tests/
```

## Pipeline (the "intelligent" part — keep each step a small, explainable function)
`localize_batch(texts, src, tgt, mode="full" | "no_glossary" | "raw")`

| Step | full | no_glossary | raw |
|---|---|---|---|
| 1 Exact TM lookup (human entries win over machine entries) | yes | no | no |
| 2 Glossary rewrite (English pre-edit) | yes | no | no |
| 3 Protect: placeholders, tags, numbers+units, URLs, emails, DNT terms -> `[0]`, `[1]`… | yes | yes (no DNT terms) | no |
| 3b Pattern TM lookup on the masked text (e.g. "Generated [0] today") -> reuse, skip the model | yes | no | no |
| 4 Translate (batched NLLB, beam 2, max_decoding_length 256) | yes | yes | yes |
| 5 Restore tokens, normalise localized digits inside markers, post-fix quirks, glossary replace rules | yes | yes (no replace rules) | no |
| 6 Validate + retry ladder | yes | yes | no |
| 7 Store: exact TM + pattern TM (only when validation is clean) | yes | no | no |

- `raw` = what the bare model does. It exists so the UI can show "Raw NLLB vs LinguaGrid" side by side.
- `no_glossary` exists so the UI can show the glossary off/on difference. It never reads or writes the TM, so the
  live demo can't be spoiled by a cached answer.
- TM keys: exact tier = (source_text, src, tgt, glossary_version); pattern tier = (masked_text, src, tgt,
  glossary_version). Changing glossary.csv changes glossary_version, so stale machine translations are not reused.
  Human entries (source='human') are keyed without glossary_version and always win.
- **Retry ladder for step 6** (order matters, measured in evidence/marker_survival.txt and probe_retry_ladder.py):
  1. Primary attempt uses `[N]` markers (survived 82/85 tokens across hi/ml/ta/ar/sw — best of 7 styles tested).
  2. If a token is missing or duplicated: re-translate that segment once with `ZZNZZ` markers (rescued 3 of 3 failures).
  3. Last resort only: split the sentence around the token, translate the pieces, re-join. This can scramble word
     order in hi/ml/ta (verb-final) and Arabic, so the result is flagged `fallback_split` and shown amber in the UI.
  4. Still broken: keep the best attempt, flag `needs_review` (red). NEVER silently drop a token.
  Do NOT switch the primary marker to XTOK/ZZ/`{N}`/`__N__`/`#N`/`⟦N⟧`: all scored worse (Arabic worst).
  Numeral normalisation (०-९, ٠-٩, ൦-൯, ௦-௯ -> 0-9) inside markers is a cheap defence; it was not needed in testing.

## Language detection (chat tab, auto-detect)
Script first, because our six languages mostly have unique scripts: Devanagari -> hi, Malayalam -> ml, Tamil -> ta,
Arabic -> ar. Only Latin-script text needs a model to separate en from sw: use fastText lid.176.ftz via
`model.f.predict(text, 2, 0.0, "strict")` (plain `model.predict()` crashes on NumPy 2 — the workaround is from
DesktopTranslator's engine.py). If fastText will not install, use a small Swahili stop-word heuristic (ni, na, ya, wa,
kwa, za, je, sana, asante, hii, ili…) instead. Do NOT use Lingua: it has no Malayalam.
Hindi typed in Latin letters ("Hinglish") is out of scope; say so if asked.

## Known model behaviour (measured — see evidence/)
- Raw NLLB translates placeholder NAMES in all five languages: `{{customer}}` -> `{{ग्राहक}}` / `{{عميل}}` / `{{mteja}}`.
- Raw NLLB drops/alters `{site_name}` and `412.5 kWh` in ml/ar. Masking fixes most; a few markers still drop -> step 6.
- HTML: translating text nodes separately (split around tags) preserved tags in all five languages.
- Solar jargon: "plant yield" -> crop/plant harvest (ml, ar, sw); "soiling" -> nonsense in ta; "generation" -> a human
  generation in hi; "AMC" mistranslated in ar. Multi-word English rewrites fixed most of them.
- "inverter" in ar came out as "محول" (transformer). The replace rule -> "العاكس" applies ONLY when the English source
  contains "inverter", because solar sites also have real transformers.
- Reverse direction (ml/hi/sw -> en) on the chat sample was correct.
- ~0.6–1 s per sentence on a 2-core cloud VM; the 125H should be faster. Batch sentences; warm up at startup.

## Glossary (data/glossary.csv)
Columns: `rule,source_term,replacement,languages,match,condition,note`
- `rule`: `dnt` (protect, never translate) · `rewrite` (English pre-edit) · `replace` (target post-edit)
- `match`: `word` (whole word, case-insensitive) · `word_cs` (whole word, case-sensitive — for acronyms like SMA)
  · `regex`
- `condition`: optional; for `replace`, an English word that must appear in the source sentence
- Rewrites must be multi-word or unambiguous solar terms (never bare "generation", "plant" or "yield").
  Longest match first.
- `data/seed_tm.csv` (`src,tgt,source_text,target_text`) holds human-approved translations; loaded at startup as
  source='human'. The Malayalam/Hindi/Tamil review at the end of P2 fills it.

## Web UI (judges see this — clean, fast, obviously offline)
Header: green "OFFLINE" badge + engine/model name. Language picker everywhere: English, हिन्दी, മലയാളം, தமிழ், العربية,
Kiswahili. Arabic renders `dir="rtl"`. Fonts from @fontsource Noto packages (installed in P0, bundled by Vite — no CDN).
Every tab has "Load sample". Protected tokens highlighted; amber = fallback_split; red = needs_review.
1. **Translate** — text box, source auto-detect, targets, per-segment confidence. A "Compare" switch shows three
   columns: Raw NLLB (mode=raw) · Glossary off (mode=no_glossary) · LinguaGrid (mode=full).
2. **App UI strings** — load `sample_content/field_app.en.json`; grid of keys x languages; inline edit -> PUT /api/bundles/{lang}
   (updates the stored bundle and writes a human TM entry); incremental sync (only new/changed keys are translated); phone-mock
   preview in any language (RTL for Arabic); export per-language JSON.
3. **Chat** — technician (English) and site owner (auto-detected) panes; original shown under each translation;
   one-click replay of `sample_content/chat_session.json`.
4. **Documents** — upload DOCX / HTML / Markdown; download translated copies; before/after preview.
5. **Templates** — weekly report, maintenance quote, service request form; "Localize" once; "Fill" renders instantly
   with locale formatting and no model call.
6. **Glossary & Memory** — edit glossary rules; browse/edit TM entries via PUT /api/tm (human edits marked).
7. **Phone view** (`/m`) — a mobile-first page showing the field-app mock in any language plus template rendering.
   It caches app bundles and localized templates in localStorage and is a PWA, so it keeps working on the phone after
   the laptop link is cut (see "Phone").

## Phone (S24) — two ways, both offline
- **Hotspot (wireless):** S24 hotspot with mobile data OFF; laptop joins it; set that network to **Private** in Windows
  (Settings > Network & internet > Wi-Fi > the network > Network profile type), else Windows Firewall silently blocks
  port 8000. Open `http://<laptop-ip>:8000/m`. Works, but plain http on a LAN IP is not a "secure context", so Chrome
  will NOT run a service worker there — reloads need the laptop. localStorage still works.
- **USB with `adb reverse tcp:8000 tcp:8000` (for the offline-phone demo):** the phone opens `http://localhost:8000/m`;
  localhost counts as a secure context, so the service worker installs, the PWA can be added to the home screen, and
  after unplugging the cable the page reloads and still switches languages (incl. Arabic RTL) and renders cached
  templates. Be honest in the pitch: translation itself runs on the laptop; the phone works offline with
  pre-localized content.

## API (single source of truth — the UI, phone page and Expo app use exactly this; matches server/app.py, P5a)
Segments everywhere use `target` for the translation (the engine's `text`) and also carry `needs_review`, `rung`,
`protected_tokens`, `memory_origin` (human/machine). Errors: 400 bad value · 404 unknown id/key · 409 render of a
language never localized · 422 request shape · 503 model not loaded.
- `GET  /api/health` -> {model_loaded, engine, languages, language_info: [{code, name, native, rtl}],
  glossary_version, model_calls, model_sentences, offline: true} (model_calls = translate_batch calls since startup)
- `POST /api/translate` {text, source: "auto"|code, targets: [codes], mode?: "full"|"no_glossary"|"raw",
  confidence?: bool} -> {source, mode, targets: {lang: {text, summary, segments[{source, target, issues,
  from_memory, fallback_split, needs_review, confidence, ...}]}}}
- `POST /api/localize/json` {data, source, targets, bundle_name?: "field_app", existing_targets?: {lang: json}}
  -> {bundle_name, source, targets: {lang: {json, translated_keys, reused_keys, issues, summary, segments: {key:
  [...]}}}}. Saves the result as the latest bundle in SQLite.
- `GET  /api/bundles` -> list of {bundle_name, lang, src, updated_at} ; `GET /api/bundles/{lang}?name=field_app` -> the
  bundle JSON itself
- `PUT  /api/bundles/{lang}?name=field_app` {key, value} -> {bundle_name, lang, key, value, json, updated_at}; edits
  one string in a stored bundle (and writes a human TM entry)
- `POST /api/chat/translate` {message, from: "auto"|code, to} -> {detected, detection, text, issues, segments}
- `POST /api/documents` (multipart: file, targets as "ml,ar" or repeated fields, source? default "en", "auto" ok;
  .docx/.html/.htm/.md/.markdown, max 20 MB) -> {job_id} ; `GET /api/documents/{job_id}` -> {status
  queued|running|done|error, source_preview, results: {lang: {status, summary, preview, download_url}}} ;
  `GET /api/documents/{job_id}/{lang}` -> the translated file (`<stem>.<lang>.<ext>`). Jobs are in memory.
- `GET/POST/PUT/DELETE /api/templates` (`GET /api/templates/{id}` adds `versions`: every stored translation) ;
  `POST /api/templates/{id}/localize` {targets?} ; `POST /api/templates/{id}/render` {lang, values?, arabic_digits?}
  -> {lang, locale, dir, kind, body, missing, body_encoding: "text"|"base64"} (no model call; docx bodies are base64)
- `GET/POST /api/glossary`, `PUT/DELETE /api/glossary/{id}` -> {version, rules: [{id, rule, source_term, replacement,
  languages, match, condition, note}]} (id = row number in data/glossary.csv)
- `GET  /api/tm?q=&src=&tgt=&limit=` -> {entries, total} ; `PUT /api/tm` {src, tgt, source_text, target_text} ->
  {stored: [{tier, source_text, target_text}], notes} (human exact entry, plus a human pattern entry per sentence
  with protected tokens)
- Seed import: data/seed_tm.csv is imported at every start, INSERT-ONLY - it never overwrites a UI / PUT /api/tm edit
  (fix an existing seeded sentence through the UI, not by editing the CSV).

## Working rules for the coding agent
- Small steps. After each phase: run tests, run the app, update PROGRESS.md (what works, what's next, how to run),
  then `git add -A && git commit -m "PN: ..."` and `git push`.
- Never add a dependency that needs internet at runtime or a GPU. Pin versions in requirements.txt / package.json.
- Boring, readable code with plain-English docstrings — the student must explain it to judges.
- If something is slow or flaky, simplify; a working demo beats an ambitious broken one.
- Reuse allowed: ideas/code from ymoslem/DesktopTranslator (MIT) for CTranslate2 + SentencePiece + fastText LID +
  Indic sentence splitting; credit it in README. Do NOT copy code from repos without a licence (winstxnhdw/nllb-api)
  or from GPL/AGPL repos (i18n-ai-translate, TranslateBooksWithLLMs) — ideas only.
- Model download (P0 only): https://github.com/ymoslem/DesktopTranslator/releases/download/models/NLLB-200_distilled_600M_int8_ct2.zip
  (582,009,597 bytes, sha256 7200fafd17973779a0f8aaeb0e09dda96b0e89d3bf07b65c26cecab7e4a42f1f) -> models/nllb-200-distilled-600M-int8/.
  Language-ID model: https://raw.githubusercontent.com/ymoslem/DesktopTranslator/main/utils/lid.176.ftz -> models/lid.176.ftz.
- Licences for README: NLLB weights CC-BY-NC 4.0 (fine for a prototype, not for production); fastText lid.176
  CC-BY-SA 3.0; DesktopTranslator MIT. The backend interface lets a commercial-friendly model be swapped in:
  Mozilla Firefox Translations models (MPL-2.0; hi/ml/ta/ar exist and run on Android) or TranslateGemma (Gemma terms).
