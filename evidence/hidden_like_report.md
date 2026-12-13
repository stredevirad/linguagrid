# Hidden-text stress set: before / after (I1, 13 Dec 2026)

Set: `eval/hidden_like.jsonl` (made by `eval/make_hidden_like.py`), 160 NEW inputs written today, none from the
starter kit: 40 English sources x 2 targets (en->ml, en->hi) and 40 native Malayalam + 40 native Hindi sources (ml->en,
hi->en), including code-mixed lines ("ഇൻവെർട്ടർ E-21 കാണിക്കുന്നു, grid export 125.4 kWh"). Content: signed numbers
(-2.5 kW, -0.5 A), ranges (20–80%, 8–9 A), times (4:30 PM, 06:45), dates (15/01/2027, 2027-02-05, 10 March 2027,
1 February, 3 Jan 2027), ₹ / $ / €, IDs and alarm codes (INV-2027-0042, SR-4471, E-21, DEMO-PV-2204, M-5521),
negation and conditions (not / never / unless / until / only if), direction pairs (increase/decrease, import/export,
charge/discharge), four multi-sentence passages per direction, and 10 general texts per direction (news, logistics,
cooking, sewing) that must not get solar terms.

Runner: `scripts/hidden_like.py --tag before|after` -> `evidence/hidden_like_<tag>.json` + `.md` (every output, with a
back-translation for en->xx). engine/api.translate, real IndicTrans2 200M, uncached.

## Summary

| direction | inputs | inputs with an error: before -> after | errors | warnings | general-text leaks |
|---|---|---|---|---|---|
| en-ml | 40 | 5 -> 0 | 6 -> 0 | 0 -> 0 | 0 -> 0 |
| en-hi | 40 | 2 -> 0 | 2 -> 0 | 0 -> 0 | 0 -> 0 |
| ml-en | 40 | 5 -> 0 | 6 -> 0 | 4 -> 1 | 0 -> 0 |
| hi-en | 40 | 6 -> 0 | 7 -> 0 | 6 -> 0 | 0 -> 0 |

(info notes, unchanged: 5 per en->xx direction = the "ambiguous word, choose a domain" notes on general texts.)
The one remaining warning is a real catch: ml "ബ്രേക്കർ ട്രിപ്പ് ആയാൽ ഉടൻ ഞങ്ങളെ വിളിക്കുക" -> "Give us a call as soon as
you have a breaker trip" (the "if" became "as soon as").

## Systematic causes found and fixed (no sentence is special-cased)

| # | what went wrong (examples) | cause | fix |
|---|---|---|---|
| 1 | ml/hi -> en: E-21 -> "E21"; 15/01/2027 -> "15 / 01 / 2022.pdf"; ₹640 -> "640"; 45 °C -> "45 ° C"; 22/01/2027 -> "22 / 01 / 27" | Indic -> English hid no values from the model (mask_values=False) | `protect.XX_EN_KINDS`: hide codes, money, ISO and slash dates and °C values for Indic -> English (plain numbers, %, times stay visible: the model copies them). New patterns `slash_date`, `degree` |
| 2 | en -> ml: "on 1 February" -> "ഫെബ്രുവരി ഒന്നിന്" (day as a word, number lost) | day + month name without a year was not protected | new `day_month` pattern (ml/ta; Hindi kept digits and wrote worse grammar with it hidden), localized by `localize_dates` with Babel (ഫെബ്രുവരി 1, 1 फ़रवरी) |
| 3 | ml/hi -> en: "shows, grid export" -> "shows : Grid export" | model writes " : " for an Indic comma | post-fix rule 11 `fix_comma_read_as_colon` (only when the source has commas and no colon) |
| 4 | "₹2,450," was masked with its trailing comma | money regex allowed a trailing comma | money amounts must end in a digit |
| 5 | false "negation lost": ml ലഭിച്ചില്ലെങ്കിൽ ("if not received"), മൂലമല്ല ("not because of") | ml negation cues lacked these endings | pack cues `-ില്ലെങ്കിൽ`, `-മല്ല` |
| 6 | false "condition lost": ml പ്രത്യക്ഷപ്പെട്ടാൽ ("if it appears"); hi "तभी ... जब" ("only if") | conditional verb endings (-ാൽ) and तभी were not cues | ml `-ട്ടാൽ -ച്ചാൽ -ത്താൽ -യാൽ ...` (`!എന്നാൽ` = "but" excluded); hi `तभी`, until `जब तक`, `ने तक` |
| 7 | false "until lost" (ml/hi -> en): "80% വരെ" -> "to 80%", "अभी तक" -> "yet", "12 मिनट तक" -> "for 12 minutes" | വരെ / तक also mean "up to", "so far", a duration | the English check also accepts to / for / yet / through / within / so far |
| 8 | false "negation lost" (hi -> en): "isn't available" | English negation regex had no generic n't | `\w+n't` |
| 9 | false "month missing": ml നവംബറിലെ (inflected), hi फ़रवरी (nukta), ml മേയ് (Babel), "You may 3 times" (verb) | exact-string month check, case-insensitive "may" | month stems for ml chillu endings, nukta-insensitive compare, Babel spellings, capitalised month names, "May" only next to a day number |

Tests added: tests/test_engine_units.py (marker spacing, stray symbols, comma-as-colon, month check, XX_EN_KINDS).

## Outputs that still look wrong (model quality, not fixed; for native review)

- ml -> en "നെറ്റ് മീറ്ററിംഗ് ക്രെഡിറ്റ് ₹640 ... ചേർത്തു" (was added) -> "Add Net Metering Credit ₹640 to your account" (tense).
- hi -> en "तकनीशियन मीटर M-5521 बदलेगा" -> "The technician meter will change to M-5521" (word order).
- hi -> en "अर्थिंग" -> "The earth"; "सर्विस टिकट ... बंद" -> "discontinued" (closed).
- ml -> en sewing "നൂൽ സൂചിയിൽ കോർത്ത് രണ്ട് തവണ കെട്ടുക" -> "Twice tie the cord on the yarn needle".
- en -> ml "₹12,450.75-ലെ നിങ്ങളുടെ ഇൻവോയ്സ്" ("your invoice in ₹12,450.75") - awkward with two adjacent values.

## After I2 (auto-repair, `evidence/hidden_like_after_i2.md`)

Same 160 inputs, auto-repair on: 0 inputs with an error or warning in all four directions; 1 sentence auto-repaired
(ml -> en "ബ്രേക്കർ ട്രിപ്പ് ആയാൽ ഉടൻ ഞങ്ങളെ വിളിക്കുക": the first translation "Give us a call as soon as you have a breaker
trip" lost the "if"; the n-best candidate "Give us a call soon if you have a breaker trip" passes). The brief's own
example "Do not export power to the grid unless the battery is above 20%." (en -> ml, the bare model turns "unless"
into "if") is repaired by the n-best step: ...മുകളിലല്ലാതെ ... ചെയ്യരുത് ("do not export other than when above 20%").
