# Paragraph latency (one long paragraph per direction)

`scripts/paragraph_latency.py`, 2026-12-13 15:28, real IndicTrans2 200M, beam 2, warm, uncached, 5 timed runs each. Inputs: the ...-30 paragraphs of eval/hidden_like_2.jsonl. Target from the brief owner: < 500 ms.

| direction | words | sentences | median ms | min ms | model ms | ms / word | chunk mode: first sentence ms |
|---|---|---|---|---|---|---|---|
| en-ml | 259 | 13 | 2550.0 | 2247.2 | 2528.1 | 9.85 | 277.0 |
| en-hi | 259 | 13 | 2126.3 | 1977.7 | 2093.7 | 8.21 | 268.0 |
| ml-en | 87 | 9 | 589.4 | 472.2 | 582.6 | 6.77 | 171.0 |
| hi-en | 162 | 10 | 792.1 | 622.7 | 785.1 | 4.89 | 160.1 |

## Typical paragraph (3-4 sentences, 60-90 English words; 5 per direction)

TYPICAL in the script. The ml / hi sources are the engine's own translations of the English paragraphs (Indic word counts are lower: words join). Median over the 5 paragraphs of each one's median.

| direction | paragraphs | words | median ms | slowest paragraph ms | model ms | chunk mode: first sentence ms |
|---|---|---|---|---|---|---|
| en-ml | 5 | 60-66 | 1110.1 | 2437.8 | 1098.0 | 401.3 |
| en-hi | 5 | 60-66 | 540.1 | 679.1 | 528.0 | 240.1 |
| ml-en | 5 | 37-49 | 361.8 | 621.8 | 352.9 | 148.3 |
| hi-en | 5 | 57-84 | 368.6 | 424.1 | 362.6 | 160.8 |
