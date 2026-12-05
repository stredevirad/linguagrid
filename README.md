# LinguaGrid starter kit (v2)

Unzip to `C:\hack\linguagrid`, `git init`, push to a new private GitHub repo, open Claude Code in the folder and paste
prompt P0 from PROMPTS.md.

- `CLAUDE.md` — the brief Claude Code reads automatically: architecture, pipeline modes, API contract, phone setup
- `GEMINI.md` — the same brief for Gemini CLI (imports CLAUDE.md, PROGRESS.md, HANDOFF.md)
- `PROMPTS.md` — every phase prompt (P0–P8), re-plan (R1), handover prompts (H0 Claude→Gemini, H1, H2) and emergency prompts
- `PROGRESS.md` — phase checklist, measurements, agent/quota log
- `HANDOFF.md` — written by the outgoing agent at handover time (prompt H0)
- `DEMO.md` — the 5-minute demo; P8 syncs it with what was built
- `OFFICIAL_RULES.md` — paste the organisers' detailed rules here
- `glossary.csv` — solar glossary rules (dnt / rewrite / replace); every rewrite comes from a measured failure
- `seed_tm.csv` — human-approved translations (filled during the P2 review)
- `sample_content/` — SolYield-style demo inputs
- `evidence/` — probe scripts + outputs: placeholder survival, jargon, marker-style comparison, retry ladder

Probe scripts take the model folder as their first argument and expect to be run from evidence/ with the model
folder path given, e.g. `python probe_markers.py ../models/nllb-200-distilled-600M-int8`.
