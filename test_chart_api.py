import json
import time
import urllib.request
from datetime import datetime, timezone

VERCEL_BASE = "https://lizhart.vercel.app"
TEST_SYMBOLS = ["BTC", "USD", "EUR", "Emami", "Gold18", "IQD"]
RANGES = ["1D", "1W", "1M", "3M", "6M", "1Y", "ALL"]

def fmt_ts(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def check_endpoint(sym, rng):
    url = f"{VERCEL_BASE}/api/chart?sym={sym}&range={rng}&_t={int(time.time())}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
            candles = d.get("candles", [])
            cnt = len(candles)
            if cnt < 2:
                return f"COUNT={cnt} (INSUFFICIENT / BALD)"
            t0 = candles[0]["time"]
            t1 = candles[-1]["time"]
            span_hours = (t1 - t0) / 3600.0
            span_days = span_hours / 24.0
            return f"COUNT={cnt:4d} | Span={span_hours:7.1f}h ({span_days:6.1f}d) | From={fmt_ts(t0)} -> To={fmt_ts(t1)}"
    except Exception as e:
        return f"ERROR: {e}"

if __name__ == "__main__":
    print("=== VERCEL /api/chart ACCURACY & DENSITY AUDIT ===", flush=True)
    for sym in TEST_SYMBOLS:
        print(f"\n--- SYMBOL: {sym} ---", flush=True)
        for rng in RANGES:
            print(f"  [{rng:3s}] {check_endpoint(sym, rng)}", flush=True)
