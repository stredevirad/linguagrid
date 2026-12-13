# UI smoke test (scripts/ui_smoke.py)

Run 2026-12-13 12:01 · Microsoft Edge (Playwright, channel msedge) · web/dist served as static files · API calls through the injected pywebview bridge into an in-process DesktopApi (temporary data folder).

| # | step | result | detail | time s |
|---|---|---|---|---|
| 01 | open app | PASS | LinguaGrid | 2.8 |
| 02 | layout 1366x768 proposals | PASS | horizontal overflow 0px | 0.7 |
| 03 | layout 1366x768 playground | PASS | horizontal overflow 0px | 0.7 |
| 04 | layout 1366x768 packs | PASS | horizontal overflow 0px | 0.7 |
| 05 | layout 1920x1080 proposals | PASS | horizontal overflow 0px | 0.7 |
| 06 | layout 1920x1080 playground | PASS | horizontal overflow 0px | 0.7 |
| 07 | layout 1920x1080 packs | PASS | horizontal overflow 0px | 0.7 |
| 08 | fonts: Noto Malayalam + Devanagari bundled and loaded | PASS | loaded faces: ['Noto Sans', 'Noto Sans Arabic', 'Noto Sans Devanagari', 'Noto Sans Malayalam', 'Noto Sans Tamil'] | 0.1 |
| 09 | proposals: import template JSON | PASS | import_template.json | 0.2 |
| 10 | proposals: import customer JSON | PASS | import_customer.json | 0.1 |
| 11 | proposals ml: Localize | PASS | Translated 15 string(s), reused 0, drafted 6 label(s) · 2048 ms, 1 model call(s) · spinner shown | 3.3 |
| 12 | proposals ml: edit paragraph + label (typed) | PASS | paragraph saved=True, label saved=True, edit+label+site id in preview=True | 1.1 |
| 13 | proposals ml: Export variant JSON | PASS | ui_smoke_annual.ml.variant.json | 0.3 |
| 14 | proposals ml: Export dictionary JSON | PASS | dictionary.ml.json | 0.2 |
| 15 | proposals ml: exported variant keeps the edit as approved | PASS |  | 0.1 |
| 16 | proposals ml: reload + reopen saved variant | PASS |  | 0.7 |
| 17 | proposals ml: switch customer, render | PASS | Preview for DEMO-C-002 in Malayalam · 0 model calls to render · 14 machine, 1 approved | 0.6 |
| 18 | proposals ml: model unloaded, re-render from saved variant | PASS | loaded=[]; Preview for UI-SMOKE-C-11 in Malayalam · 0 model calls to render · 14 machine, 1 approved | 1.2 |
| 19 | proposals ml: total for UI-SMOKE-C-11 | PASS | shown '₹1,61,648.20', independent Decimal 161648.20 | 0.5 |
| 20 | proposals ml: total for DEMO-C-002 | PASS | shown '₹15,200.00', independent Decimal 15200.00 | 0.5 |
| 21 | proposals hi: Localize | PASS | Translated 15 string(s), reused 0, drafted 6 label(s) · 2093 ms, 1 model call(s) · spinner shown | 2.8 |
| 22 | proposals hi: edit paragraph + label (typed) | PASS | paragraph saved=True, label saved=True, edit+label+site id in preview=True | 1.0 |
| 23 | proposals hi: Export variant JSON | PASS | ui_smoke_annual.hi.variant.json | 0.2 |
| 24 | proposals hi: Export dictionary JSON | PASS | dictionary.hi.json | 0.2 |
| 25 | proposals hi: exported variant keeps the edit as approved | PASS |  | 0.1 |
| 26 | proposals hi: reload + reopen saved variant | PASS |  | 0.8 |
| 27 | proposals hi: switch customer, render | PASS | Preview for DEMO-C-002 in Hindi · 0 model calls to render · 14 machine, 1 approved | 0.6 |
| 28 | proposals hi: model unloaded, re-render from saved variant | PASS | loaded=[]; Preview for UI-SMOKE-C-11 in Hindi · 0 model calls to render · 14 machine, 1 approved | 1.2 |
| 29 | proposals hi: total for UI-SMOKE-C-11 | PASS | shown '₹1,61,648.20', independent Decimal 161648.20 | 0.5 |
| 30 | proposals hi: total for DEMO-C-002 | PASS | shown '₹15,200.00', independent Decimal 15200.00 | 0.5 |
| 31 | playground en->ml | PASS | 'ഇൻവെർട്ടർ INV-03 അലാറം E-21 കാണിക്കുന്നു.\n\nഇലക്ട്രിക്കൽ തകരാർ പരിഹരിക്കുന്നതുവരെ അത് പുനരാ' · 1695 ms end-to-end · model 1686 ms · pre 8 · post 1 · 2 sent · 0.3 s · spinner | 2.3 |
| 32 | playground ml->en | PASS | 'The inverter E-21 shows.\n\nThe battery charge is 45%.' · 1349 ms end-to-end · model 1337 ms · pre 11 · post 1 · 2 sen · 0.1 s · spinner | 1.8 |
| 33 | playground en->hi | PASS | '12 मार्च 2026 को ग्रिड में बिजली का निर्यात 125.4 kWh था।\n\nGrid export → Export of electri' · 266 ms end-to-end · model 256 ms · pre 9 · post 1 · 1 senten · 0.2 s · spinner | 0.7 |
| 34 | playground hi->en | PASS | 'The E-21 alarm is visible on the inverter INV-03.\n\nThe battery is less than 20%.' · 298 ms end-to-end · model 295 ms · pre 3 · post 1 · 2 senten · 0.1 s · spinner | 0.8 |
| 35 | playground context: solar | PASS | പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്.

string → PV string (domain:s | 0.7 |
| 36 | playground context: general + hint 'sewing' | PASS | solar 'പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്.' vs sewing 'നൂലിന് കേടുപാടുകൾ സംഭവിച്ചു.\n\nstring → thread (hin' | 0.5 |
| 37 | playground auto-repaired badge (unless sentence) | PASS | 'ബാറ്ററി 20%-ന് മുകളിലല്ലാതെ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്.' | 1.4 |
| 38 | playground flagged sentence shows the warning | PASS | ml->en: 'ഇൻവെർട്ടർ ഓഫ് ആണ്, ദയവായി പരിശോധിക്കുക.' | 1.0 |
| 39 | playground flagged: Use source | PASS |  | 0.1 |
| 40 | playground flagged: Edit | PASS |  | 0.2 |
| 41 | playground chunk mode (kit fragments) | PASS | 3 sentence(s) from 6 fragments · first sentence translated 190.2 ms after the first fragment (fed back to back) · with the kit's 400 ms betw | 1.7 |
| 42 | packs: remove ml | PASS | Malayalam മലയാളം ml	en-ml, ml-en	1.0.0	51 KB	not installed · ready to install	Install | 0.2 |
| 43 | playground: ml offered nowhere, clear 'not installed' note | PASS | From options ['English · English', 'Hindi · हिन्दी', 'Tamil · தமிழ்'] | 0.7 |
| 44 | playground: hi still translates without ml | PASS | इन्वर्टर ऑफ़लाइन है। | 0.6 |
| 45 | api: en->ml without the pack | PASS | status 200, warnings ['pack_missing'] | 0.1 |
| 46 | packs: re-import ml from packs/ml | PASS |  | 0.2 |
| 47 | playground: ml translates again | PASS | ഇൻവെർട്ടർ ഓഫ്‌ലൈനാണ്. | 1.5 |

Console errors: 0

Failed requests: 0


**Result: ALL PASS**
