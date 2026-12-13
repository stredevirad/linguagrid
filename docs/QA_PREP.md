# Q&A prep — 30 likely judge questions, short TRUE answers (with where to point)

Numbers: evidence/eval_report.md (raw vs pipeline), evidence/madlad_tuning.txt (speed/RAM),
evidence/marker_survival_madlad.txt (markers), evidence/verify_offline.txt (offline).

## Model and licences

1. **Which model, and why MADLAD-400?** MADLAD-400 3B MT (Google), int8 via CTranslate2. Apache-2.0, so commercial use
   and redistribution are allowed (a hard rule). It covers all six languages, kept 84/85 protected markers, and gave
   the best Malayalam on our known-bad lines. `engine/backends/madlad_ct2.py`.
2. **Why not NLLB-200?** We built P1–P8 on it, but its weights are CC-BY-NC (non-commercial) — the rules require
   commercial use. Swapped on 13 Dec; it is fully removed from the shipped path.
3. **Why not M2M100?** Measured: it kept only 21/85 protected markers and produced nonsense in Malayalam and Tamil.
4. **Why not an LLM?** Similar-quality LLMs are far slower on a CPU without a GPU; MADLAD is already ~1.2 s/sentence.
   The backend is one interface (`engine/backends/base.py`), so a better model can be swapped in.
5. **Did you fine-tune?** No. The rules give credit for fine-tuning only with measurable gains; we instead improved
   results with glossary, memory, protection and post-fixes, and measured that (eval/run_eval.py).
6. **Are all dependencies OK commercially?** Yes: THIRD_PARTY_LICENSES.md, generated offline by `scripts/licenses.py`
   from package metadata. One flagged-for-check line: docutils (public domain; a Sphinx doc-build dependency of
   indic-nlp-library, never imported). fastText lid.176 (CC-BY-SA) was removed.

## Offline and the "no inference server" rule

7. **How do you prove it's offline?** `scripts/verify_offline.py`: blocks every non-local connection inside the
   process (and records attempts, so a swallowed error still fails), then runs the whole demo through the desktop
   bridge. Result: 0 network attempts, 0 server sockets.
8. **The rules forbid a server that runs inference. Isn't FastAPI a server?** In the submitted app nothing listens
   for inference. `app_desktop.py`: the window's JS calls `window.pywebview.api.request(...)`, a direct Python call;
   `DesktopApi.request` hands it to the FastAPI app *in memory* (Starlette TestClient, no socket). The only listener
   is pywebview's static file server for the HTML/JS. `dev_server.bat` (HTTP API) is labelled developer-only.
9. **And the phone?** It downloads static JSON (`data/phone-pack/pack.json`) from `scripts/serve_phone.py`, Python's
   standard file server, which never imports the engine (test: `test_phone_server_never_imports_the_engine`) and
   answers POST with 501.
10. **Does the phone translate?** No. It shows content translated on the laptop and keeps it in localStorage; the
    service worker makes it reload offline. On-device translation is roadmap.

## The pipeline ("intelligent localization")

11. **What are the seven steps?** Exact memory → glossary rewrite → protect (`[N]` markers) → pattern memory →
    translate → restore + post-fixes + glossary replace → validate + retry ladder → store. `engine/pipeline.py`
    (`localize_batch`).
12. **What gets protected?** Placeholders (`{x}`, `{{x}}`, `%s`, `%1$s`), HTML/Markdown tags, numbers with units,
    money, dates/times, IDs and error codes (INV-02, E-21, SY-1042), URLs, emails, and glossary DNT terms (brands).
    `engine/protect.py`.
13. **What if the model loses a marker?** Retry ladder in `pipeline.py`: (1) `[N]` markers, (2) re-translate with
    `ZZNZZ` markers, (3) split around the token and translate the pieces (flag `fallback_split`, amber), (4) keep the
    best attempt, append the missing token, flag `needs_review` (red). A token is never silently dropped.
14. **Why `[N]` markers?** Best of 7 styles on NLLB (82/85) and 84/85 on MADLAD. ZZNZZ is weaker on MADLAD (70/85),
    so it is only a retry.
15. **Exact vs pattern memory?** Exact = same sentence. Pattern = same sentence with the protected parts masked
    ("Generated [0] today."), so one correction covers every number. `engine/tm.py`.
16. **Can stale translations leak after a change?** No: machine entries are keyed by glossary hash + post-fix rule
    version + model id (`pipeline.machine_tm_version`). Human entries have no key and always win.
17. **Glossary rule types?** `dnt` (never translate), `rewrite` (pre-edit the English: "soiling" → "dust on the
    panels"), `replace` (post-edit the target, optionally only if the English contains a word: Arabic محول → عاكس
    only when the source says "inverter" and not "transformer"). `data/glossary.csv`, `engine/glossary.py`.
18. **Don't rewrites over-correct?** Rewrites are multi-word or unambiguous; never bare "generation", "plant",
    "yield". Control line: "Weekly report generation is scheduled for Monday." is left untouched (test
    `test_report_generation_is_not_rewritten`).
19. **What post-fixes, and why?** Measured quirks: colon → visarga/aytham; Hindi "." → "।"; Malayalam old-style ZWJ
    chillus → atomic chillus (MADLAD writes ര്‍ for ർ); broken chillus re-joined; ZWNJ in ഓഫ്‌ലൈൻ. From the native
    review. `engine/postfix.py`.
20. **How is language detected?** Script first (Devanagari, Malayalam, Tamil, Arabic are unique). Latin text: Swahili
    vs English word lists, then a "word shape" tie-break (Swahili words end in vowels). No language-ID model.
    `engine/detect.py`.

## Formats and templates

21. **Which formats?** i18next/React Native JSON (keys never translated, incremental sync), chat, plain text, HTML,
    Markdown, DOCX (run formatting, tables, RTL). `engine/formats/`.
22. **What are reusable templates?** Translate a report/quote/form once; "Fill" renders any language instantly with
    no model call, with locale formatting (lakh grouping ₹1,25,000, KSh, Arabic-Indic digits, bidi-safe Arabic
    values). `engine/templates.py`, `engine/locale_fmt.py`.
23. **How would SolYield's React Native app use it?** The phone pack contains `bundles/<lang>.json` in i18next format,
    the same shape as `sample_content/field_app.en.json`; the app ships or downloads them once.

## Quality, evaluation, performance

24. **What did you measure?** `eval/run_eval.py`, memory disabled for every system, raw MADLAD vs LinguaGrid
    no_glossary vs full, on 42 new held-out SolYield sentences + the 19 app strings in 5 languages: token survival,
    brand/ID survival, tag balance, known wrong-sense words, Hindi danda, Malayalam chillus, speed, chrF on our human
    references. See evidence/eval_report.md for the numbers.
25. **Caveats?** The reference sentences also guided glossary rules, so chrF is optimistic; ar/sw references (2 each)
    are not native-checked; exact-string checks show the engineering works, not fluency.
26. **How fast, how much RAM?** On a Core Ultra 5 125H: load ~9 s; ~1.2 s/sentence batched, ~3 s single; peak RAM
    5.2 GB during load, 2.9 GB steady. Memory hits and template fills are instant.
27. **Who checked the translations?** Malayalam, Hindi and Tamil: native review by me; 56 corrections are in
    `data/seed_tm.csv` and always win. Arabic and Swahili: not native-reviewed (honest limitation).

## Process

28. **What did AI coding tools do vs you?** Tools wrote most code under my direction. I chose the model after the
    measurements, found the failure cases (placeholders, jargon, the Malayalam chillus), did the native review of
    Malayalam/Hindi/Tamil, and decided the rules (which terms to rewrite, Arabic inverter rule conditions, the
    no-server architecture after reading the rules).
29. **What doesn't work yet?** On-device translation on the phone; Arabic/Swahili native review; speed on long new
    documents; Expo app not built; Hinglish.
30. **What would you do next for SolYield?** A smaller commercial-friendly on-device model for Android, an Expo app on
    the phone pack, glossary mining from SolYield's past reports, native review for Arabic/Swahili.
