# LinguaGrid benchmarks (desktop, measured) - final build

`scripts/benchmark.py`, run 3 times in a row on 13 Dec 2026 ~15:20 IST on the final engine (commit before the submission tag; per-run files: [benchmark_final_r1.md](benchmark_final_r1.md), [r2](benchmark_final_r2.md), [r3](benchmark_final_r3.md)). Every number below is the **median of the 3 runs' medians**. Intel Core Ultra 5 125H, 16 GB, Windows 11, CPU only, IndicTrans2 distilled 200M int8 (CTranslate2), beam 2, 6 threads. Warm, **uncached**, end-to-end (`engine/api.translate`: split, context, protection, model, post-fixes, retries, safeguards, auto-repair). Inputs: every sentence (short) and every passage of the starter kit's T01-T05 **source** files. Baseline = the bare model on identical inputs.

**Machine conditions:** the laptop had been running model jobs for hours (warm) and Windows Defender (MsMpEng) was active; heavy apps were not running. Short-message medians are 1.06-1.21x this morning's ([benchmark_before_13dec.md](benchmark_before_13dec.md), commit before the event work). The bare model slowed by the same amount, and the **engine's own overhead** (customized minus model-only median) is unchanged: 3.5-7.0 ms per short message today, 3.0-4.9 ms this morning, 4.9-7.1 ms per passage.

| direction | short median / P95 | passage median | model-only short median | engine overhead (short) | this morning short median | safeguard errors baseline → LinguaGrid (sentences; passages) |
|---|---|---|---|---|---|---|
| en → ml | 153 / 417 ms | 370 ms | 147 ms | 6.1 ms | 137 ms | 16 → 0; 16 → 0 |
| ml → en | 87 / 144 ms | 191 ms | 83 ms | 4.0 ms | 72 ms | 5 → 0; 5 → 0 |
| en → hi | 170 / 304 ms | 310 ms | 163 ms | 7.0 ms | 146 ms | 16 → 0; 16 → 0 |
| hi → en | 82 / 170 ms | 173 ms | 79 ms | 3.8 ms | 78 ms | 6 → 0; 6 → 0 |
| en → ta (optional) | 155 / 352 ms | 334 ms | 148 ms | 6.8 ms | 140 ms | 16 → 0; 16 → 0 |
| ta → en (optional) | 89 / 184 ms | 194 ms | 86 ms | 3.5 ms | 81 ms | 5 → 0; 5 → 0 |

- **Context contrast:** 33/33 in every run.
- **Memory:** +521-524 MB RSS after loading both models (523 in the middle run); peak process 1173 MB over a whole run (all three runs 1169, 1173, 1172 MB).
- **Cold init:** 1.01-1.13 s per model with the OS file cache warm; 4.5-6.4 s for both after a reboot (evidence/it2_tuning.md).
- **Size:** two model assets shared by all packs: model.bin 847.2 MB per direction (847,151,318 B en-indic, 847,167,702 B indic-en); the whole model folder incl. vocabularies is 856.2 / 856.3 MB (MB = 10^6 bytes). The per-run files print the folder as 817 "MB", which is MiB; packs ml 52 KB, hi 49 KB, ta 21 KB; inference runtime 101 MB.
- **Auto-repair:** the brief's "unless" sentence (en → ml) is repaired by the n-best step in 3/3 calls of each run (per-run files, "Auto-repair path").

## Paragraphs ([paragraph_latency_final.md](paragraph_latency_final.md), 5 timed runs each, same session)

| direction | typical paragraph (3-4 sentences, 60-66 English words): median over 5 paragraphs | long paragraph (words) | chunk mode: first sentence shown |
|---|---|---|---|
| en → ml | 1110 ms (slowest 2438) | 2550 ms (259) | 401 ms typical, 277 ms long |
| en → hi | 540 ms (slowest 679) | 2126 ms (259) | 240 ms typical, 268 ms long |
| ml → en | 362 ms (slowest 622) | 589 ms (87) | 148 ms typical, 171 ms long |
| hi → en | 369 ms (slowest 424) | 792 ms (162) | 161 ms typical, 160 ms long |

The < 500 ms paragraph target is met for typical Indic → English paragraphs and **missed** for English → Malayalam / Hindi and for long paragraphs: the model decodes each sentence, so time grows with length. In chunk mode the first translated sentence appears after 0.15-0.4 s while the rest follows.

Desktop numbers only: these are **not** mobile benchmarks.
