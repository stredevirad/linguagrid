# UI smoke test (scripts/ui_smoke.py)

Run 2026-12-13 11:30 · Microsoft Edge (Playwright, channel msedge) · web/dist served as static files · API calls through the injected pywebview bridge into an in-process DesktopApi (temporary data folder).

| # | step | result | detail | time s |
|---|---|---|---|---|
| 01 | open app | PASS | LinguaGrid | 2.8 |
| 02 | playground en->ml | PASS | 'ഇൻവെർട്ടർ INV-03 അലാറം E-21 കാണിക്കുന്നു.\n\nഇലക്ട്രിക്കൽ തകരാർ പരിഹരിക്കുന്നതുവരെ അത് പുനരാ' · 1513 ms end-to-end · model 1434 ms · pre 76 · post 3 · 2 sen · 0.3 s · spinner | 2.1 |
| 03 | playground ml->en | PASS | 'The inverter E-21 shows.\n\nThe battery charge is 45%.' · 1247 ms end-to-end · model 1233 ms · pre 13 · post 1 · 2 sen · 0.1 s · spinner | 1.7 |
| 04 | playground en->hi | PASS | '12 मार्च 2026 को ग्रिड में बिजली का निर्यात 125.4 kWh था।\n\nGrid export → Export of electri' · 238 ms end-to-end · model 197 ms · pre 40 · post 1 · 1 sente · 0.2 s · spinner | 0.7 |
| 05 | playground hi->en | PASS | 'The E-21 alarm is visible on the inverter INV-03.\n\nThe battery is less than 20%.' · 183 ms end-to-end · model 176 ms · pre 6 · post 0 · 2 senten · 0.1 s · spinner | 0.6 |
| 06 | playground context: solar | PASS | പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്.

string → PV string (domain:s | 0.6 |
| 07 | playground context: general + hint 'sewing' | PASS | solar 'പി. വി. സ്ട്രിങ്ങിന് കേടുപാടുകൾ സംഭവിച്ചിട്ടുണ്ട്.' vs sewing 'നൂലിന് കേടുപാടുകൾ സംഭവിച്ചു.\n\nstring → thread (hin' | 0.6 |
| 08 | playground auto-repaired badge (unless sentence) | PASS | badge shown · 'ബാറ്ററി 20%-ന് മുകളിലല്ലാതെ ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യരുത്.' | 1.3 |
| 09 | playground flagged sentence shows the warning | PASS | ml->en: 'ഇൻവെർട്ടർ ഓഫ് ആണ്, ദയവായി പരിശോധിക്കുക.' | 0.9 |
| 10 | playground flagged: Use source | PASS |  | 0.1 |
| 11 | playground flagged: Edit | PASS |  | 0.1 |
| 12 | playground chunk mode (kit fragments) | PASS | 3 sentence(s) from 6 fragments · first sentence translated 145.6 ms after the first fragment (fed back to back) · with the kit's 400 ms betw | 1.6 |

Console errors: 0

Failed requests: 0


**Result: ALL PASS**
