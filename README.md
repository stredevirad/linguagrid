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

## Setup (once, while online)

Windows 11, PowerShell, from the project folder. Needs Python 3.11 and Node 20+ (tested with Node 26).

```powershell
py -3.11 -m venv .venv                       # or: uv venv --python 3.11 --seed .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\setup_models.py # NLLB-200 600M int8 (582 MB, SHA-256 checked) + fastText lid.176.ftz
cd web; npm ci; npm run build; cd ..
.\run.bat                                    # http://localhost:8000  (macOS/Linux: ./run.sh)
```

After this, nothing is downloaded at runtime: the model, Python packages, npm packages and Noto fonts are all local.

- Smoke test the raw model: `.venv\Scripts\python scripts\smoke_translate.py "Hello {{customer}}, SolYield detected a fault on your Sungrow inverter."`
- Compare CPU thread counts: `.venv\Scripts\python scripts\smoke_translate.py --bench`
- Phone over USB: `adb reverse tcp:8000 tcp:8000`, then open `http://localhost:8000/` on the phone.
- Phone over Wi-Fi: open the `http://<laptop-ip>:8000/m` address that `run.bat` prints (the Wi-Fi network must be
  set to *Private* in Windows so the firewall lets the phone in).

## Credits and licences

- **ymoslem/DesktopTranslator** (MIT) — the CTranslate2 + SentencePiece loading approach, fastText language-ID
  workaround (`model.f.predict`) and Indic sentence-splitting ideas; the converted model and `lid.176.ftz` are
  downloaded from its releases.
- **NLLB-200 distilled 600M** (Meta AI) — model weights under **CC-BY-NC 4.0**: fine for this prototype, not for
  commercial production. The backend interface lets a commercial-friendly model be swapped in (e.g. Mozilla Firefox
  Translations models, MPL-2.0).
- **fastText lid.176.ftz** (Meta AI) — **CC-BY-SA 3.0**.
- **CTranslate2** (MIT), **SentencePiece** (Apache-2.0), **Noto fonts** via @fontsource (SIL OFL 1.1), plus the
  open-source Python and npm packages pinned in `requirements.txt` and `web/package.json`.
