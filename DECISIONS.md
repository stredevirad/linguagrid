# DECISIONS — judgment calls made without the user (one line each: time · decision · why · how to undo)

- 13 Dec 07:25 · The "overnight" run actually started at 07:25 IST (clock checked with `date`), ~1 h before the
  hackathon starts. Working on past 08:30 in the plan's never-cut order (Step 2 → 3 → 4.1–4.4 → 7.3), with
  MORNING_BRIEF.md kept current at every step end · the plan says compliance first and the 12-hour build allows it ·
  stop the agent at any time; every step is its own commit.
- 13 Dec 07:30 · R1/M1/M2/M3 were never run (git log ends at "Wrap-up … prepare_demo.py", no MADLAD/desktop code) →
  Steps 2–6 all start from scratch · checked code, not just commit messages · n/a.
- 13 Dec 07:30 · Committed `Guidelines.docx` (official rules source) but NOT the playbook PDF
  ("SolYield Hackathon Playbook … .pdf"): it is personal strategy text and the repo may go public for submission ·
  `git add` it if you want it in the repo.
- 13 Dec 07:31 · `.gitignore` gained `data/backups/` and `_to_delete/` (the old `data/*.db` rule did not cover
  `data/backups/*.db`) · remove the two lines.
- 13 Dec 07:31 · DB backed up to `data/backups/linguagrid-20261213-0732.db` before the cache-key change · copy it back
  over `data/linguagrid.db` to undo Step 2's TM changes.
- 13 Dec 07:26 · MADLAD downloaded with plain `curl -C -` (resumable HTTPS, no new dependency) from revision
  `9e4271d719749689f9b5e885f8206de8727be126`; `scripts/setup_models.py` will do the same in Python with sha256
  checks · pinning a commit hash means the files can never change under us.
