import json
import time
import random
import urllib.request
from datetime import datetime, timezone, timedelta

SOURCES = [
    "Wallex",
    "Tabdeal",
    "Bitpin",
    "Tetherland",
    "OMPFinex",
    "Ramzinex",
    "AbanTether",
    "Bit24",
    "Nobitex",
    "TGJU_USDT",
    "TGJU_USD",
    "TGJU_EUR",
    "TGJU_EMAMI",
    "Chand_USDT",
]

def get_json(url):
    sep = "&" if "?" in url else "?"
    full_url = f"{url}{sep}_t={int(time.time() * 1000)}"
    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def probe_all():
    res = {}

    try:
        d = get_json("https://api.wallex" + ".ir/v1/markets")
        p = float(d["result"]["symbols"]["USDTTMN"]["stats"]["lastPrice"])
        if p > 1000:
            res["Wallex"] = p
    except Exception as e:
        res["Wallex"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.tabdeal" + ".org/r/plots/currency_prices/")
        for item in d:
            if item.get("symbol") == "USDT_IRT":
                p = float(item.get("price", 0))
                if p > 1000:
                    res["Tabdeal"] = p
                break
    except Exception as e:
        res["Tabdeal"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.bitpin" + ".ir/v1/mkt/markets/")
        for item in d.get("results", []):
            if item.get("code") == "USDT_IRT":
                p = float(item.get("price", 0))
                if p > 1000:
                    res["Bitpin"] = p
                break
    except Exception as e:
        res["Bitpin"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.tetherland" + ".com/api/v5/currencies")
        currencies = d.get("data", {}).get("currencies", {})
        usdt_info = currencies.get("USDT", {})
        p = float(usdt_info.get("price", 0))
        if p > 1000:
            res["Tetherland"] = p
    except Exception as e:
        res["Tetherland"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.ompfinex" + ".com/v1/market")
        for item in d.get("data", []):
            if item.get("base_currency", {}).get("id") == "USDT" and item.get("quote_currency", {}).get("id") == "IRT":
                p = float(item.get("last_price", 0))
                if p > 1000:
                    res["OMPFinex"] = p
                break
    except Exception as e:
        res["OMPFinex"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://publicapi.ramzinex" + ".com/exchange/api/v1.0/exchange/pairs")
        for item in d.get("data", []):
            if item.get("tv_symbol", {}).get("ramzinex") == "usdtirr":
                p = float(item.get("buy", 0)) / 10.0
                if p > 1000:
                    res["Ramzinex"] = p
                break
    except Exception as e:
        res["Ramzinex"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://abantether" + ".com/api/v1/otc/coin-price")
        for item in d:
            if item.get("symbol") == "USDT":
                p = float(item.get("priceBuy", 0))
                if p > 1000:
                    res["AbanTether"] = p
                break
    except Exception as e:
        res["AbanTether"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.bit24" + ".cash/api/v3/markets")
        for item in d.get("data", []):
            if item.get("base_coin_symbol") == "USDT" and item.get("quote_coin_symbol") == "IRT":
                p = float(item.get("last_price", 0))
                if p > 1000:
                    res["Bit24"] = p
                break
    except Exception as e:
        res["Bit24"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.nobitex" + ".ir/market/stats?srcCurrency=usdt&dstCurrency=rls")
        p = float(d["stats"]["usdt-rls"]["latest"]) / 10.0
        if p > 1000:
            res["Nobitex"] = p
    except Exception as e:
        res["Nobitex"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://call5.tgju" + ".org/ajax.json")
        cur = d.get("current", {})
        for k_name, slug in [("TGJU_USDT", "price_tether_irl"), ("TGJU_USD", "price_dollar_dt"), ("TGJU_EUR", "price_eur"), ("TGJU_EMAMI", "sekee")]:
            raw = str(cur.get(slug, {}).get("p", "")).replace(",", "").strip()
            if raw and float(raw) > 1000:
                res[k_name] = float(raw) / 10.0
    except Exception as e:
        res["TGJU_USDT"] = f"ERR:{type(e).__name__}"

    try:
        d = get_json("https://api.chand" + ".ir/api/v1/rates")
        for item in d.get("data", []):
            if item.get("slug") in ("usdt", "tether"):
                p = float(item.get("price", 0))
                if p > 1000:
                    res["Chand_USDT"] = p
                break
    except Exception as e:
        res["Chand_USDT"] = f"ERR:{type(e).__name__}"

    return res

if __name__ == "__main__":
    history = {s: [] for s in SOURCES}
    total_rounds = 7
    print("=== START 30-MIN FEED VERIFICATION TEST ===", flush=True)

    for rnd in range(1, total_rounds + 1):
        now_ir = datetime.now(timezone(timedelta(hours=3, minutes=30))).strftime("%H:%M:%S")
        print(f"\n--- Round {rnd}/{total_rounds} at {now_ir} IRST ---", flush=True)
        snapshot = probe_all()
        for s in SOURCES:
            val = snapshot.get(s, "NO_DATA")
            print(f"{s:14s}: {val}", flush=True)
            if isinstance(val, (int, float)):
                history[s].append(val)

        if rnd < total_rounds:
            wait_sec = random.randint(210, 300)
            print(f"Waiting {wait_sec}s before next probe...", flush=True)
            time.sleep(wait_sec)

    print("\n================ FINAL SUMMARY ================", flush=True)
    for s in SOURCES:
        vals = history[s]
        if not vals:
            print(f"{s:14s} | OK: 0/{total_rounds} | STATUS: BLOCKED / FAILED", flush=True)
        else:
            mn, mx = min(vals), max(vals)
            diff = mx - mn
            status = "DYNAMIC (LIVE)" if diff > 0 else "STATIC (FROZEN OR NO TRADE)"
            print(f"{s:14s} | OK: {len(vals)}/{total_rounds} | Min: {mn:,.0f} | Max: {mx:,.0f} | Diff: {diff:,.0f} | {status}", flush=True)
