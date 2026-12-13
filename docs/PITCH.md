# Pitch

Numbers marked ⟨eval⟩ come from evidence/eval_report.md (raw model vs LinguaGrid, memory disabled). Say the real
figure from that file's headline table.

## 60 seconds

"SolYield's app talks to homeowners in Kochi, installers in Chennai and site managers in Nairobi. We tested an open
translation model on SolYield's own kind of text. It broke `{{customer}}` in all five languages, spelled SolYield
in Hindi letters, called the inverter a transformer in Arabic, and in Tamil it translated 'soiling' as 'faeces'.
You can't ship that.

LinguaGrid wraps an open, commercially-licensed model — Google's MADLAD-400 — in a seven-step localization pipeline:
it hides what must not change, fixes solar jargon with an editable glossary, checks every sentence and retries,
and remembers human corrections. Measured against the raw model with memory switched off, it keeps ⟨eval: tokens
kept⟩ of protected placeholders and numbers instead of ⟨raw⟩, and removes ⟨eval⟩ wrong-sense words.

It runs entirely on this laptop with Wi-Fi off, inside one desktop app — no server runs the AI, as the rules
require. Reports become templates: translate once, fill every week instantly. And the field app's strings go to the
phone as plain files, so it keeps working after I unplug it."

## 3 minutes

1. **Problem (30 s).** Same opening as above, then show the Compare view live with the `{{customer}}` sentence.
2. **What we built (60 s).** The seven steps in one breath: memory → glossary → protect → pattern memory → model →
   restore and fix → check and retry → remember. Point at the amber/red flags: "it never silently drops a token".
   Malayalam: "our native review found the model splits Malayalam letters (chillus); we fix them automatically."
3. **Proof (45 s).** Eval headline table: raw vs no_glossary vs full, on 42 new sentences never used for tuning +
   the app strings, five languages. verify_offline table: 0 network attempts, 0 server sockets. Licence table:
   everything commercial-OK.
4. **SolYield fit (30 s).** App strings in i18next JSON with incremental sync (only changed keys hit the model);
   chat for the first-contact assistant; weekly health reports and AMC quotes as templates with lakh grouping and
   Arabic RTL; static bundles for the React Native app.
5. **Honest limits + next (15 s).** ~1.2 s per new sentence on a CPU; Arabic/Swahili need a native review; phone
   shows pre-localized content — on-device translation is next.

## 2-minute demo video shot list (if the submission needs a video)

| # | Time | Shot | Voice-over |
|---|---|---|---|
| 1 | 0:00–0:10 | Taskbar: Wi-Fi off; LinguaGrid window with green OFFLINE badge | "Everything runs on this laptop, offline, in one app." |
| 2 | 0:10–0:35 | Translate tab, Compare on, `{{customer}}` sentence → hi/ml/ar | "Raw model breaks placeholders and brand names; LinguaGrid keeps them." |
| 3 | 0:35–0:55 | Plant-yield/soiling sentence → ta/ar/sw, Glossary off vs LinguaGrid | "The solar glossary fixes jargon: no more crops, ropes or faeces." |
| 4 | 0:55–1:15 | App UI strings: phone preview Arabic RTL → Malayalam; add a key → sync "1 translated / 19 reused" | "Only new strings hit the model." |
| 5 | 1:15–1:30 | Chat replay (ml, hi, sw auto-detected) | "First-contact chat in the owner's language." |
| 6 | 1:30–1:45 | Templates: maintenance quote ₹1,25,000; Arabic with Arabic-Indic digits | "Translate once, fill every week." |
| 7 | 1:45–1:55 | eval_report.md headline + verify_offline "OFFLINE OK - no inference server" | "Measured, and verified offline." |
| 8 | 1:55–2:00 | Phone unplugged, reloads in Malayalam | "And the phone keeps working." |
