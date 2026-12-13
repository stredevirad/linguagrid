# HANDOFF - 13 Dec 2026 (autonomous round U1-I5 + FREEZE; Kirito busy all day)

Freeze procedure (unchanged from T7): Source_Code.zip = `git archive --format=zip -o exports/Source_Code.zip HEAD` of
the final commit; check it has no notes/, EVENT_PLAN/OVERNIGHT_PLAN/PROMPTS/playbook, *.db, models; extract to a temp
folder and run the fast tests + verify_offline there. Any later commit -> rebuild the zip and take the new SHA.

## Done today (all committed + pushed)
- U1 (10:16-10:30) GUI click-through: `scripts/ui_smoke.py` drives the real web/dist in the installed Edge
  (Playwright, dev-only) with the pywebview bridge injected and routed into an in-process DesktopApi on a temp copy
  of the data (no server for the API; real data/ untouched). 45 steps ALL PASS, 0 console errors, 0 failed requests:
  evidence/ui_smoke/report.md + one PNG per step. `scripts/desktop_smoke.py` opened the REAL pywebview window and ran
  one en->hi translation through window.pywebview.api.request (evidence/ui_smoke/desktop_window.txt). No S24 attached
  (adb devices empty) -> phone screenshots skipped.
  Fixed: Packs row of a removed pack said "available" -> "not installed · ready to install"; Playground now names
  every pack that is not installed / inactive / missing model files.

## In progress
- U2 glossary + label self-review.

## Next
- U2 -> I1 -> I2 -> I3 -> I4 -> I5 -> FREEZE at 17:00.

## Broken / known
- ml->en and hi->en turn "E-21" into "E21" (safeguard ERROR shown) - found by U1, to fix in I1.
- en->ml "Do not export ... unless the battery is above 20%" flips the condition (safeguard ERROR shown) - I2.

## Decisions taken without Kirito
- U1: the UI test injects the same `window.pywebview.api` bridge the desktop window provides instead of starting
  dev_server.bat, so the click-through exercises the desktop transport and never runs an inference server.
- U1: the test imports a renamed copy of a kit template (`ui_smoke_annual`) and a new customer (`UI-SMOKE-C-11`,
  150 kWp, 5 % discount) to test unseen ids; edits keep the {{placeholders}}.
- U1: Playwright installed into .venv as a dev-only tool (not in requirements.txt), noted in THIRD_PARTY_LICENSES.md.
