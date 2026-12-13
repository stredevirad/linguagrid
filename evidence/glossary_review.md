# Glossary and label self-review (13 Dec 2026, U2)

The participant could not do a native review today, so the review was delegated to the coding agent (Claude, not a
native speaker of Malayalam or Hindi). Method for every term and label:
1. Read the draft, check it against the loanword policy: equipment and billing terms in Indian technical text are
   usually English loanwords in native script (ഇൻവെർട്ടർ, ബാറ്ററി, മീറ്റർ, ഗ്രിഡ്; इन्वर्टर, बैटरी). When a native coinage
   was doubtful, the loanword was used, sometimes with a short native gloss in brackets.
2. Back-translate the draft and the replacement with the reverse model (IndicTrans2 indic-en, offline, `engine.api.
   translate_texts`) and check that it does not collide with an everyday meaning (soil, defence, surgery, commission).
3. Where the bad meaning came from the model translating the English (not from a stored term), fix the cause with an
   English sense pre-edit in `packs/<l>/domains.json` (solar / service / billing / battery domains; general untouched).

Status in `packs/<l>/glossary.json` `reviewStatus`: `ai-reviewed` (this review) or `draft` (still doubtful). No term
is marked `approved`: that status is reserved for a native speaker.
`glossary.csv` has no ml or hi rows (every row is `all` or `ar`; it is the legacy Phase-0 file and Phase 2 does not
use it), so nothing there was changed.

Important: `glossary.json` `preferredTranslations` are the editable term list shown in the Packs tab. Before I3 the
engine only used `preserveExact` from it; see the git history (HANDOFF.md, removed in the release cleanup) for what uses them now.

## Changed terms (glossary.json)

| lang | term | old | new | back-translation of new | confidence | reason |
|---|---|---|---|---|---|---|
| ml | soiling | മണ്ണ് | പാനലുകളിലെ പൊടിയും അഴുക്കും | Dust and dirt on the panels | high | old = "soil" (wrong sense) |
| ml | temperature derating | താപനില കുറയുന്നു | ചൂട് കാരണമുള്ള ഉൽപ്പാദനക്കുറവ് | Lack of productivity due to heat | high | old = "temperature drops" (wrong sense) |
| ml | grid export | ഗ്രിഡിലേക്ക് വൈദ്യുതി കയറ്റുമതി ചെയ്യുക | ഗ്രിഡിലേക്കുള്ള വൈദ്യുതി കയറ്റുമതി | Electricity exports to the grid | high | old was a verb ("export to the grid"), the term is a noun |
| ml | irradiance | വികിരണശേഷി | സൗരവികിരണ തീവ്രത | Solar radiation intensity | high | old = "radiation capacity" |
| ml | performance ratio | പ്രകടന അനുപാതം | പെർഫോമൻസ് റേഷ്യോ (PR) | The Performance Ratio (PR) | high | KPI; technicians use the English term and "PR" |
| ml | preventive maintenance | പ്രതിരോധ പരിപാലനം | പ്രിവന്റീവ് മെയിന്റനൻസ് (തകരാറുകൾ തടയാനുള്ള പതിവ് പരിപാലനം) | Preventive maintenance (routine maintenance to prevent complications) | med | old back-translates as "Defence maintenance" (പ്രതിരോധ = defence/immunity) |
| ml | reactive maintenance | പ്രതിപ്രവർത്തനപരമായ പരിപാലനം | തകരാർ വന്ന ശേഷമുള്ള അറ്റകുറ്റപ്പണി | Repair after the breakdown | high | old = "functional maintenance" (chemistry word) |
| ml | power factor | പവർ ഘടകം | പവർ ഫാക്ടർ | Power Factor | high | half-translated; loanword policy |
| ml | curtailment | വെട്ടിക്കുറവ് | ഉൽപ്പാദന നിയന്ത്രണം | Production control | med | old = "the cut" |
| hi | solar string | सौर तार | पी. वी. स्ट्रिंग | P.V. String | high | old = "solar wire"; the engine's solar output already says पी. वी. स्ट्रिंग |
| hi | soiling | मिट्टी | पैनलों पर धूल और गंदगी | Dust and dirt on the panels | high | old = "soil" |
| hi | temperature derating | तापमान में गिरावट | गर्मी के कारण उत्पादन में कमी | Reduced production due to heat | high | old = "drop in temperature" |
| hi | commissioning | कमीशन | कमीशनिंग | Commissioning | high | कमीशन = "commission" (fee/bribe) |
| hi | irradiance | विकिरण | सौर विकिरण तीव्रता | Solar radiation intensity | high | old = "radiation" |
| hi | performance ratio | प्रदर्शन अनुपात | परफॉर्मेंस रेशियो (PR) | The performance ratio (PR) | high | loanword policy |
| hi | reactive maintenance | प्रतिक्रियाशील रखरखाव | खराबी के बाद मरम्मत | Repair after failure | high | literal coinage |
| hi | power factor | शक्ति कारक | पावर फैक्टर | The Power Factor | high | textbook term; loanword policy |
| hi | curtailment | कटौती | उत्पादन सीमित करना (कर्टेलमेंट) | Limiting production (cartelment) | med | कटौती alone reads as a power cut / deduction |

Unchanged after review (back-translation matched the meaning): inverter, solar string (ml), grid import, kW/kWp/kWh/
SOC/MPPT/DC/AC (kept exactly), insulation fault, earthing, commissioning (ml കമ്മീഷനിംഗ്), battery capacity,
overvoltage, circuit breaker, generation loss, validity, unit price, discount, tax; hi grid import/export,
preventive maintenance (निवारक रखरखाव, back = "preventive maintenance"), validity (वैधता), unit price, discount, tax.

## Category labels (Phase 1, by canonical ID)

The engine drafts every label the pack does not have. The one-word mountingType and serviceFrequency labels were the
worst drafts, so reviewed versions are now pack seeds (`packs/<l>/categories.json`); the six serviceId labels stay
missing in the pack on purpose so Localize still drafts them with the engine (brief: "translate missing category
labels with the local engine").

| lang | label | engine draft | back-translation | new (pack seed) | back-translation | confidence |
|---|---|---|---|---|---|---|
| ml | mountingType.rooftop | മേൽക്കൂര | Roof | മേൽക്കൂരയിൽ സ്ഥാപിച്ചത് | Installed on the roof | high |
| ml | mountingType.ground_mounted | ഗ്രൌണ്ട് മൌണ്ട് ചെയ്തിരിക്കുന്നു | The ground is mounted | നിലത്ത് സ്ഥാപിച്ചത് | Placed on the ground | high |
| ml | serviceFrequency.monthly | പ്രതിമാസം | On a monthly basis | മാസത്തിലൊരിക്കൽ | Once a month | high |
| ml | serviceFrequency.quarterly | ത്രൈമാസം | Quarterly | മൂന്ന് മാസത്തിലൊരിക്കൽ | Once in every three months | high |
| ml | serviceFrequency.half_yearly | അർദ്ധവർഷ | Half a year | ആറ് മാസത്തിലൊരിക്കൽ | Once in every six months | high |
| ml | serviceFrequency.annual | വാർഷികം | YEAR (also "anniversary") | വർഷത്തിലൊരിക്കൽ | Once a year | high |
| hi | mountingType.rooftop | छत | the roof | रूफटॉप | Rooftop | high (as in "रूफटॉप सोलर") |
| hi | mountingType.ground_mounted | ग्राउंड-माउंटेड | ground-mounted | (kept) | | high |
| hi | serviceFrequency.* | मासिक / तिमाही / अर्धवार्षिक / वार्षिक | Monthly / Quarterly / half-yearly / annual | (kept) | | high |

Engine-drafted serviceId labels (both languages back-translate correctly, kept as drafts): ml സോളാർ പാനൽ ക്ലീനിംഗ്,
ഇൻവെർട്ടർ പരിശോധന, ഇലക്ട്രിക്കൽ സുരക്ഷാ പരിശോധന, ബാറ്ററി പരിശോധന, പ്രകടന അവലോകനം, വിദൂര നിരീക്ഷണം; hi सौर पैनल की सफाई,
इन्वर्टर निरीक्षण, विद्युत सुरक्षा परीक्षण, बैटरी निरीक्षण, प्रदर्शन समीक्षा, दूरस्थ निगरानी.

## Template strings: wrong senses fixed at the cause (domains.json pre-edits, service/solar/billing domains)

Found by translating all 5 kit templates in ml and hi and back-translating.

| lang | source | before | after | rule |
|---|---|---|---|---|
| ml, hi | Dear {{customerName}}, we are pleased ... | {{customerName}}® ... (comma lost, ® invented) | {{customerName}}, ... | protect.with_style spaces a marker from a following , ; : (postfix rule 10 drops a stray ®/′; safeguard `symbol_added`) |
| ml | Report abnormal observations before further operation. | ... ശസ്ത്രക്രിയകൾക്ക് മുമ്പ് ("before surgeries") | ഉപകരണങ്ങൾ കൂടുതൽ ഉപയോഗിക്കുന്നതിന് മുമ്പ് | operation -> "further use of the equipment" / "operation of the equipment" (ml + hi) |
| ml | Subtotal | മൊത്തം ഉപഘടകം ("total sub-component") | സബ്-ടോട്ടൽ | Subtotal -> "Sub-total" (ml) |
| ml, hi | Line total | ആകെ വരി ("total row") / लाइन कुल | തുക / राशि ("amount") | line total -> "amount" |
| ml | Proposal reference: {{proposalId}} | നിർദ്ദേശ പരാമർശം ("proposal mention") | നിർദ്ദേശ റഫറൻസ് നമ്പർ | proposal reference -> "proposal reference number" (ml) |
| ml | ... performance review and preventive maintenance ... | പ്രതിരോധ പരിപാലനം ("defence maintenance") | തകരാറുകൾ തടയുന്നതിനായി ... പരിപാലനവും | preventive maintenance -> "maintenance to prevent breakdowns" (ml) |

Example exports: ml `totals:subtotal` ഉപമൊത്തം (flagged as uncertain) -> സബ്-ടോട്ടൽ.

## For native review after the event (low / medium confidence)

- ml curtailment ഉൽപ്പാദന നിയന്ത്രണം; hi curtailment उत्पादन सीमित करना (कर्टेलमेंट).
- ml preventive maintenance: loanword + gloss, and the ml pre-edit "maintenance to prevent breakdowns" changes word
  order in the performance_service template.
- ml performance review പ്രകടന അവലോകനം (പ്രകടനം can also mean a demonstration/procession; kept because it is the usual
  newspaper word for "performance").
- hi Tax: the template variant says टैक्स, the glossary says कर - both are common; pick one.
- ml "Prepared for {{customerName}}" -> ...-നായി തയ്യാറായി ("got ready for"); തയ്യാറാക്കിയത് would be better (the ml
  example variant has that as an approved edit).
- ml ഡിസ്കൌണ്ട് / സൌരോർജ്ജ use the older ൌ (U+0D4C) spelling; modern texts write ൗ. Readable either way.
- All `ai-reviewed` terms: a native speaker should confirm and set them to `approved`.
