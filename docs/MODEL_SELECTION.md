# Model selection

Why LinguaGrid runs IndicTrans2 distilled 200M. Every figure below comes from a measurement file. The probe
scripts and marker files that the release cleanup removed are still in the git history (revision `2a79902` and
earlier). "Marker survival" means that an opaque placeholder marker comes back exactly once in the translation. That
is what lets the pipeline protect numbers, units and IDs without trusting the model to copy them.

| Model | Licence | Marker survival | Speed and memory on this laptop (Core Ultra 5 125H, 16 GB, CPU) | Decision |
|---|---|---|---|---|
| NLLB-200 distilled 600M (int8) | CC-BY-NC 4.0 | `[0]` 82/85, `ZZ0ZZ` 77/85 (10 sentences in each of hi, ml, ta, ar, sw; `evidence/marker_survival.txt`) | not pursued | **Rejected**: non-commercial licence; the rules require commercial use and redistribution |
| M2M100 1.2B | MIT | 21/85 (pre-event run; the figure is recorded in the docs, the output file was not kept) | not pursued | **Rejected**: markers lost; Malayalam and Tamil output unusable |
| MADLAD-400 3B MT (int8) | Apache-2.0 | `[0]` 84/85, `{0}` 84/85, `ZZ0ZZ` 70/85 (`evidence/marker_survival_madlad.txt`, in history) | 2.97 GB on disk (2.8 GiB, `evidence/hardware_profile.md`); 1.2-1.7 s per sentence batched and 3.1-5.3 s for a single sentence; 5.2 GB peak RSS (`evidence/madlad_tuning.txt`) | Used before the brief, then **replaced**: too slow and too large for the latency, size and memory criteria |
| **IndicTrans2 distilled 200M** (en-indic + indic-en, int8) | MIT | `ZZ0ZZ` 27/28 and `#0` 26/28 in each of ml, hi, ta (12 sentences, beam 4; `evidence/marker_survival_it2.txt`) | model.bin 847.2 MB per direction; 82-170 ms median per short message (warm, uncached); +523 MB RSS for both models, 1.17 GB peak; 1.0-1.1 s cold load per model (warm file cache) (`evidence/benchmark.md`) | **Chosen** |

How the choice works out in the product:

- **Protection.** `ZZ0ZZ` is the primary marker style and `#0` the retry style; the retry ladder handles the rest
  (`engine/protect.py`, `engine/pipeline.py`).
- **Script unification.** IndicTrans2 sees Indic languages in Devanagari. Malayalam and Tamil are transliterated for
  the model and back (`engine/backends/indictrans2_ct2.py`).
- **Two shared assets.** One en-indic and one indic-en model serve all language packs. Removing a pack keeps the
  models while another pack still needs them.
- **Sizes** (MB = 10^6 bytes):

  | Model | model.bin | Whole folder (incl. vocabularies) |
  |---|---|---|
  | en-indic | 847,151,318 B | 856,243,007 B = 856.2 MB |
  | indic-en | 847,167,702 B | 856,259,538 B = 856.3 MB |

  Older benchmark run files print 817 "MB"; that figure is the same folder in MiB.
