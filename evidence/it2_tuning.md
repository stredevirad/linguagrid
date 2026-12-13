# IndicTrans2 tuning on this laptop (event day, 13 Dec 2026)

Intel Core Ultra 5 125H (14 cores), 16 GB RAM, Windows 11, CTranslate2 int8 on CPU. Model time only (`translate_batch`), warm, uncached. Short = one message per call (5 per direction x 4 directions x 2 runs); paragraph = one passage, its sentences batched in one call (2 per direction). 'Outputs changed' = short outputs that differ from beam 4 (IndicTrans2's default), out of 20.

| threads | beam | short median ms | short P95 ms | paragraph median ms | outputs changed vs beam 4 | load both models s |
|---|---|---|---|---|---|---|
| 2 | 1 | 193 | 365 | 363 | 0/20 | 7.00 |
| 2 | 2 | 226 | 406 | 498 | 0/20 | 7.00 |
| 2 | 4 | 275 | 525 | 676 | 0/20 | 7.00 |
| 4 | 1 | 139 | 232 | 257 | 8/20 | 6.01 |
| 4 | 2 | 191 | 406 | 383 | 2/20 | 6.01 |
| 4 | 4 | 185 | 409 | 490 | 0/20 | 6.01 |
| 6 | 1 | 62 | 151 | 143 | 8/20 | 4.54 |
| 6 | 2 | 145 | 275 | 298 | 2/20 | 4.54 |
| 6 | 4 | 166 | 313 | 414 | 0/20 | 4.54 |
| 8 | 1 | 147 | 247 | 261 | 8/20 | 6.34 |
| 8 | 2 | 164 | 359 | 308 | 2/20 | 6.34 |
| 8 | 4 | 200 | 408 | 421 | 0/20 | 6.34 |



Note: the "outputs changed" column for threads = 2 reads 0/20 for beams 1 and 2 because of a harness bug (the beam-4
reference was computed after them); for threads 4/6/8 it is valid. Timings on a laptop vary run to run (other
processes; thermal state): 6 threads were fastest here, 8 were not.

**Choice: beam 2, 6 intra-op threads** (`engine/backends/indictrans2_ct2.py`; env `LINGUAGRID_BEAM`,
`LINGUAGRID_THREADS`). Beam 1 is fastest but visibly worse on a side-by-side check of 20 sentences (Malayalam drops
"please" ദയവായി and misspells "alarm" അലർം for അലാറം; Hindi word order "कल तकनीशियन आएगा"); beam 2 equals beam 4 on
19/20 (the difference: a shorter but correct Hindi phrasing of "7.5% discount … not to the tax amount").
