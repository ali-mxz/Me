import os
import json
import time
import urllib.request
from datetime import datetime, timezone

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

if SUPABASE_URL.endswith("/rest/v1"):
    SUPABASE_URL = SUPABASE_URL[:-8]

ALL_48_ITEMS = [
    ("USDT_IRT", 1262304000), ("BTC", 1279324800), ("ETH", 1438905600),
    ("XRP", 1375574400), ("SOL", 1586476800), ("PAXG", 1569456000),
    ("SLVON", 1262304000), ("COPXON", 1262304000), ("USOON", 1262304000),
    ("GRAM", 1630022400), ("DOGE", 1387065600), ("AVAX", 1600732800),
    ("SHIB", 1618012800), ("LINK", 1505865600), ("XMR", 1400630400),
    ("BNB", 1500940800), ("TRX", 1505260800), ("ADA", 1506816000),
    ("ZEC", 1477612800), ("SUI", 1683072000), ("LTC", 1318032000),
    ("NOT", 1715817600), ("USD", 1262304000), ("EUR", 1262304000),
    ("GBP", 1262304000), ("CHF", 1262304000), ("TRY", 1262304000),
    ("JPY", 1262304000), ("THB", 1262304000), ("RUB", 1262304000),
    ("CNY", 1262304000), ("AED", 1262304000), ("SGD", 1262304000),
    ("CAD", 1262304000), ("AUD", 1262304000), ("NZD", 1262304000),
    ("KWD", 1262304000), ("MYR", 1262304000), ("DKK", 1262304000),
    ("SEK", 1262304000), ("NOK", 1262304000), ("IQD", 1262304000),
    ("Emami", 1262304000), ("Bahar", 1262304000), ("Half", 1262304000),
    ("Qtr", 1262304000), ("Mithqal", 1262304000), ("Gold18", 1262304000)
]

def fmt_dt(ts):
    if not ts or ts <= 0:
        return "N/A"
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")

def fetch_all_candles():
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("ERROR: Missing SUPABASE_URL or SUPABASE_KEY")
        return []
    all_rows = []
    step = 1000
    offset = 0
    while True:
        url = f"{SUPABASE_URL}/rest/v1/candles?select=symbol,timeframe,time,open,high,low,close&order=symbol.asc,timeframe.asc,time.asc"
        headers = {
            "apikey": SUPABASE_KEY,
            "Range": f"{offset}-{offset + step - 1}",
            "Prefer": "count=exact"
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read().decode("utf-8")
                chunk = json.loads(raw) if raw.strip() else []
                if not chunk:
                    break
                all_rows.extend(chunk)
                if len(chunk) < step:
                    break
                offset += step
        except Exception as e:
            print(f"FETCH ERROR at offset {offset}: {e}")
            break
    return all_rows

def run_audit():
    print("=== START SUPABASE COMPREHENSIVE CANDLE ARCHIVE AUDIT ===", flush=True)
    t_start = time.time()
    rows = fetch_all_candles()
    elapsed = time.time() - t_start
    print(f"Total Rows Fetched: {len(rows):,} in {elapsed:.2f}s\n", flush=True)

    if not rows:
        print("Database returned 0 rows or connection failed.")
        return

    grouped = {}
    all_tfs = set()
    for r in rows:
        sym = str(r.get("symbol", "UNKNOWN"))
        tf = str(r.get("timeframe", "UNKNOWN"))
        all_tfs.add(tf)
        grouped.setdefault((sym, tf), []).append(r)

    print(f"Discovered Timeframes in DB: {sorted(list(all_tfs))}", flush=True)
    print(f"Total Unique (Symbol, Timeframe) Pairs: {len(grouped)}\n", flush=True)

    print("--- SECTION 1: FULL INVENTORY BY SYMBOL & TIMEFRAME ---", flush=True)
    header = f"{'SYMBOL':12s} | {'TF':5s} | {'COUNT':7s} | {'LIVE':7s} | {'FLAT':7s} | {'FIRST CANDLE (UTC)':16s} | {'LAST CANDLE (UTC)':16s} | {'LAST CLOSE':14s}"
    print(header, flush=True)
    print("-" * len(header), flush=True)

    for (sym, tf) in sorted(grouped.keys()):
        c_list = grouped[(sym, tf)]
        c_list.sort(key=lambda x: int(x.get("time", 0)))
        cnt = len(c_list)
        flat_cnt = 0
        zero_cnt = 0
        for c in c_list:
            op = float(c.get("open") or 0)
            hi = float(c.get("high") or 0)
            lo = float(c.get("low") or 0)
            cl = float(c.get("close") or 0)
            if cl <= 0:
                zero_cnt += 1
            if op == hi == lo == cl:
                flat_cnt += 1
        live_cnt = cnt - flat_cnt
        t_first = int(c_list[0].get("time", 0))
        t_last = int(c_list[-1].get("time", 0))
        last_close = float(c_list[-1].get("close") or 0)
        z_warn = f" [ZERO:{zero_cnt}]" if zero_cnt > 0 else ""
        print(
            f"{sym:12s} | {tf:5s} | {cnt:7d} | {live_cnt:7d} | {flat_cnt:7d} | {fmt_dt(t_first):16s} | {fmt_dt(t_last):16s} | {last_close:14,.4f}{z_warn}",
            flush=True
        )

    print("\n--- SECTION 2: GAP & COVERAGE ANALYSIS AGAINST 48 TARGET ITEMS (1D ARCHIVE) ---", flush=True)
    now_ts = int(time.time())
    for sym, target_start in ALL_48_ITEMS:
        c_1d = grouped.get((sym, "1D"), [])
        expected_days = max(1, (now_ts - target_start) // 86400)
        if not c_1d:
            print(f"{sym:10s} | MISSING_1D_ARCHIVE | Target Start: {fmt_dt(target_start)[:10]} | Expected ~{expected_days} days", flush=True)
        else:
            c_1d.sort(key=lambda x: int(x.get("time", 0)))
            actual_start = int(c_1d[0].get("time", 0))
            actual_end = int(c_1d[-1].get("time", 0))
            missing_head_days = max(0, (actual_start - target_start) // 86400)
            status = "COMPLETE_RANGE" if missing_head_days <= 30 else f"MISSING_HEAD ({missing_head_days}d before {fmt_dt(actual_start)[:10]})"
            print(
                f"{sym:10s} | Rows: {len(c_1d):5d}/{expected_days:5d} | From: {fmt_dt(actual_start)[:10]} To: {fmt_dt(actual_end)[:10]} | {status}",
                flush=True
            )

    print("\n=== AUDIT FINISHED ===", flush=True)

if __name__ == "__main__":
    run_audit()
