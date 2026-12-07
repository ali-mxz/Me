import re
import json
import time
import random
import urllib.request
from datetime import datetime, timezone, timedelta

SOURCES = [
    "Alanchand_USD", "Alanchand_Emami",
    "ArzDigital_USD", "ArzDigital_Emami",
    "Mazaneh_USD", "Mazaneh_Emami",
    "IranJib_USD", "IranJib_Emami",
    "TGJU_USD", "TGJU_Emami", "TGJU_USDT",
    "Wallex_USDT", "Bitpin_USDT"
]

def fetch_text(url, accept="text/html"):
    sep = "&" if "?" in url else "?"
    full_url = f"{url}{sep}_t={int(time.time() * 1000)}"
    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Accept": accept,
            "Cache-Control": "no-cache"
        }
    )
        with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8", errors="ignore")

def norm_digits(s):
    return s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))

def scan_near(html, keywords, min_v, max_v):
    clean_html = norm_digits(html)
    for kw in keywords:
        idx = clean_html.find(kw)
        if idx >= 0:
            chunk = re.sub(r"<[^>]+>", " ", clean_html[idx:idx+600])
            for m in re.findall(r"\b\d{2,3}(?:,\d{3})+\b", chunk):
                v = float(m.replace(",", ""))
                if min_v <= v <= max_v:
                    return v
    return 0.0

def probe_night():
    res = {}
    try:
        h = fetch_text("https://alanchand" + ".com")
        res["Alanchand_USD"] = scan_near(h, ["دلار آمریکا", "دلار آزاد"], 200000, 450000)
        res["Alanchand_Emami"] = scan_near(h, ["سکه امامی", "امامی"], 180000000, 400000000)
    except Exception:
        res["Alanchand_USD"] = -1
      
    try:
        h = fetch_text("https://arzdigital" + ".com/currencies/")
        res["ArzDigital_USD"] = scan_near(h, ["دلار", "USD"], 200000, 450000)
        h2 = fetch_text("https://arzdigital" + ".com/coins/")
        res["ArzDigital_Emami"] = scan_near(h2, ["سکه امامی"], 180000000, 400000000)
    except Exception:
        res["ArzDigital_USD"] = -1

    try:
        h = fetch_text("https://mazaneh" + ".net")
        res["Mazaneh_USD"] = scan_near(h, ["دلار"], 200000, 450000)
        res["Mazaneh_Emami"] = scan_near(h, ["امامی"], 180000000, 400000000)
    except Exception:
        res["Mazaneh_USD"] = -1

    try:
        h = fetch_text("https://www.iranjib" + ".ir/showgroup/23/realtime_price/")
        res["IranJib_USD"] = scan_near(h, ["دلار آمریکا", "دلار"], 200000, 450000)
        h2 = fetch_text("https://www.iranjib" + ".ir/showgroup/45/realtime_price/")
        res["IranJib_Emami"] = scan_near(h2, ["سکه امامی", "امامی"], 180000000, 400000000)
    except Exception:
        res["IranJib_USD"] = -1

    try:
        d = json.loads(fetch_text("https://call5.tgju" + ".org/ajax.json", "application/json"))
        cur = d.get("current", {})
        res["TGJU_USD"] = float(str(cur.get("price_dollar_dt", {}).get("p", "0")).replace(",", "")) / 10.0
        res["TGJU_Emami"] = float(str(cur.get("sekee", {}).get("p", "0")).replace(",", "")) / 10.0
        res["TGJU_USDT"] = float(str(cur.get("crypto-tether-irr", {}).get("p", "0")).replace(",", "")) / 10.0
    except Exception:
        res["TGJU_USD"] = -1

    try:
        w = json.loads(fetch_text("https://api.wallex" + ".ir/v1/markets", "application/json"))
        res["Wallex_USDT"] = float(w["result"]["symbols"]["USDTTMN"]["stats"]["lastPrice"])
    except Exception:
        res["Wallex_USDT"] = -1

    try:
        b = json.loads(fetch_text("https://api.bitpin" + ".ir/v1/mkt/markets/", "application/json"))
        for it in b.get("results", []):
            if it.get("code") == "USDT_IRT":
                res["Bitpin_USDT"] = float(it.get("price", 0))
                break
    except Exception:
        res["Bitpin_USDT"] = -1

    return res

if __name__ == "__main__":
    hist = {k: [] for k in SOURCES}
    rounds = 6
    print("=== START 1-HOUR NIGHT LIVE RADAR (6 ROUNDS) ===", flush=True)
    for r in range(1, rounds + 1):
        now_ir = datetime.now(timezone(timedelta(hours=3, minutes=30))).strftime("%H:%M:%S")
        print(f"\n--- Round {r}/{rounds} at {now_ir} IRST ---", flush=True)
        snap = probe_night()
        for k in SOURCES:
            v = snap.get(k, 0)
            print(f"{k:18s}: {v:,.0f}", flush=True)
            if v > 0:
                hist[k].append(v)
        if r < rounds:
            slp = random.randint(480, 720)
            print(f"Sleeping {slp}s...", flush=True)
            time.sleep(slp)
    print("\n================ NIGHT RADAR SUMMARY ================", flush=True)
    for k in SOURCES:
        vals = hist[k]
        if not vals:
            print(f"{k:18s} | NO_VALID_DATA", flush=True)
        else:
              mn, mx = min(vals), max(vals)
            st = "LIVE_MOVING" if mx > mn else "FROZEN_AT_NIGHT"
            print(f"{k:18s} | Hits:{len(vals)}/{rounds} | Min:{mn:,.0f} | Max:{mx:,.0f} | Diff:{mx-mn:,.0f} | {st}", flush=True)
      
