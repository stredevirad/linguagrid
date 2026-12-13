# Proposal robustness (I4, real model)

`scripts/proposal_matrix.py`, 2026-12-13 11:25. Temporary store (no personal data).

## Localize (real IndicTrans2 200M, one batched call per template and language)

| template | lang | strings | drafted labels | model ms |
|---|---|---|---|---|
| annual_maintenance | ml | 15 | 6 | 2009.8 |
| annual_maintenance | hi | 15 | 6 | 551.4 |
| asset_care | ml | 15 | 0 | 617.2 |
| asset_care | hi | 15 | 0 | 498.0 |
| performance_service | ml | 15 | 0 | 662.5 |
| performance_service | hi | 15 | 0 | 489.0 |
| safety_service | ml | 15 | 0 | 541.2 |
| safety_service | hi | 15 | 0 | 414.4 |
| service_renewal | ml | 16 | 0 | 601.5 |
| service_renewal | hi | 16 | 0 | 484.5 |

## Render matrix: 150/150 pass (5 templates x 10 customers x en/ml/hi)

Model forbidden during rendering (0 model calls); 287 ms for all 150 renders (1.9 ms each).

## Fuzzed inputs (annual_maintenance + DEMO-C-006 base): none crashed

| variation | lang | issues shown | total |
|---|---|---|---|
| new text block | en | (none - nothing is wrong) | ₹1,57,394.30 |
| new text block | ml | missing_string, stale_variant | ₹1,57,394.30 |
| new text block | hi | missing_string, stale_variant | ₹1,57,394.30 |
| conditionalText on another field | en | condition_field_missing | ₹1,57,394.30 |
| conditionalText on another field | ml | condition_field_missing, stale_variant | ₹1,57,394.30 |
| conditionalText on another field | hi | condition_field_missing, stale_variant | ₹1,57,394.30 |
| service ID not in the dictionary | en | missing_label | ₹1,62,306.05 |
| service ID not in the dictionary | ml | missing_label | ₹1,62,306.05 |
| service ID not in the dictionary | hi | missing_label | ₹1,62,306.05 |
| unknown enum value | en | missing_label | ₹1,57,394.30 |
| unknown enum value | ml | missing_label | ₹1,57,394.30 |
| unknown enum value | hi | missing_label | ₹1,57,394.30 |
| missing optional fields | en | missing_value | ₹1,44,200.00 |
| missing optional fields | ml | missing_value | ₹1,44,200.00 |
| missing optional fields | hi | missing_value | ₹1,44,200.00 |
| non-INR currency | en | currency_note | $1,57,394.30 |
| non-INR currency | ml | currency_note | $1,57,394.30 |
| non-INR currency | hi | currency_note | $1,57,394.30 |
| large amount | en | (none - nothing is wrong) | ₹12,34,567.89 |
| large amount | ml | (none - nothing is wrong) | ₹12,34,567.89 |
| large amount | hi | (none - nothing is wrong) | ₹12,34,567.89 |
| discount and tax together | en | (none - nothing is wrong) | ₹1,48,886.50 |
| discount and tax together | ml | (none - nothing is wrong) | ₹1,48,886.50 |
| discount and tax together | hi | (none - nothing is wrong) | ₹1,48,886.50 |
| zero quantity | en | zero_quantity | ₹46,061.30 |
| zero quantity | ml | zero_quantity | ₹46,061.30 |
| zero quantity | hi | zero_quantity | ₹46,061.30 |
| bad and negative numbers | en | bad_number, negative_value | ₹1,21,483.95 |
| bad and negative numbers | ml | bad_number, negative_value | ₹1,21,483.95 |
| bad and negative numbers | hi | bad_number, negative_value | ₹1,21,483.95 |
