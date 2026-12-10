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
OKX_HOST = "www.okx" + ".com"
OKX_PATH = "/api/v5/market/history-candles"
GATE_HOST = "api.gateio" + ".ws"
GATE_PATH = "/api/v4/spot/candlesticks"

TARGETS = [
    ("GRAM", "TON-USDT", "TON_USDT", 1630022400),
    ("SOL", "SOL-USDT", "SOL_USDT", 1586476800),
    ("AVAX", "AVAX-USDT", "AVAX_USDT", 1600732800),
    ("SHIB", "SHIB-USDT", "SHIB_USDT", 1618012800),
]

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

def fetch_okx_all_daily(db_sym, okx_pair, launch_ts):
    rows = []
    after_ms = int(time.time() * 1000)
    for _ in range(30):
        url = f"{PROTO}{OKX_HOST}{OKX_PATH}?instId={okx_pair}&bar=1Dutc&limit=100&after={after_ms}"
        try:
            d = http_get_json(url)
            items = d.get("data", [])
            if not items:
                break
            min_ms = after_ms
            for c in items:
                ms = int(c[0])
                if ms < min_ms:
                    min_ms = ms
                ts = normalize_day_ts(ms // 1000)
                op = float(c[1])
                hi = float(c[2])
                lo = float(c[3])
                cl = float(c[4])
                if cl > 0 and ts >= launch_ts:
                    op = op if op > 0 else cl
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": max(hi, op, cl),
                        "low": min(lo, op, cl),
                        "close": cl
                    })
            if (min_ms // 1000) <= launch_ts or min_ms == after_ms:
                break
            after_ms = min_ms
            time.sleep(0.35)
        except Exception:
            break
    return rows

def fetch_gate_paged_daily(db_sym, gate_pair, launch_ts):
    rows = []
    to_ts = int(time.time())
    for _ in range(6):
        url = f"{PROTO}{GATE_HOST}{GATE_PATH}?currency_pair={gate_pair}&interval=1d&limit=900&to={to_ts}"
        try:
            items = http_get_json(url)
            if not isinstance(items, list) or not items:
                break
            min_ts = to_ts
            for c in items:
                ts = normalize_day_ts(int(c[0]))
                if ts < min_ts:
                    min_ts = ts
                cl = float(c[2])
                if cl > 0 and ts >= launch_ts:
                    op = float(c[5]) or cl
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": max(float(c[3]), op, cl),
                        "low": min(float(c[4]), op, cl),
                        "close": cl
                    })
            if min_ts <= launch_ts or min_ts == to_ts:
                break
            to_ts = min_ts - 86400
            time.sleep(0.4)
        except Exception:
            break
    return rows

if __name__ == "__main__":
    print("=== START PATCHING GRAM, SOL, AVAX, SHIB HISTORY ===", flush=True)
    for db_sym, okx_pair, gate_pair, launch_ts in TARGETS:
        merged = {}
        for r in fetch_gate_paged_daily(db_sym, gate_pair, launch_ts):
            merged[r["time"]] = r
        for r in fetch_okx_all_daily(db_sym, okx_pair, launch_ts):
            merged[r["time"]] = r
        all_rows = list(merged.values())
        saved = upsert_rows(all_rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(0.5)
    print("=== PATCH COMPLETED ===", flush=True)
