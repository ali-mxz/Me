import os
import json
import time
import urllib.request
from datetime import datetime, timezone

PROTO = "https" + "://"
BASE_HOST = "lizhart.vercel" + ".app"
API_URL = f"{PROTO}{BASE_HOST}/api/chart"
WEB_URL = f"{PROTO}{BASE_HOST}/"

SYMBOLS = [
    "BTC", "ETH", "XRP", "SOL", "PAXG", "GRAM", "DOGE", "AVAX", "SHIB",
    "LINK", "XMR", "BNB", "TRX", "ADA", "ZEC", "SUI", "LTC", "NOT",
    "USDT_IRT", "SLVON", "COPXON", "USOON",
    "USD", "EUR", "GBP", "CHF", "TRY", "JPY", "THB", "RUB", "CNY",
    "AED", "SGD", "CAD", "AUD", "NZD", "KWD", "MYR", "DKK", "SEK", "NOK", "IQD",
    "Emami", "Bahar", "Half", "Qtr", "Mithqal", "Gold18"
]

RANGES = ["1H", "3H", "1D", "1W", "1M", "3M", "6M", "1Y", "3Y", "ALL"]

def fmt_dt(ts):
    if not ts or ts <= 0:
        return "N/A"
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")

def inspect_api_cell(sym, rng):
    url = f"{API_URL}?sym={sym}&range={rng}&_t={int(time.time())}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
            candles = d.get("candles", [])
            n = len(candles)
            if n == 0:
                return {"status": "EMPTY", "count": 0, "first": "N/A", "bald_pct": 0, "snake_pct": 0}
            flat_count = 0
            stair_count = 0
            for i in range(n):
                c = candles[i]
                op = float(c.get("open", 0))
                hi = float(c.get("high", 0))
                lo = float(c.get("low", 0))
                cl = float(c.get("close", 0))
                if op == cl and hi == lo:
                    flat_count += 1
                if i > 0:
                    prev_cl = float(candles[i - 1].get("close", 0))
                    if op == prev_cl and (op == cl or hi == lo):
                        stair_count += 1
            bald_pct = round((flat_count / n) * 100, 1)
            snake_pct = round((stair_count / n) * 100, 1)
            first_dt = fmt_dt(candles[0].get("time", 0))
            tag = "OK"
            if n < 15:
                tag = "SPARSE_BALD"
            elif snake_pct >= 55.0:
                tag = "SNAKE_STAIRS"
            elif bald_pct >= 60.0:
                tag = "FLAT_BALD"
            return {
                "status": tag,
                "count": n,
                "first": first_dt,
                "bald_pct": bald_pct,
                "snake_pct": snake_pct
            }
    except Exception as e:
        return {"status": f"ERR:{type(e).__name__}", "count": 0, "first": "N/A", "bald_pct": 0, "snake_pct": 0}

def run_browser_check():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("\n[Browser Audit] Playwright not installed, skipping visual render check.", flush=True)
        return
    print("\n=== STARTING MOBILE RESOLUTION VISUAL RENDER AUDIT ===", flush=True)
    viewports = [("iPhone_14", 390, 844), ("Android_Std", 360, 800)]
    sample_syms = ["BTC", "USD", "USDT_IRT", "Emami", "SLVON"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for vp_name, vw, vh in viewports:
            context = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2)
            page = context.new_page()
            for s in sample_syms:
                try:
                    page.goto(f"{WEB_URL}?tgWebAppStartParam={s}", wait_until="networkidle", timeout=20000)
                    page.wait_for_timeout(1500)
                    title_txt = page.locator("#sym").inner_text().strip()
                    prc_txt = page.locator("#prc").inner_text().strip()
                    msg_visible = page.locator("#msg").is_visible()
                    msg_txt = page.locator("#msg").inner_text().strip() if msg_visible else "HIDDEN(CHART_OK)"
                    print(f"[{vp_name} {vw}x{vh}] {s:9s} | Header: {title_txt:22s} | Price: {prc_txt:12s} | Overlay: {msg_txt}", flush=True)
                except Exception as e:
                    print(f"[{vp_name} {vw}x{vh}] {s:9s} | Render Err: {e}", flush=True)
            context.close()
        browser.close()

if __name__ == "__main__":
    print("=== START 480-CASE CHART & VISUAL INSPECTOR ===", flush=True)
    issues = []
    all_summary = []

    for sym in SYMBOLS:
        row_tags = []
        all_start = "N/A"
        all_cnt = 0
        for rng in RANGES:
            res = inspect_api_cell(sym, rng)
            if rng == "ALL":
                all_start = res["first"]
                all_cnt = res["count"]
            if res["status"] != "OK":
                issues.append((sym, rng, res["status"], res["count"], res["bald_pct"], res["snake_pct"]))
                row_tags.append(f"{rng}:{res['status']}({res['count']})")
        all_summary.append((sym, all_start, all_cnt, row_tags))
        time.sleep(0.15)

    print("\n--- SECTION 1: ALL-TIMEFRAME START DATE & HEALTH PER SYMBOL ---", flush=True)
    for sym, a_start, a_cnt, bad_list in all_summary:
        bad_str = ", ".join(bad_list) if bad_list else "ALL_10_TFS_HEALTHY"
        print(f"{sym:10s} | ALL_Start: {a_start:10s} ({a_cnt:4d} candles) | Issues: {bad_str}", flush=True)

    print(f"\n--- SECTION 2: TOTAL DEFECTIVE CELLS ({len(issues)} / 480) ---", flush=True)
    for sym, rng, st, cnt, bp, sp in issues:
        print(f"  {sym:10s} | TF:{rng:4s} | {st:13s} | Candles:{cnt:4d} | Flat:{bp:5.1f}% | Snake:{sp:5.1f}%", flush=True)

    run_browser_check()
    print("\n=== INSPECTOR COMPLETED ===", flush=True)
