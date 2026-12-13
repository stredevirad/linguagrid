# Hardware profile (measured 13 Dec 2026)

Machine: Lenovo laptop, Intel Core Ultra 5 125H (14 cores / 18 threads), 16 GB RAM (15.6 GB visible), Windows 11,
no discrete GPU. Python 3.11, CTranslate2 int8 on CPU.

## Model: MADLAD-400 3B MT, int8 CTranslate2 (source: evidence/madlad_tuning.txt)

| intra_threads | s/sentence (batched) | s (one sentence) |
|---|---|---|
| 4 | 1.737 | 5.29 |
| 6 | 1.414 | 4.01 |
| **8 (default)** | **1.175** | **3.08** |
| 12 | 1.235 | 3.26 |

Default = min(8, cpu_count); override with the environment variable `LINGUAGRID_THREADS`.
More than 8 threads does not help (memory-bandwidth bound).

| What | Value |
|---|---|
| Model load | ~8.5–9 s |
| Peak process RAM (RSS) during load | 5168 MB |
| Steady RAM after load | ~2927 MB |
| Template fill / memory hit | no model call, milliseconds |

## Disk

| Folder | Size |
|---|---|
| models/ (MADLAD int8, 4 files, sha256-checked) | 2.8 GB |
| .venv (Python packages, pinned) | 325 MB |
| web/node_modules (build only) | 198 MB |
| web/dist (built UI, shipped) | 2.4 MB |

## Minimum requirements we can state honestly

- 16 GB RAM tested. 8 GB should work with other applications closed (peak 5.2 GB), but was not tested.
- x86-64 CPU with AVX2; 4+ cores recommended (4 threads ≈ 1.7 s/sentence).
- ~4 GB free disk.
- Windows 10/11 with Edge WebView2 (preinstalled on Windows 11).

RAM reduction (plan item 4.5) was not attempted tonight; the backend interface allows a smaller model later.
