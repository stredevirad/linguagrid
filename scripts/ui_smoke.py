"""Automated click-through of the real LinguaGrid UI (web/dist) with Playwright + the installed Microsoft Edge.

DEVELOPER TOOL ONLY (Playwright is a dev dependency, see THIRD_PARTY_LICENSES.md). Nothing here is part of the app.

How it works - no inference server:
  * web/dist is served as STATIC files by Python's http.server on 127.0.0.1 (a thread in this process).
  * Before the page loads we define `window.pywebview.api.request(...)` - exactly the bridge the desktop window
    (app_desktop.py) provides - and route it with Playwright's expose_function into a `DesktopApi` object in THIS
    process. So the UI talks to the same in-process FastAPI app as LinguaGrid.bat, with no socket for the API.
  * All data lives in a temporary folder (a copy of the database, empty proposal store, a copy of the installed
    packs), so the real data/ folder is never touched - removing the ml pack here does not remove yours.

Flows (each step saves a small PNG in evidence/ui_smoke/ and is logged in evidence/ui_smoke/report.md):
  PROPOSALS  import a template + a customer JSON, Localize (ml), edit one paragraph and one label (Malayalam typed),
             export variant + dictionary, reload, reopen the saved variant, switch customer, unload the model,
             re-render (0 model calls), check the totals with Decimal. Then the same in hi.
  PLAYGROUND en->ml, ml->en, en->hi, hi->en; the T04 context contrast (solar vs sewing); a flagged sentence with
             Edit / Use source.
  PACKS      remove ml, hi still translates, ml shows "not installed", re-import ml, translate again.
  LAYOUT     every tab at 1366x768 and 1920x1080: no horizontal overflow; Noto Malayalam/Devanagari faces loaded.

Run:  .venv\\Scripts\\python scripts\\ui_smoke.py [--headed] [--only proposals,playground,packs,layout]
Exit code 0 = every check passed.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import re
import shutil
import sys
import tempfile
import threading
import time
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DIST = ROOT / "web" / "dist"
OUT = ROOT / "evidence" / "ui_smoke"
KIT = ROOT / "sample_content" / "proposals"
PORT = 4173  # web/src/api.ts treats 4173 as a test port (the bridge is injected before the page loads)

ML_PARAGRAPH = "{{siteId}} സൈറ്റിലെ {{capacity}} kWp {{category}} സോളാർ പ്ലാന്റിന് പതിവ് പരിപാലനം ഞങ്ങൾ നിർദ്ദേശിക്കുന്നു."
ML_MARK = "പതിവ് പരിപാലനം"  # "regular maintenance" (typed by the test, kept the placeholders)
ML_LABEL = "വ്യാവസായിക പ്ലാന്റ്"  # "industrial plant"
HI_PARAGRAPH = "हम साइट {{siteId}} पर {{capacity}} kWp {{category}} सौर संयंत्र के लिए नियमित रखरखाव का प्रस्ताव करते हैं।"
HI_MARK = "नियमित रखरखाव"
HI_LABEL = "औद्योगिक संयंत्र"

FLAG_CANDIDATES = [  # (src, tgt, text, domain, protected terms): inputs that stay flagged after auto-repair
    # the user protects a Malayalam word in ml -> en: it can never appear in the English, so no repair can pass and
    # the warning must be shown with Edit / Use source (deterministic, does not depend on the model's mood)
    ("ml", "en", "ഇൻവെർട്ടർ ഓഫ് ആണ്, ദയവായി പരിശോധിക്കുക.", "solar", "ഇൻവെർട്ടർ"),
]
REPAIR_CASE = ("en", "ml", "Do not export power to the grid unless the battery is above 20%.", "solar")

BRIDGE_JS = """
window.pywebview = { api: {
  request: (m, p, b, f) => window.__lgBridge(m, p, b === undefined ? null : b, f === undefined ? null : f),
  export_phone_pack: async () => ({ dir: '', bundles: 0, templates: 0, build: 'ui-smoke' }),
} };
"""


# ---- bookkeeping ---------------------------------------------------------------------------------------------------
class Log:
    """Collects step results, console errors and failed requests, and writes evidence/ui_smoke/report.md."""

    def __init__(self) -> None:
        self.steps: list[tuple[str, str, str, float]] = []  # (name, status, detail, seconds)
        self.console: list[str] = []
        self.failed_requests: list[str] = []
        self.n = 0
        self.t = time.perf_counter()

    def step(self, page, name: str, ok: bool = True, detail: str = "") -> None:
        self.n += 1
        dt = time.perf_counter() - self.t
        self.t = time.perf_counter()
        png = OUT / f"{self.n:02d}_{re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')}.png"
        try:
            page.screenshot(path=str(png), scale="css", type="png")
        except Exception as e:  # noqa: BLE001 - a screenshot must never hide the real result
            detail += f" (screenshot failed: {e})"
        self.steps.append((name, "PASS" if ok else "FAIL", detail, dt))
        print(f"[{'PASS' if ok else 'FAIL'}] {self.n:02d} {name} {detail} ({dt:.1f} s)", flush=True)

    def check(self, page, name: str, cond: bool, detail: str = "") -> bool:
        self.step(page, name, bool(cond), detail)
        return bool(cond)

    @property
    def failures(self) -> int:
        return sum(1 for s in self.steps if s[1] == "FAIL") + len(self.console) + len(self.failed_requests)

    def write(self, extra: list[str]) -> None:
        lines = ["# UI smoke test (scripts/ui_smoke.py)", "",
                 f"Run {time.strftime('%Y-%m-%d %H:%M')} · Microsoft Edge (Playwright, channel msedge) · web/dist served "
                 "as static files · API calls through the injected pywebview bridge into an in-process DesktopApi "
                 "(temporary data folder).", "",
                 "| # | step | result | detail | time s |", "|---|---|---|---|---|"]
        for i, (name, st, detail, dt) in enumerate(self.steps, 1):
            lines.append(f"| {i:02d} | {name} | {st} | {detail.replace('|', '/')} | {dt:.1f} |")
        lines += ["", f"Console errors: {len(self.console)}"] + [f"- `{c[:300]}`" for c in self.console]
        lines += ["", f"Failed requests: {len(self.failed_requests)}"] + [f"- `{r}`" for r in self.failed_requests]
        lines += [""] + extra
        lines += ["", f"**Result: {'ALL PASS' if self.failures == 0 else f'{self.failures} problem(s)'}**", ""]
        (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")


# ---- independent total calculation (the kit README rules) ---------------------------------------------------------
def q2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def expected_total(customer: dict) -> Decimal:
    """line = qty x unitPrice (2 dp half-up); battery_inspection excluded without a battery; discount on the subtotal;
    tax on (subtotal - discount); total = subtotal - discount + tax."""
    sub = Decimal(0)
    for s in customer["services"]:
        if s["serviceId"] == "battery_inspection" and not customer.get("hasBattery"):
            continue
        sub += q2(Decimal(str(s["quantity"])) * Decimal(str(s["unitPrice"])))
    disc = q2(sub * Decimal(str(customer.get("discountPercent") or 0)) / 100)
    tax = q2((sub - disc) * Decimal(str(customer.get("taxPercent") or 0)) / 100)
    return sub - disc + tax


def amount_in(text: str) -> Decimal | None:
    """The last amount in a formatted string such as '₹1,23,456.70' -> Decimal('123456.70')."""
    m = re.findall(r"\d[\d,]*(?:\.\d+)?", text)
    return Decimal(m[-1].replace(",", "")) if m else None


# ---- environment ---------------------------------------------------------------------------------------------------
def start_static_server() -> http.server.ThreadingHTTPServer:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))
    handler.log_message = lambda *a, **k: None  # type: ignore[method-assign]
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def make_api(tmp: Path):
    """A DesktopApi (the desktop app's bridge object) on a temporary copy of the data."""
    from app_desktop import DesktopApi
    from engine.packs import PackManager
    from engine.proposals import ProposalStore

    db = ROOT / "data" / "linguagrid.db"
    tmp_db = tmp / "linguagrid.db"
    if db.exists():
        shutil.copy2(db, tmp_db)
    inst = tmp / "packs" / "installed"
    src_inst = ROOT / "data" / "packs" / "installed"
    if src_inst.exists():
        shutil.copytree(src_inst, inst)
        if (src_inst.parent / "state.json").exists():
            shutil.copy2(src_inst.parent / "state.json", inst.parent / "state.json")
    packs = PackManager(install_dir=inst)
    for loc in ("ml", "hi", "ta"):  # make sure the run starts with the three packs active
        if loc not in packs.installed():
            packs.import_pack(ROOT / "packs" / loc)
        if not packs.is_active(loc):
            packs.activate(loc, True)
    return DesktopApi(db_path=tmp_db, packs=packs, proposals=ProposalStore(root=tmp / "proposals")), packs


# ---- helpers on the page -------------------------------------------------------------------------------------------
def tab(page, name: str):
    page.goto(f"http://127.0.0.1:{PORT}/#{name}")
    page.wait_for_load_state("networkidle")
    return page.locator("main > div:not([hidden])")


def sel(root, label: str):
    return root.locator(f"label:has(span:text-is('{label}')) select")


def wait_note(root, text: str, timeout: float = 30_000) -> bool:
    try:
        root.get_by_text(text, exact=False).first.wait_for(timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return False


def model_calls(api) -> int:
    return int(api.request("GET", "/api/model")["json"].get("calls", 0))


# ---- flows ---------------------------------------------------------------------------------------------------------
def flow_proposals(page, api, log: Log, tmp: Path, locale: str, paragraph: str, mark: str, label: str) -> None:
    tpl_id, cust_a, cust_b = "ui_smoke_annual", "UI-SMOKE-C-11", "DEMO-C-002"
    root = tab(page, "proposals")
    if locale == "ml":  # import once: a renamed copy of a kit template and a new customer (unseen ids)
        t = json.loads((KIT / "templates" / "annual_maintenance.json").read_text(encoding="utf-8"))
        t["templateId"], t["title"] = tpl_id, "UI smoke: annual maintenance (imported)"
        c = json.loads((KIT / "customers" / "customer_06.json").read_text(encoding="utf-8"))
        c.update(customerId=cust_a, customerName="Smoke Test Industries", proposalId="UI-P-011",
                 siteId="UI-PV-2011", plantCapacityKWp=150, discountPercent=5)
        for kind, data in (("template", t), ("customer", c)):
            f = tmp / f"import_{kind}.json"
            f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with page.expect_file_chooser() as fc:
                root.get_by_role("button", name="Import template / customer JSON").click()
            fc.value.set_files(str(f))
            log.check(page, f"proposals: import {kind} JSON", wait_note(root, f"Imported {kind} "), f.name)
        page.wait_for_timeout(500)
    sel(root, "Template").select_option(tpl_id)
    sel(root, "Customer").select_option(cust_a)
    sel(root, "Language").select_option(locale)
    page.wait_for_timeout(500)
    btn = root.get_by_role("button", name=re.compile("^(Localize|Update translation)"))
    btn.click()
    spinner_seen = root.get_by_role("status").first.is_visible()
    root.get_by_test_id("localize-summary").wait_for(timeout=120_000)
    summary = root.get_by_test_id("localize-summary").inner_text()
    log.check(page, f"proposals {locale}: Localize", "string(s)" in summary,
              summary + (" · spinner shown" if spinner_seen else " · (finished before the spinner check)"))

    # edit one paragraph (intro) and one label (plantCategory.industrial) by typing regional Unicode
    ta = root.get_by_test_id("string-block:intro").locator("textarea")
    ta.fill("")
    ta.focus()
    page.keyboard.insert_text(paragraph)
    ta.evaluate("e => e.blur()")
    ok1 = wait_note(root, "Saved “block:intro” as approved.")
    inp = root.locator("section:has(h2:has-text('Category labels')) div:has(> h4:text-is('plantCategory')) "
                       "tr:has(code:text-is('industrial')) input")
    inp.fill("")
    inp.focus()
    page.keyboard.insert_text(label)
    inp.evaluate("e => e.blur()")
    ok2 = wait_note(root, "Saved label plantCategory.industrial as approved.")
    page.wait_for_timeout(800)
    prev = root.get_by_test_id("proposal-preview").inner_text()
    log.check(page, f"proposals {locale}: edit paragraph + label (typed)", ok1 and ok2 and mark in prev
              and label in prev and "{{" not in prev and "UI-PV-2011" in prev,
              f"paragraph saved={ok1}, label saved={ok2}, edit+label+site id in preview={mark in prev and label in prev}")

    # export variant + dictionary (two JSON files)
    exported = {}
    for name, fname in (("Export variant JSON", f"{tpl_id}.{locale}.variant.json"),
                        ("Export dictionary JSON", f"dictionary.{locale}.json")):
        with page.expect_download() as dl:
            root.get_by_role("button", name=name).click()
        p = tmp / dl.value.suggested_filename
        dl.value.save_as(str(p))
        exported[name] = json.loads(p.read_text(encoding="utf-8"))
        log.check(page, f"proposals {locale}: {name}", dl.value.suggested_filename == fname, dl.value.suggested_filename)
    v = exported["Export variant JSON"]
    log.check(page, f"proposals {locale}: exported variant keeps the edit as approved",
              v["strings"]["block:intro"]["text"] == paragraph and v["strings"]["block:intro"]["status"] == "approved")

    # reload and reopen the saved variant
    page.reload()
    page.wait_for_load_state("networkidle")
    root = page.locator("main > div:not([hidden])")
    sel(root, "Template").select_option(tpl_id)
    sel(root, "Language").select_option(locale)
    root.get_by_test_id("string-block:intro").wait_for(timeout=15_000)
    reopened = root.get_by_test_id("string-block:intro").locator("textarea").input_value()
    log.check(page, f"proposals {locale}: reload + reopen saved variant", reopened == paragraph)

    # switch customer -> 0 model calls; unload the model -> still 0 model calls; totals checked independently
    before = model_calls(api)
    sel(root, "Customer").select_option(cust_b)
    page.wait_for_function("() => document.querySelector('[data-testid=render-calls]')?.textContent.includes('DEMO-C-002')")
    page.wait_for_timeout(500)
    rc = root.get_by_test_id("render-calls").inner_text()
    log.check(page, f"proposals {locale}: switch customer, render", "0 model calls" in rc and model_calls(api) == before, rc)
    root.get_by_role("button", name="Unload model").click()
    wait_note(root, "Model unloaded")
    page.wait_for_timeout(500)
    loaded = api.request("GET", "/api/model")["json"]["loaded"]
    sel(root, "Customer").select_option(cust_a)
    page.wait_for_function("() => document.querySelector('[data-testid=render-calls]')?.textContent.includes('UI-SMOKE-C-11')")
    page.wait_for_timeout(500)
    rc = root.get_by_test_id("render-calls").inner_text()
    log.check(page, f"proposals {locale}: model unloaded, re-render from saved variant",
              loaded == [] and "0 model calls" in rc and model_calls(api) == before, f"loaded={loaded}; {rc}")
    for cid in (cust_a, cust_b):
        sel(root, "Customer").select_option(cid)
        page.wait_for_function(f"() => document.querySelector('[data-testid=render-calls]')?.textContent.includes('{cid}')")
        page.wait_for_timeout(400)
        total_row = root.get_by_test_id("proposal-preview").locator("tr.font-bold td").last.inner_text()
        cust = (json.loads((tmp / "import_customer.json").read_text(encoding="utf-8")) if cid == cust_a else
                next(json.loads(p.read_text(encoding="utf-8")) for p in (KIT / "customers").glob("*.json")
                     if json.loads(p.read_text(encoding="utf-8"))["customerId"] == cid))
        exp = expected_total(cust)
        log.check(page, f"proposals {locale}: total for {cid}", amount_in(total_row) == exp,
                  f"shown {total_row!r}, independent Decimal {exp}")


def run_playground(page, root, src: str, tgt: str, text: str, domain: str = "", hint: str = "",
                   timeout: float = 120_000) -> dict:
    sel(root, "From").select_option(src)
    page.wait_for_timeout(150)
    sel(root, "To").select_option(tgt)
    sel(root, "Domain").select_option(domain) if domain else sel(root, "Domain").select_option(index=0)
    root.locator("label:has(span:text-is('Hint')) input").fill(hint)
    root.locator("textarea[placeholder^='Paste text']").fill(text)
    root.get_by_role("button", name="Translate", exact=True).click()
    t0 = time.perf_counter()
    spinner = False
    try:
        root.get_by_role("status").first.wait_for(timeout=1500)
        spinner = True
    except Exception:  # noqa: BLE001 - fast runs can finish before the spinner is seen
        pass
    root.get_by_test_id("col-on").wait_for(timeout=timeout)
    page.wait_for_function("() => !document.querySelector('main > div:not([hidden]) [role=status]')", timeout=timeout)
    col = root.get_by_test_id("col-on")
    return {"text": col.locator("ul").inner_text(), "metrics": col.get_by_test_id("metrics").inner_text(),
            "header": col.locator("h3").inner_text(), "secs": time.perf_counter() - t0, "spinner": spinner}


def flow_playground(page, api, log: Log) -> None:
    root = tab(page, "playground")
    cases = [("en", "ml", "Inverter INV-03 shows alarm E-21. Do not restart it until the fault is cleared.", "solar"),
             ("ml", "en", "ഇൻവെർട്ടർ E-21 കാണിക്കുന്നു. ബാറ്ററി ചാർജ് 45% ആണ്.", "solar"),
             ("en", "hi", "Grid export was 125.4 kWh on 12 March 2026.", "solar"),
             ("hi", "en", "इन्वर्टर INV-03 पर E-21 अलार्म दिख रहा है। बैटरी 20% से कम है।", "battery_management")]
    for src, tgt, text, dom in cases:
        r = run_playground(page, root, src, tgt, text, dom)
        script_ok = (bool(re.search(r"[ഀ-ൿ]", r["text"])) if tgt == "ml" else
                     bool(re.search(r"[ऀ-ॿ]", r["text"])) if tgt == "hi" else
                     bool(re.search(r"[A-Za-z]{3}", r["text"])))
        ids_ok = all(x in r["text"] for x in re.findall(r"[A-Z]+-\d+", text))
        log.check(page, f"playground {src}->{tgt}", script_ok and ids_ok,
                  f"{r['text'][:90]!r} · {r['metrics'][:60]} · {r['secs']:.1f} s{' · spinner' if r['spinner'] else ''}")
    # context contrast (T04 sentence): solar vs sewing hint
    a = run_playground(page, root, "en", "ml", "The string is damaged.", "solar")
    log.step(page, "playground context: solar", True, a["text"][:80])
    b = run_playground(page, root, "en", "ml", "The string is damaged.", "general", "sewing instructions")
    log.check(page, "playground context: general + hint 'sewing'", a["text"] != b["text"] and ("നൂൽ" in b["text"] or "നൂല" in b["text"]),
              f"solar {a['text'][:50]!r} vs sewing {b['text'][:50]!r}")
    # auto-repair: the brief's "unless" sentence is repaired before any warning is shown
    r = run_playground(page, root, *REPAIR_CASE)
    badge = root.get_by_test_id("col-on").get_by_test_id("auto-repaired").count()
    log.step(page, "playground auto-repaired badge (unless sentence)", True,
             f"{'badge shown' if badge else 'right first time, no repair needed'} · {r['text'][:70]!r}")
    # a sentence that stays flagged: Edit + Use source
    col = root.get_by_test_id("col-on")
    terms = root.locator("label:has(span:text-is('Protected terms (comma-separated)')) input")
    for src, tgt, text, dom, protected in FLAG_CANDIDATES:
        terms.fill(protected)
        run_playground(page, root, src, tgt, text, dom)
        terms.fill("")
        btn = col.get_by_role("button", name="Use source text for this sentence")
        if btn.count():
            break
    else:
        log.check(page, "playground flagged sentence", False, "no candidate stayed flagged")
        return
    log.step(page, "playground flagged sentence shows the warning", True, f"{src}->{tgt}: {text[:60]!r}")
    btn.first.click()
    ok = col.get_by_text("Using the source text for this sentence (fallback)").count() > 0
    log.check(page, "playground flagged: Use source", ok)
    col.get_by_role("button", name="undo").first.click()
    col.get_by_role("button", name="Edit").first.click()
    edit = col.locator("textarea").first
    edit.fill("ഉപയോക്താവ് തിരുത്തിയ വാക്യം" if tgt == "ml" else "Sentence edited by the user")
    edit.evaluate("e => e.blur()")
    log.check(page, "playground flagged: Edit", col.get_by_text("Edited by you").count() > 0)
    # optional chunk mode: the kit's fragments, sentences in order, time to first segment shown
    run_playground(page, root, "en", "ml", "The inverter is online.", "battery_management")
    root.get_by_test_id("chunk-run").locator("button").click()
    root.get_by_test_id("chunk-result").wait_for(timeout=60_000)
    segs = root.get_by_test_id("chunk-segment").all_inner_texts()
    metrics = root.get_by_test_id("chunk-metrics").inner_text()
    joined = " ".join(segs)
    log.check(page, "playground chunk mode (kit fragments)", len(segs) == 3 and all(
        v in joined for v in ("INV-03", "125.4 kWh", "-2.5 kW")) and "first sentence translated" in metrics,
        metrics[:140])


def flow_packs(page, api, log: Log) -> None:
    root = tab(page, "packs")
    row = root.get_by_test_id("pack-ml")
    row.get_by_role("button", name="Remove").click()
    row.get_by_role("button", name="Confirm remove").click()
    ok = wait_note(root, "Removed ml.")
    status = root.get_by_test_id("pack-ml").inner_text()
    log.check(page, "packs: remove ml", ok and "not installed" in status.lower(), status.replace("\n", " ")[:120])
    root = tab(page, "playground")
    page.reload()
    page.wait_for_load_state("networkidle")
    root = page.locator("main > div:not([hidden])")
    opts = sel(root, "From").locator("option").all_inner_texts()
    note = root.inner_text()
    log.check(page, "playground: ml offered nowhere, clear 'not installed' note", not any("Malayalam" in o for o in opts)
              and "Malayalam" in note and "not installed" in note, f"From options {opts}")
    r = run_playground(page, root, "en", "hi", "The inverter is offline.", "solar")
    log.check(page, "playground: hi still translates without ml", bool(re.search(r"[ऀ-ॿ]", r["text"])), r["text"][:60])
    # the module API answers clearly too
    out = api.request("POST", "/api/v2/translate", {"text": "Hello.", "sourceLanguage": "en", "targetLanguage": "ml"})
    w = [x.get("type") for x in (out.get("json") or {}).get("warnings", [])]
    log.step(page, "api: en->ml without the pack", "pack_missing" in w, f"status {out['status']}, warnings {w}")
    root = tab(page, "packs")
    root.locator("input[placeholder^='Import a pack']").fill(str(ROOT / "packs" / "ml"))
    root.get_by_role("button", name="Import", exact=True).click()
    ok = wait_note(root, "Pack imported.")
    log.check(page, "packs: re-import ml from packs/ml", ok and "active" in root.get_by_test_id("pack-ml").inner_text())
    root = tab(page, "playground")
    page.reload()
    page.wait_for_load_state("networkidle")
    root = page.locator("main > div:not([hidden])")
    r = run_playground(page, root, "en", "ml", "The inverter is offline.", "solar")
    log.check(page, "playground: ml translates again", bool(re.search(r"[ഀ-ൿ]", r["text"])), r["text"][:60])


def flow_layout(page, log: Log) -> None:
    for w, h in ((1366, 768), (1920, 1080)):
        page.set_viewport_size({"width": w, "height": h})
        for name in ("proposals", "playground", "packs"):
            tab(page, name)
            page.wait_for_timeout(600)
            over = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            log.check(page, f"layout {w}x{h} {name}", over <= 0, f"horizontal overflow {over}px")
    page.set_viewport_size({"width": 1366, "height": 768})
    fonts = page.evaluate("""async () => {
        await document.fonts.load('16px "Noto Sans Malayalam"', 'മലയാളം');
        await document.fonts.load('16px "Noto Sans Devanagari"', 'हिन्दी');
        await document.fonts.ready;
        return { ml: document.fonts.check('16px "Noto Sans Malayalam"', 'മലയാളം'),
                 hi: document.fonts.check('16px "Noto Sans Devanagari"', 'हिन्दी'),
                 faces: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family) } }""")
    log.check(page, "fonts: Noto Malayalam + Devanagari bundled and loaded", fonts["ml"] and fonts["hi"]
              and any("Malayalam" in f for f in fonts["faces"]) and any("Devanagari" in f for f in fonts["faces"]),
              f"loaded faces: {sorted(set(fonts['faces']))}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--only", default="proposals,playground,packs,layout")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        if not old.name.startswith("phone_"):
            old.unlink()
    log = Log()
    extra: list[str] = []
    only = set(args.only.split(","))
    with tempfile.TemporaryDirectory(prefix="lg_ui_smoke_") as t:
        tmp = Path(t)
        srv = start_static_server()
        api, _packs = make_api(tmp)
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=not args.headed)
                ctx = browser.new_context(viewport={"width": 1366, "height": 768}, service_workers="block",
                                          accept_downloads=True, locale="en-IN")
                ctx.expose_function("__lgBridge", lambda m, p, b=None, f=None: api.request(m, p, b, f))
                ctx.add_init_script(BRIDGE_JS)
                page = ctx.new_page()
                page.on("console", lambda m: m.type == "error" and log.console.append(m.text))
                page.on("pageerror", lambda e: log.console.append(f"pageerror: {e}"))
                # ERR_ABORTED = the browser cancelled a request because the test navigated away (not a failure)
                page.on("requestfailed", lambda r: "ERR_ABORTED" not in str(r.failure)
                        and log.failed_requests.append(f"{r.method} {r.url} {r.failure}"))
                page.goto(f"http://127.0.0.1:{PORT}/#proposals")
                page.wait_for_load_state("networkidle")
                log.step(page, "open app", True, page.title())
                if "layout" in only:
                    flow_layout(page, log)
                if "proposals" in only:
                    flow_proposals(page, api, log, tmp, "ml", ML_PARAGRAPH, ML_MARK, ML_LABEL)
                    flow_proposals(page, api, log, tmp, "hi", HI_PARAGRAPH, HI_MARK, HI_LABEL)
                if "playground" in only:
                    flow_playground(page, api, log)
                if "packs" in only:
                    flow_packs(page, api, log)
                browser.close()
        except Exception as e:  # noqa: BLE001 - record the crash in the report, then fail
            import traceback
            traceback.print_exc()
            log.steps.append(("CRASH", "FAIL", f"{type(e).__name__}: {e}"[:400], 0.0))
        finally:
            api.close()
            srv.shutdown()
    log.write(extra)
    print(f"\n{len(log.steps)} steps · console errors {len(log.console)} · failed requests {len(log.failed_requests)}"
          f" · {'ALL PASS' if log.failures == 0 else f'{log.failures} problem(s)'} -> {OUT / 'report.md'}")
    return 0 if log.failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
