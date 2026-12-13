# Evaluation: what the pipeline adds on top of the bare model

Run (real model, ~25-35 min on a Core Ultra 5 125H):

```powershell
.venv\Scripts\python eval\run_eval.py
```

Writes `evidence/eval_report.md` (human-readable) and `eval/results.json` (every output, for checking by hand).

## Systems

All three start from an **empty translation memory**, so the numbers measure the engineering, not remembered human
answers.

| System | What it is |
|---|---|
| `raw` | the bare MADLAD-400 3B model |
| `no_glossary` | LinguaGrid without the glossary: protection + post-fixes + retry ladder |
| `full` | LinguaGrid: glossary + protection + post-fixes + retry ladder |

## Test sets

- **Held-out (no references needed):** `eval/stress_set.jsonl`, 42 new SolYield-style sentences written on 13 Dec and
  never used to tune rules (alerts, chat, report lines, quotes, HTML/Markdown snippets, placeholders of every style,
  IDs, money, units), plus the 19 strings of `sample_content/field_app.en.json`. Five target languages each.
- **Reference set:** `data/seed_tm.csv`, human translations (ml 40, hi 9, ta 7 reviewed natively; ar 2, sw 2 not
  native-reviewed).

## Metrics (all in `eval/metrics.py`, unit-tested in `tests/test_eval_metrics.py`)

| Metric | Meaning |
|---|---|
| Protected tokens kept | every placeholder, tag, number+unit, money amount, ID/code, URL in the source appears exactly once in the output |
| Brands/IDs kept | SolYield, inverter brands, site/asset IDs, error codes stay in Latin script |
| Tags balanced | HTML/Markdown markup still opens and closes |
| Known wrong-sense words | measured mistakes (crop "yield", "faeces" for soiling, Arabic "transformer"/"your office", human "generation"…) |
| Hindi danda / Malayalam atomic chillus | script conventions from the native review |
| chrF | sacrebleu chrF against the human references |
| Speed | seconds per sentence, retry-ladder use |

## Caveats (say these if asked)

- The reference sentences also informed the glossary rules, so chrF on them is optimistic for `full`.
- The exact-string checks show that nothing is broken or mistranslated in known ways; they do not measure fluency.
- Arabic and Swahili references (2 each) are not native-checked.
- One run with beam search (beam 2): the numbers are reproducible for a given model, glossary and post-fix version.
