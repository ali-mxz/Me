import os
import json
import time
import urllib.request
from datetime import datetime, timezone

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

if SUPABASE_URL.endswith("/rest/v1"):
    SUPABASE_URL = SUPABASE_URL[:-8]

PROTO = "https" + "://"
BN_HOST = "data-api.binance.vision"
BN_PATH = "/api/v3/klines"
BB_HOST = "api.bybit" + ".com"
BB_PATH = "/v5/market/kline"
BG_HOST = "api.bitget" + ".com"
BG_PATH = "/api/v2/spot/market/history-candles"

LAUNCH_TS = 1630022400

def http_get_json(url, timeout=25):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Cache-Control": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))

def normalize_day_ts(ts):
    return (int(ts) // 86400) * 86400

def upsert_rows(rows):
    if not rows or not SUPABASE_URL or not SUPABASE_KEY:
        return 0
    dedup = {}
    for r in rows:
        dedup[(r["symbol"], r["timeframe"], r["time"])] = r
    clean_rows = sorted(dedup.values(), key=lambda x: x["time"])

    url = f"{SUPABASE_URL}/rest/v1/candles?on_conflict=symbol,timeframe,time"
    saved = 0
    for i in range(0, len(clean_rows), 500):
        chunk = clean_rows[i:i + 500]
        req = urllib.request.Request(
            url,
            data=json.dumps(chunk).encode("utf-8"),
            headers={
                "apikey": SUPABASE_KEY,
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=minimal"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                r.read()
            saved += len(chunk)
        except Exception as e:
            print(f"DB Upsert Err: {e}", flush=True)
    return saved

def fetch_binance_vision():
    rows = []
    start_ms = LAUNCH_TS * 1000
    for _ in range(10):
        url = f"{PROTO}{BN_HOST}{BN_PATH}?symbol=TONUSDT&interval=1d&limit=1000&startTime={start_ms}"
        try:
            items = http_get_json(url)
            if not isinstance(items, list) or not items:
                break
            max_ms = start_ms
            for c in items:
                ms = int(c[0])
                if ms > max_ms:
                    max_ms = ms
                ts = normalize_day_ts(ms // 1000)
                op = float(c[1])
                hi = float(c[2])
                lo = float(c[3])
                cl = float(c[4])
                if cl > 0 and ts >= LAUNCH_TS:
                    rows.append({
                        "symbol": "GRAM",
                        "timeframe": "1D",
                        "time": ts,
                        "open": op if op > 0 else cl,
                        "high": max(hi, op, cl),
                        "low": min(lo, op, cl),
                        "close": cl
                    })
            if len(items) < 1000 or max_ms == start_ms:
                break
            start_ms = max_ms + 86400000
            time.sleep(0.3)
        except Exception as e:
            print(f"Binance Vision Err: {e}", flush=True)
            break
    return rows

def fetch_bybit():
    rows = []
    end_ms = int(time.time() * 1000)
    for _ in range(10):
        url = f"{PROTO}{BB_HOST}{BB_PATH}?category=spot&symbol=TONUSDT&interval=D&limit=1000&end={end_ms}"
        try:
            d = http_get_json(url)
            items = d.get("result", {}).get("list", [])
            if not items:
                break
            min_ms = end_ms
            for c in items:
                ms = int(c[0])
                if ms < min_ms:
                    min_ms = ms
                ts = normalize_day_ts(ms // 1000)
                op = float(c[1])
                hi = float(c[2])
                lo = float(c[3])
                cl = float(c[4])
                if cl > 0 and ts >= LAUNCH_TS:
                    rows.append({
                        "symbol": "GRAM",
                        "timeframe": "1D",
                        "time": ts,
                        "open": op if op > 0 else cl,
                        "high": max(hi, op, cl),
                        "low": min(lo, op, cl),
                        "close": cl
                    })
            if (min_ms // 1000) <= LAUNCH_TS or min_ms == end_ms:
                break
            end_ms = min_ms - 86400000
            time.sleep(0.3)
        except Exception as e:
            print(f"Bybit Err: {e}", flush=True)
            break
    return rows

if __name__ == "__main__":
    print("=== START SEEDING GRAM (TON) FULL HISTORY ===", flush=True)
    merged = {}
    for r in fetch_bybit():
        merged[r["time"]] = r
    for r in fetch_binance_vision():
        merged[r["time"]] = r
    all_rows = list(merged.values())
    saved = upsert_rows(all_rows)
    first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
    print(f"[GRAM    ] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
    print("=== GRAM SEED COMPLETED ===", flush=True)
