import os
import json
import time
import urllib.request
from datetime import datetime, timezone

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

if SUPABASE_URL.endswith("/rest/v1"):
    SUPABASE_URL = SUPABASE_URL[:-8]

YEAR_2010_TS = 1262304000

PROTO = "https" + "://"
CC_HOST = "min-api.cryptocompare" + ".com"
CC_PATH = "/data/v2/histoday?fsym="
YH_HOST = "query2.finance.yahoo" + ".com"
YH_PATH = "/v8/finance/chart/"
TGJU_HOST = "api.tgju" + ".org"
TGJU_PATH = "/v1/market/indicator/summary-table-data/"

CRYPTO_LIST = [
    ("BTC", "BTC", 1279324800),
    ("LTC", "LTC", 1318032000),
    ("XRP", "XRP", 1375574400),
    ("DOGE", "DOGE", 1387065600),
    ("XMR", "XMR", 1400630400),
    ("ETH", "ETH", 1438905600),
    ("ZEC", "ZEC", 1477612800),
    ("BNB", "BNB", 1500940800),
    ("TRX", "TRX", 1505260800),
    ("LINK", "LINK", 1505865600),
    ("ADA", "ADA", 1506816000),
    ("PAXG", "PAXG", 1569456000),
    ("SOL", "SOL", 1586476800),
    ("AVAX", "AVAX", 1600732800),
    ("SHIB", "SHIB", 1618012800),
    ("GRAM", "TON", 1630022400),
    ("SUI", "SUI", 1683072000),
    ("NOT", "NOT", 1715817600),
]

COMMODITY_LIST = [
    ("SLVON", "SI=F"),
    ("COPXON", "HG=F"),
    ("USOON", "CL=F"),
]

TGJU_LIST = [
    ("USDT_IRT", "crypto-tether-irr", 10.0),
    ("USD", "price_dollar_rl", 10.0),
    ("EUR", "price_eur", 10.0),
    ("GBP", "price_gbp", 10.0),
    ("CHF", "price_chf", 10.0),
    ("TRY", "price_try", 10.0),
    ("JPY", "price_jpy", 1000.0),
    ("THB", "price_thb", 10.0),
    ("RUB", "price_rub", 10.0),
    ("CNY", "price_cny", 10.0),
    ("AED", "price_aed_dt", 10.0),
    ("SGD", "price_sgd", 10.0),
    ("CAD", "price_cad", 10.0),
    ("AUD", "price_aud", 10.0),
    ("NZD", "price_nzd", 10.0),
    ("KWD", "price_kwd", 10.0),
    ("MYR", "price_myr", 10.0),
    ("DKK", "price_dkk", 10.0),
    ("SEK", "price_sek", 10.0),
    ("NOK", "price_nok", 10.0),
    ("IQD", "price_iqd", 10.0),
    ("Emami", "sekee", 10.0),
    ("Bahar", "sekeb", 10.0),
    ("Half", "nim", 10.0),
    ("Qtr", "rob", 10.0),
    ("Mithqal", "mesghal", 10.0),
    ("Gold18", "geram18", 10.0),
]

def get_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Cache-Control": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def normalize_day_ts(ts):
    return (int(ts) // 86400) * 86400

def date_str_to_utc_ts(dt_str):
    clean_date = dt_str.strip()[:10]
    dt = datetime.strptime(clean_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(dt.timestamp())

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

def seed_cryptos():
    print("--- PHASE 1A: SEEDING 18 CRYPTOCURRENCIES FROM LAUNCH ---", flush=True)
    now_ts = int(time.time())
    for db_sym, cc_sym, launch_ts in CRYPTO_LIST:
        cursor = now_ts
        all_rows = []
        for page in range(5):
            url = f"{PROTO}{CC_HOST}{CC_PATH}{cc_sym}&tsym=USD&limit=2000&toTs={cursor}"
            try:
                d = get_json(url)
                raw = d.get("Data", {}).get("Data", [])
                if not raw:
                    break
                valid_chunk = []
                for c in raw:
                    ts = normalize_day_ts(c.get("time", 0))
                    cl = float(c.get("close", 0))
                    if cl > 0 and ts >= launch_ts:
                        op = float(c.get("open", cl)) or cl
                        hi = max(float(c.get("high", cl)), op, cl)
                        lo = min(float(c.get("low", cl)), op, cl)
                        valid_chunk.append({
                            "symbol": db_sym,
                            "timeframe": "1D",
                            "time": ts,
                            "open": op,
                            "high": hi,
                            "low": lo,
                            "close": cl
                        })
                if not valid_chunk:
                    break
                all_rows.extend(valid_chunk)
                earliest = min(x["time"] for x in valid_chunk)
                if earliest <= launch_ts + 86400 or len(raw) < 1800:
                    break
                cursor = earliest - 86400
                time.sleep(1.1)
            except Exception as e:
                print(f"[{db_sym}] Page {page} Err: {e}", flush=True)
                break
        saved = upsert_rows(all_rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(0.8)

def seed_commodities():
    print("\n--- PHASE 1B: SEEDING 3 COMMODITIES FROM 2010 ---", flush=True)
    for db_sym, yahoo_tk in COMMODITY_LIST:
        url = f"{PROTO}{YH_HOST}{YH_PATH}{yahoo_tk}?interval=1d&range=max"
        rows = []
        try:
            d = get_json(url)
            res = d.get("chart", {}).get("result", [])
            if res:
                timestamps = res[0].get("timestamp", [])
                quotes = res[0].get("indicators", {}).get("quote", [{}])[0]
                opens = quotes.get("open", [])
                highs = quotes.get("high", [])
                lows = quotes.get("low", [])
                closes = quotes.get("close", [])
                for i in range(len(timestamps)):
                    ts = normalize_day_ts(timestamps[i])
                    if ts < YEAR_2010_TS:
                        continue
                    cl = closes[i] if i < len(closes) else None
                    if cl is None or float(cl) <= 0:
                        continue
                    cl = float(cl)
                    op = float(opens[i]) if (i < len(opens) and opens[i] is not None and float(opens[i]) > 0) else cl
                    hi = float(highs[i]) if (i < len(highs) and highs[i] is not None and float(highs[i]) > 0) else cl
                    lo = float(lows[i]) if (i < len(lows) and lows[i] is not None and float(lows[i]) > 0) else cl
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": max(hi, op, cl),
                        "low": min(lo, op, cl),
                        "close": cl
                    })
        except Exception as e:
            print(f"[{db_sym}] Yahoo Err: {e}", flush=True)
        saved = upsert_rows(rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in rows), tz=timezone.utc).strftime("%Y-%m-%d") if rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(0.8)

def seed_tgju():
    print("\n--- PHASE 1C: SEEDING 27 IRAN FX, USDT & GOLD ITEMS ---", flush=True)
    for db_sym, slug, div_f in TGJU_LIST:
        url = f"{PROTO}{TGJU_HOST}{TGJU_PATH}{slug}?lang=fa&order_dir=asc&length=10000"
        rows = []
        try:
            d = get_json(url)
            for item in d.get("data", []):
                try:
                    o = float(str(item[0]).replace(",", "")) / div_f
                    l = float(str(item[1]).replace(",", "")) / div_f
                    h = float(str(item[2]).replace(",", "")) / div_f
                    c = float(str(item[3]).replace(",", "")) / div_f
                    dt_str = str(item[6]).strip()
                    ts = date_str_to_utc_ts(dt_str)
                    if c > 0 and ts >= YEAR_2010_TS:
                        op = o if o > 0 else c
                        rows.append({
                            "symbol": db_sym,
                            "timeframe": "1D",
                            "time": ts,
                            "open": op,
                            "high": max(h, op, c) if h > 0 else max(op, c),
                            "low": min(l, op, c) if l > 0 else min(op, c),
                            "close": c
                        })
                except Exception:
                    continue
        except Exception as e:
            print(f"[{db_sym}] TGJU Err: {e}", flush=True)
        saved = upsert_rows(rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in rows), tz=timezone.utc).strftime("%Y-%m-%d") if rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(0.6)

if __name__ == "__main__":
    print("=== START SEED HISTORY V2 (ALL 48 SYMBOLS) ===", flush=True)
    seed_cryptos()
    seed_commodities()
    seed_tgju()
    print("\n=== SEED HISTORY V2 COMPLETED ===", flush=True)
