# UI smoke test (scripts/ui_smoke.py)

Run 2026-12-13 10:57 · Microsoft Edge (Playwright, channel msedge) · web/dist served as static files · API calls through the injected pywebview bridge into an in-process DesktopApi (temporary data folder).

| # | step | result | detail | time s |
|---|---|---|---|---|
| 01 | open app | PASS | LinguaGrid | 2.7 |
| 02 | playground en->ml | PASS | 'ഇൻവെർട്ടർ INV-03 അലാറം E-21 കാണിക്കുന്നു.\n\nപിഴവ് പരിഹരിക്കുന്നതുവരെ അത് പുനരാരംഭിക്കരുത്.' · 1753 ms end-to-end · model 1670 ms · pre 79 · post 4 · 2 sen · 0.3 s · spinner | 2.4 |
| 03 | playground ml->en | PASS | 'The inverter E-21 shows.\n\nThe battery charge is 45%.' · 1221 ms end-to-end · model 1214 ms · pre 7 · post 1 · 2 sent · 0.1 s · spinner | 1.6 |
| 04 | playground en->hi | PASS | '12 मार्च 2026 को ग्रिड में बिजली का निर्यात 125.4 kWh था।\n\nGrid export → Export of electri' · 362 ms end-to-end · model 324 ms · pre 38 · post 1 · 1 sente · 0.1 s · spinner | 0.8 |
| 05 | playground hi->en | PASS | 'The E-21 alarm is visible on the inverter INV-03.\n\nThe battery is less than 20%.' · 268 ms end-to-end · model 259 ms · pre 8 · post 0 · 2 senten · 0.2 s · spinner | 0.7 |
| 06 | playground context: solar | PASS | പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്.

string → PV string (domain:s | 0.6 |
| 07 | playground context: general + hint 'sewing' | PASS | solar 'പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്.' vs sewing 'നൂലിന് കേടുപാടുകൾ സംഭവിച്ചു.\n\nstring → thread (hin' | 0.6 |
| 08 | playground auto-repaired badge (unless sentence) | PASS | badge shown · 'ബാറ്ററി 20%-ന് മുകളിലല്ലാതെ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്.' | 1.2 |
| 09 | playground flagged sentence shows the warning | PASS | ml->en: 'ഇൻവെർട്ടർ ഓഫ് ആണ്, ദയവായി പരിശോധിക്കുക.' | 1.0 |
| 10 | playground flagged: Use source | PASS |  | 0.1 |
| 11 | playground flagged: Edit | PASS |  | 0.1 |

Console errors: 0

Failed requests: 0


**Result: ALL PASS**
