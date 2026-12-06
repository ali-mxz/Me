import re
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta

def fetch(url, accept="text/html"):
    sep = "&" if "?" in url else "?"
    full_url = f"{url}{sep}_t={int(time.time() * 1000)}"
    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": accept,
            "Cache-Control": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="ignore")

def clean_num(s):
    if not s:
        return 0.0
    s = s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    digits = re.sub(r"[^\d.]", "", s)
    try:
        return float(digits)
    except Exception:
        return 0.0

def extract_near(html, keyword, min_v, max_v):
    idx = html.find(keyword)
    if idx < 0:
        return 0.0
    snippet = html[idx:idx+450]
    snippet = re.sub(r"<[^>]+>", " ", snippet)
    snippet = snippet.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    for m in re.findall(r"\b\d{2,3}(?:,\d{3})+\b", snippet):
        val = clean_num(m)
        if min_v <= val <= max_v:
            return val
    return 0.0

if __name__ == "__main__":
    now_ir = datetime.now(timezone(timedelta(hours=3, minutes=30))).strftime("%H:%M:%S")
    print(f"=== COMPREHENSIVE MULTI-SOURCE COMPARISON AT {now_ir} IRST ===\n", flush=True)

    try:
        ac_html = fetch("https://alanchand" + ".com")
        ac_usd = extract_near(ac_html, "دلار آمریکا", 150000, 500000)
        ac_eur = extract_near(ac_html, "یورو", 150000, 600000)
        ac_emami = extract_near(ac_html, "سکه امامی", 100000000, 500000000)
        ac_g18 = extract_near(ac_html, "طلای ۱۸ عیار", 10000000, 60000000)
        ac_usdt = extract_near(ac_html, "تتر", 150000, 500000)
        print(f"[1] Alanchand.com | USD: {ac_usd:,.0f} | EUR: {ac_eur:,.0f} | Emami: {ac_emami:,.0f} | Gold18: {ac_g18:,.0f} | USDT: {ac_usdt:,.0f}", flush=True)
    except Exception as e:
        print(f"[1] Alanchand.com | ERROR: {e}", flush=True)

    try:
        nv_html = fetch("https://www.navasan" + ".net")
        nv_usd = extract_near(nv_html, "دلار آمریکا", 150000, 500000)
        nv_eur = extract_near(nv_html, "یورو", 150000, 600000)
        nv_emami = extract_near(nv_html, "سکه طرح امامی", 100000000, 500000000)
        nv_g18 = extract_near(nv_html, "طلا 18 عیار", 10000000, 60000000)
        print(f"[2] Navasan.net   | USD: {nv_usd:,.0f} | EUR: {nv_eur:,.0f} | Emami: {nv_emami:,.0f} | Gold18: {nv_g18:,.0f}", flush=True)
    except Exception as e:
        print(f"[2] Navasan.net   | ERROR: {e}", flush=True)

    try:
        bb_html = fetch("https://www.bonbast" + ".com")
        bb_usd = extract_near(bb_html, "US Dollar", 150000, 500000)
        bb_eur = extract_near(bb_html, "Euro", 150000, 600000)
        bb_emami = extract_near(bb_html, "Emami", 100000000, 500000000)
        print(f"[3] Bonbast.com   | USD: {bb_usd:,.0f} | EUR: {bb_eur:,.0f} | Emami: {bb_emami:,.0f}", flush=True)
    except Exception as e:
        print(f"[3] Bonbast.com   | ERROR: {e}", flush=True)

    try:
        mz_html = fetch("https://mazaneh" + ".net")
        mz_usd = extract_near(mz_html, "دلار", 150000, 500000)
        mz_emami = extract_near(mz_html, "امامی", 100000000, 500000000)
        mz_g18 = extract_near(mz_html, "۱۸ عیار", 10000000, 60000000)
        print(f"[4] Mazaneh.net   | USD: {mz_usd:,.0f} | Emami: {mz_emami:,.0f} | Gold18: {mz_g18:,.0f}", flush=True)
    except Exception as e:
        print(f"[4] Mazaneh.net   | ERROR: {e}", flush=True)

    try:
        tg_data = json.loads(fetch("https://call5.tgju" + ".org/ajax.json", accept="application/json"))
        cur = tg_data.get("current", {})
        tg_usd = clean_num(cur.get("price_dollar_dt", {}).get("p")) / 10.0
        tg_eur = clean_num(cur.get("price_eur", {}).get("p")) / 10.0
        tg_emami = clean_num(cur.get("sekee", {}).get("p")) / 10.0
        tg_g18 = clean_num(cur.get("geram18", {}).get("p")) / 10.0
        tg_usdt = clean_num(cur.get("crypto-tether-irr", {}).get("p")) / 10.0
        print(f"[5] TGJU.org      | USD: {tg_usd:,.0f} | EUR: {tg_eur:,.0f} | Emami: {tg_emami:,.0f} | Gold18: {tg_g18:,.0f} | USDT: {tg_usdt:,.0f}", flush=True)
    except Exception as e:
        print(f"[5] TGJU.org      | ERROR: {e}", flush=True)

    try:
        wl_data = json.loads(fetch("https://api.wallex" + ".ir/v1/markets", accept="application/json"))
        wl_usdt = float(wl_data["result"]["symbols"]["USDTTMN"]["stats"]["lastPrice"])
        bp_data = json.loads(fetch("https://api.bitpin" + ".ir/v1/mkt/markets/", accept="application/json"))
        bp_usdt = 0.0
        for it in bp_data.get("results", []):
            if it.get("code") == "USDT_IRT":
                bp_usdt = float(it.get("price", 0))
                break
        print(f"[6] Crypto Exchanges | Wallex USDT: {wl_usdt:,.0f} | Bitpin USDT: {bp_usdt:,.0f}", flush=True)
    except Exception as e:
        print(f"[6] Crypto Exchanges | ERROR: {e}", flush=True)
