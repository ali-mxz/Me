import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta

VERCEL_BASE = "https://lizhart" + ".vercel.app"

SYMBOLS_48 = [
    "USDT_IRT", "BTC", "ETH", "XRP", "SOL", "PAXG", "SLVON", "COPXON", "USOON",
    "GRAM", "DOGE", "AVAX", "SHIB", "LINK", "XMR", "BNB", "TRX", "ADA", "ZEC",
    "SUI", "LTC", "NOT",
    "USD", "EUR", "GBP", "CHF", "TRY", "JPY", "THB", "RUB", "CNY", "AED",
    "SGD", "CAD", "AUD", "NZD", "KWD", "MYR", "DKK", "SEK", "NOK", "IQD",
    "Emami", "Bahar", "Half", "Qtr", "Mithqal", "Gold18"
]

RANGES_10 = ["1H", "3H", "1D", "1W", "1M", "3M", "6M", "1Y", "3Y", "ALL"]

def check_one(sym, rng):
    url = f"{VERCEL_BASE}/api/chart?sym={sym}&range={rng}&_t={int(time.time())}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
            candles = d.get("candles", [])
            cnt = len(candles)
            if cnt < 10:
                return f"BALD_OR_EMPTY (count={cnt})", 0.0, 0
            t0 = candles[0]["time"]
            t1 = candles[-1]["time"]
            span_h = (t1 - t0) / 3600.0
            last_c = candles[-1]["close"]
            if last_c <= 0:
                return "ZERO_PRICE", 0.0, span_h
            flat_cnt = sum(1 for c in candles if c["open"] == c["close"] == c["high"] == c["low"])
            if flat_cnt > cnt * 0.75:
                return f"FLAT_LINE ({flat_cnt}/{cnt} flat)", last_c, span_h
            return "OK", last_c, span_h
    except Exception as e:
        return f"HTTP_ERR:{type(e).__name__}", 0.0, 0

if __name__ == "__main__":
    now_ir = datetime.now(timezone(timedelta(hours=3, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")
    print(f"=== 480-CASE CHART DOCTOR AUDIT ({now_ir} IRST) ===\n", flush=True)
    issues = []
    ok_count = 0

    for sym in SYMBOLS_48:
        sym_spans = {}
        sym_prices = {}
        for rng in RANGES_10:
            st, prc, sp = check_one(sym, rng)
            if st == "OK":
                ok_count += 1
                sym_spans[rng] = sp
                sym_prices[rng] = prc
            else:
                issues.append(f"[{sym:8s} | {rng:3s}] -> {st}")

        if "1Y" in sym_spans and "ALL" in sym_spans:
            if sym_spans["ALL"] < sym_spans["1Y"]:
                issues.append(f"[{sym:8s} | ALL] -> SHORTER_THAN_1Y (ALL={sym_spans['ALL']:.0f}h < 1Y={sym_spans['1Y']:.0f}h)")

        if len(sym_prices) >= 2:
            p_vals = list(sym_prices.values())
            if max(p_vals) > min(p_vals) * 1.15:
                issues.append(f"[{sym:8s} | SYNC] -> PRICE_MISMATCH_ACROSS_TFS (min={min(p_vals):,.2f}, max={max(p_vals):,.2f})")

    print(f"TOTAL PASSED: {ok_count}/480", flush=True)
    print(f"TOTAL ISSUES: {len(issues)}\n", flush=True)
    for iss in issues:
        print(iss, flush=True)
