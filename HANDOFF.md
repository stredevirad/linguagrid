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

- U2 (10:30-10:55) glossary + label self-review -> evidence/glossary_review.md (term / old / new / back-translation /
  confidence / reason, "For native review after the event"). 9 ml + 9 hi glossary.json terms fixed (soiling = soil,
  derating = temperature drops, commissioning = commission, preventive = defence ...), status `ai-reviewed` / `draft`.
  Reviewed mountingType + serviceFrequency labels are pack seeds (serviceId stays engine-drafted). Kit-template bugs
  fixed at the cause: "Dear {{customerName}}," -> "{{customerName}}®" (marker spacing + post-fix rule 10 + safeguard
  `symbol_added`), ml "further operation" = surgery, Subtotal, Line total, Proposal reference, preventive maintenance,
  soiling, temperature derating (domains.json senses, ml + hi, general untouched). New info note `term_not_used`
  (glossary.json preferred translation not used, non-general domains). Context contrast 33/33, fast tests 297.

## In progress
- I1 hidden-text stress set.

## Next
- I1 -> I2 -> I3 -> I4 -> I5 -> FREEZE at 17:00.

## Broken / known
- ml->en and hi->en turn "E-21" into "E21" (safeguard ERROR shown) - found by U1, to fix in I1.
- en->ml "Do not export ... unless the battery is above 20%" flips the condition (safeguard ERROR shown) - I2.

## Decisions taken without Kirito
- U1: the UI test injects the same `window.pywebview.api` bridge the desktop window provides instead of starting
  dev_server.bat, so the click-through exercises the desktop transport and never runs an inference server.
- U1: the test imports a renamed copy of a kit template (`ui_smoke_annual`) and a new customer (`UI-SMOKE-C-11`,
  150 kWp, 5 % discount) to test unseen ids; edits keep the {{placeholders}}.
- U2: reviewed mountingType + serviceFrequency labels went into packs/<l>/categories.json as seeds (the model's
  one-word drafts were wrong: "ground is mounted", വാർഷികം = anniversary); the 6 serviceId labels stay missing so the
  engine still drafts labels on Localize (a rubric item). Nothing is marked `approved` - that is for a native speaker.
- U2: ml Subtotal uses the loanword സബ്-ടോട്ടൽ (the model already wrote സബ് ടോട്ടൽ in another template); the example
  variant's approved ഉപമൊത്തം was replaced by it.
- U2: the glossary is enforced only as an info note (term_not_used), never by forcing the term into the sentence:
  Malayalam/Hindi inflect nouns, so a fixed insert would break grammar.
- U1: Playwright installed into .venv as a dev-only tool (not in requirements.txt), noted in THIRD_PARTY_LICENSES.md.
