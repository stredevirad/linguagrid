# Example Phase 1 exports (made with the app on 13 Dec 2026, IndicTrans2 200M, offline)

| File | What it is |
|---|---|
| `annual_maintenance.ml.variant.json` | Malayalam variant of the `annual_maintenance` template: machine strings plus three edits approved by a person (`block:recipient` paragraph, `block:services:col:lineTotal`, `totals:subtotal`) |
| `dictionary.ml.json` | Malayalam category labels by canonical ID: `seed` (starter-kit pack), `draft` (made by the engine), `approved` (`mountingType.ground_mounted`, edited in the UI) |
| `annual_maintenance.hi.variant.json` | Hindi variant, one approved edit (`totals:subtotal`) |
| `dictionary.hi.json` | Hindi labels |

Variants are keyed by `templateId` + `sourceVersion` (hash of the English template) + `locale` and are stored apart from
customer JSON (`data/proposals/variants/<templateId>/<locale>/<sourceVersion>.json`). Import them in the Proposals tab
("Import variant" / "Import dictionary") and render any customer: rendering never calls the model.
Drafts are machine output awaiting native review. 13 Dec self-review (evidence/glossary_review.md): ml
`totals:subtotal` ഉപമൊത്തം -> സബ്-ടോട്ടൽ (loanword policy); mountingType + serviceFrequency labels now match the reviewed
pack seeds (`seed`).
