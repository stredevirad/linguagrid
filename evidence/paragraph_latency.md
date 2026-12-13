# Paragraph latency (one long paragraph per direction)

`scripts/paragraph_latency.py`, 2026-12-13 12:37, real IndicTrans2 200M, beam 2, warm, uncached, 5 timed runs each. Inputs: the ...-30 paragraphs of eval/hidden_like_2.jsonl. Target from the brief owner: < 500 ms.

| direction | words | sentences | median ms | min ms | model ms | ms / word | chunk mode: first sentence ms |
|---|---|---|---|---|---|---|---|
| en-ml | 259 | 13 | 1858.7 | 1802.3 | 1839.9 | 7.18 | 225.7 |
| en-hi | 259 | 13 | 1920.5 | 1727.6 | 1894.4 | 7.42 | 266.2 |
| ml-en | 87 | 9 | 574.8 | 447.7 | 568.6 | 6.61 | 151.2 |
| hi-en | 162 | 10 | 764.0 | 749.7 | 756.9 | 4.72 | 157.2 |
