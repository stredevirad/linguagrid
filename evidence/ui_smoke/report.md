# UI smoke test (scripts/ui_smoke.py)

Run 2026-12-13 11:26 · Microsoft Edge (Playwright, channel msedge) · web/dist served as static files · API calls through the injected pywebview bridge into an in-process DesktopApi (temporary data folder).

| # | step | result | detail | time s |
|---|---|---|---|---|
| 01 | open app | PASS | LinguaGrid | 2.7 |
| 02 | proposals: import template JSON | PASS | import_template.json | 0.2 |
| 03 | proposals: import customer JSON | PASS | import_customer.json | 0.2 |
| 04 | proposals ml: Localize | PASS | Translated 15 string(s), reused 0, drafted 6 label(s) · 2087 ms, 1 model call(s) · (finished before the spinner check) | 3.3 |
| 05 | proposals ml: edit paragraph + label (typed) | PASS | paragraph saved=True, label saved=True, edit+label+site id in preview=True | 1.1 |
| 06 | proposals ml: Export variant JSON | PASS | ui_smoke_annual.ml.variant.json | 0.3 |
| 07 | proposals ml: Export dictionary JSON | PASS | dictionary.ml.json | 0.2 |
| 08 | proposals ml: exported variant keeps the edit as approved | PASS |  | 0.1 |
| 09 | proposals ml: reload + reopen saved variant | PASS |  | 0.7 |
| 10 | proposals ml: switch customer, render | PASS | Preview for DEMO-C-002 in Malayalam · 0 model calls to render · 14 machine, 1 approved | 0.6 |
| 11 | proposals ml: model unloaded, re-render from saved variant | PASS | loaded=[]; Preview for UI-SMOKE-C-11 in Malayalam · 0 model calls to render · 14 machine, 1 approved | 1.2 |
| 12 | proposals ml: total for UI-SMOKE-C-11 | PASS | shown '₹1,61,648.20', independent Decimal 161648.20 | 0.5 |
| 13 | proposals ml: total for DEMO-C-002 | PASS | shown '₹15,200.00', independent Decimal 15200.00 | 0.5 |
| 14 | proposals hi: Localize | PASS | Translated 15 string(s), reused 0, drafted 6 label(s) · 1925 ms, 1 model call(s) · spinner shown | 2.7 |
| 15 | proposals hi: edit paragraph + label (typed) | PASS | paragraph saved=True, label saved=True, edit+label+site id in preview=True | 1.0 |
| 16 | proposals hi: Export variant JSON | PASS | ui_smoke_annual.hi.variant.json | 0.1 |
| 17 | proposals hi: Export dictionary JSON | PASS | dictionary.hi.json | 0.2 |
| 18 | proposals hi: exported variant keeps the edit as approved | PASS |  | 0.1 |
| 19 | proposals hi: reload + reopen saved variant | PASS |  | 0.8 |
| 20 | proposals hi: switch customer, render | PASS | Preview for DEMO-C-002 in Hindi · 0 model calls to render · 14 machine, 1 approved | 0.6 |
| 21 | proposals hi: model unloaded, re-render from saved variant | PASS | loaded=[]; Preview for UI-SMOKE-C-11 in Hindi · 0 model calls to render · 14 machine, 1 approved | 1.2 |
| 22 | proposals hi: total for UI-SMOKE-C-11 | PASS | shown '₹1,61,648.20', independent Decimal 161648.20 | 0.5 |
| 23 | proposals hi: total for DEMO-C-002 | PASS | shown '₹15,200.00', independent Decimal 15200.00 | 0.5 |

Console errors: 0

Failed requests: 0


**Result: ALL PASS**
