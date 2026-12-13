"""Open the REAL desktop window (app_desktop.py: pywebview + WebView2), run one translation through the JavaScript
bridge exactly as the UI does, log the answer, and close the window. DEVELOPER TOOL (evidence for the click-through).

Run:  .venv\\Scripts\\python scripts\\desktop_smoke.py      -> evidence/ui_smoke/desktop_window.txt
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "evidence" / "ui_smoke" / "desktop_window.txt"

JS = """
window.__smoke = null;
(async () => {
  const t0 = performance.now();
  const r = await window.pywebview.api.request('POST', '/api/v2/translate',
    {text: 'Do not restart the inverter until the fault is cleared.', sourceLanguage: 'en', targetLanguage: 'hi',
     context: {domain: 'solar'}}, null);
  return JSON.stringify({status: r.status, text: r.json.text, warnings: r.json.warnings.length,
                         latencyMs: r.json.metrics.latencyMs, roundTripMs: Math.round(performance.now() - t0),
                         title: document.title, tabs: [...document.querySelectorAll('nav a')].map(a => a.textContent)});
})().then((s) => { window.__smoke = s }, (e) => { window.__smoke = JSON.stringify({error: String(e)}) });
true
"""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    import webview

    from app_desktop import DIST, DesktopApi

    log: list[str] = [f"desktop smoke {time.strftime('%Y-%m-%d %H:%M:%S')} - app_desktop.DesktopApi + pywebview "
                      f"{getattr(webview, '__version__', '?')} (WebView2), web/dist as static files"]
    t0 = time.perf_counter()
    api = DesktopApi()
    log.append(f"DesktopApi ready in {time.perf_counter() - t0:.1f} s")
    win = webview.create_window("LinguaGrid — offline localization", str(DIST / "index.html"), js_api=api,
                                width=1400, height=900)

    def drive(window) -> None:
        try:
            for _ in range(100):  # wait until the page and the bridge are there
                if window.evaluate_js("!!(window.pywebview && window.pywebview.api && document.querySelector('nav'))"):
                    break
                time.sleep(0.2)
            log.append(f"window opened, bridge ready after {time.perf_counter() - t0:.1f} s")
            window.evaluate_js(JS)
            res = None
            for _ in range(300):  # the promise sets window.__smoke when the translation is back
                res = window.evaluate_js("window.__smoke")
                if res:
                    break
                time.sleep(0.2)
            res = json.loads(res) if isinstance(res, str) else res
            log.append("translation through window.pywebview.api.request: " + json.dumps(res, ensure_ascii=False))
            time.sleep(1.0)
        except Exception as e:  # noqa: BLE001
            log.append(f"FAILED: {type(e).__name__}: {e}")
        finally:
            window.destroy()

    webview.start(drive, win, http_server=True, private_mode=True)
    api.close()
    ok = any(line.startswith("translation through") and '"status": 200' in line for line in log)
    log.append("RESULT: " + ("PASS - window opened, translation completed through the bridge, window closed" if ok
                             else "FAIL"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
