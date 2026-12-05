import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta

SOURCES = [
    "Tabdeal_Fixed",
    "OMPFinex_Fixed",
    "Bit24_Fixed",
    "TGJU_USDT_Fixed",
    "Excoino",
    "Arzpaya",
    "Sarafex",
    "Mazanneh",
    "Navasan_Web",
    "Alanchand_Web",
    "Bonbast_Web",
]

def fetch_raw(url, accept="application/json"):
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
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="ignore")

def probe():
    res = {}

    try:
        d = json.loads(fetch_raw("https://api.tabdeal" + ".org/r/plots/currency_prices/"))
        items = d if isinstance(d, list) else d.get("data", [])
        for item in items:
            sym = str(item.get("symbol") or item.get("name_en") or "")
            if "USDT" in sym.upper() and "IRT" in sym.upper():
                p = float(item.get("price") or item.get("last_trade_price") or 0)
                if p > 1000:
                    res["Tabdeal_Fixed"] = p
                    break
        if "Tabdeal_Fixed" not in res:
            res["Tabdeal_Fixed"] = f"RAW_KEYS:{str(items[0])[:60]}" if items else "EMPTY"
    except Exception as e:
        res["Tabdeal_Fixed"] = f"ERR:{type(e).__name__}"

    try:
        d = json.loads(fetch_raw("https://api.ompfinex" + ".com/v1/market"))
        items = d.get("data", []) if isinstance(d, dict) else d
        for item in items:
            bc = str(item.get("base_currency", {}).get("id", "")).upper()
            qc = str(item.get("quote_currency", {}).get("id", "")).upper()
            if bc == "USDT" and qc == "IRT":
                p = float(item.get("last_price") or item.get("day_close_price") or 0)
                if p > 1000:
                    res["OMPFinex_Fixed"] = p
                    break
        if "OMPFinex_Fixed" not in res:
            res["OMPFinex_Fixed"] = f"RAW_KEYS:{str(items[0])[:60]}" if items else "EMPTY"
    except Exception as e:
        res["OMPFinex_Fixed"] = f"ERR:{type(e).__name__}"

    try:
        d = json.loads(fetch_raw("https://api.bit24" + ".cash/api/v3/markets"))
        items = d.get("data", {}).get("results", []) if isinstance(d.get("data"), dict) else d.get("data", [])
        for item in items:
            if str(item.get("base_coin_symbol", "")).upper() == "USDT" and str(item.get("quote_coin_symbol", "")).upper() == "IRT":
                p = float(item.get("last_price") or item.get("price") or 0)
                if p > 1000:
                    res["Bit24_Fixed"] = p
                    break
        if "Bit24_Fixed" not in res:
            res["Bit24_Fixed"] = "NOT_FOUND_IN_LIST"
    except Exception as e:
        res["Bit24_Fixed"] = f"ERR:{type(e).__name__}"

    try:
        d = json.loads(fetch_raw("https://call5.tgju" + ".org/ajax.json"))
        cur = d.get("current", {})
        tether_keys = [k for k in cur.keys() if "tether" in k or "usdt" in k]
        found = {}
        for k in tether_keys:
            found[k] = cur[k].get("p")
        res["TGJU_USDT_Fixed"] = str(found) if found else "NO_TETHER_KEY"
    except Exception as e:
        res["TGJU_USDT_Fixed"] = f"ERR:{type(e).__name__}"

    try:
        d = json.loads(fetch_raw("https://market-api.excoino" + ".com/market/symbol-thumb-trend"))
        for item in d:
            if "USDT" in str(item.get("symbol", "")).upper() and "IRR" in str(item.get("symbol", "")).upper():
                p = float(item.get("close", 0)) / 10.0
                if p > 1000:
                    res["Excoino"] = p
                    break
    except Exception as e:
        res["Excoino"] = f"ERR:{type(e).__name__}"

    try:
        d = json.loads(fetch_raw("https://api.arzpaya" + ".com/api/v1/Market/GetMarketInfo"))
        for item in d.get("data", []):
            if str(item.get("symbol", "")).upper() == "USDTIRT":
                p = float(item.get("lastPrice", 0))
                if p > 1000:
                    res["Arzpaya"] = p
                    break
    except Exception as e:
        res["Arzpaya"] = f"ERR:{type(e).__name__}"

    try:
        d = json.loads(fetch_raw("https://api.sarafex" + ".io/api/v1/public/markets"))
        for item in d.get("data", []):
            if "USDT" in str(item.get("symbol", "")).upper() and "IRT" in str(item.get("symbol", "")).upper():
                p = float(item.get("lastPrice", 0))
                if p > 1000:
                    res["Sarafex"] = p
                    break
    except Exception as e:
        res["Sarafex"] = f"ERR:{type(e).__name__}"

    for name, url in [
        ("Mazanneh", "https://mazaneh" + ".net"),
        ("Navasan_Web", "https://www.navasan" + ".net"),
        ("Alanchand_Web", "https://alanchand" + ".com"),
        ("Bonbast_Web", "https://www.bonbast" + ".com")
    ]:
        try:
            html = fetch_raw(url, accept="text/html")
            res[name] = f"HTML_OK (len={len(html)})"
        except Exception as e:
            res[name] = f"ERR:{type(e).__name__}"

    return res

if __name__ == "__main__":
    now_ir = datetime.now(timezone(timedelta(hours=3, minutes=30))).strftime("%H:%M:%S")
    print(f"=== EXTENDED FEED PROBE AT {now_ir} IRST ===", flush=True)
    out = probe()
    for s in SOURCES:
        print(f"{s:18s}: {out.get(s, 'NO_DATA')}", flush=True)
