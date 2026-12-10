import os
import csv
import io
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
CM_HOST = "raw.githubusercontent" + ".com"
CM_PATH = "/coinmetrics/data/master/csv/"
GATE_HOST = "api.gateio" + ".ws"
GATE_PATH = "/api/v4/spot/candlesticks"
KR_HOST = "api.kraken" + ".com"
KR_PATH = "/0/public/OHLC"
YH_HOST = "query2.finance.yahoo" + ".com"
YH_PATH = "/v8/finance/chart/"
TGJU_HOST = "api.tgju" + ".org"
TGJU_PATH = "/v1/market/indicator/summary-table-data/"

CRYPTO_LIST = [
    ("BTC", "btc", "BTC_USDT", 1279324800),
    ("LTC", "ltc", "LTC_USDT", 1318032000),
    ("XRP", "xrp", "XRP_USDT", 1375574400),
    ("DOGE", "doge", "DOGE_USDT", 1387065600),
    ("XMR", "xmr", "XMR_USDT", 1400630400),
    ("ETH", "eth", "ETH_USDT", 1438905600),
    ("ZEC", "zec", "ZEC_USDT", 1477612800),
    ("BNB", "bnb", "BNB_USDT", 1500940800),
    ("TRX", "trx", "TRX_USDT", 1505260800),
    ("LINK", "link", "LINK_USDT", 1505865600),
    ("ADA", "ada", "ADA_USDT", 1506816000),
    ("PAXG", "paxg", "PAXG_USDT", 1569456000),
    ("SOL", "sol", "SOL_USDT", 1586476800),
    ("AVAX", "avax", "AVAX_USDT", 1600732800),
    ("SHIB", "shib", "SHIB_USDT", 1618012800),
    ("GRAM", "ton", "TON_USDT", 1630022400),
    ("SUI", "sui", "SUI_USDT", 1683072000),
    ("NOT", "not", "NOT_USDT", 1715817600),
]

COMMODITY_LIST = [
    ("SLVON", "SI=F"),
    ("COPXON", "HG=F"),
    ("USOON", "CL=F"),
]

TGJU_LIST = [
    ("USDT_IRT", ["crypto-tether-irr"], 10.0),
    ("USD", ["price_dollar_dt", "price_dollar_rl"], 10.0),
    ("EUR", ["price_eur"], 10.0),
    ("GBP", ["price_gbp"], 10.0),
    ("CHF", ["price_chf"], 10.0),
    ("TRY", ["price_try"], 10.0),
    ("JPY", ["price_jpy"], 1000.0),
    ("THB", ["price_thb"], 10.0),
    ("RUB", ["price_rub"], 10.0),
    ("CNY", ["price_cny"], 10.0),
    ("AED", ["price_aed_dt", "price_aed"], 10.0),
    ("SGD", ["price_sgd"], 10.0),
    ("CAD", ["price_cad"], 10.0),
    ("AUD", ["price_aud"], 10.0),
    ("NZD", ["price_nzd"], 10.0),
    ("KWD", ["price_kwd"], 10.0),
    ("MYR", ["price_myr"], 10.0),
    ("DKK", ["price_dkk"], 10.0),
    ("SEK", ["price_sek"], 10.0),
    ("NOK", ["price_nok"], 10.0),
    ("IQD", ["price_iqd"], 10.0),
    ("Emami", ["sekee"], 10.0),
    ("Bahar", ["sekeb"], 10.0),
    ("Half", ["nim"], 10.0),
    ("Qtr", ["rob"], 10.0),
    ("Mithqal", ["mesghal"], 10.0),
    ("Gold18", ["geram18"], 10.0),
]

def http_get_text(url, accept="application/json", timeout=35):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": accept,
            "Cache-Control": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")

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
            with urllib.request.urlopen(req, timeout=30) as r:
                r.read()
            saved += len(chunk)
        except Exception as e:
            print(f"DB Upsert Err: {e}", flush=True)
    return saved

def fetch_coinmetrics_csv(db_sym, cm_slug, launch_ts):
    url = f"{PROTO}{CM_HOST}{CM_PATH}{cm_slug}.csv"
    rows = []
    try:
        raw_csv = http_get_text(url, accept="text/csv", timeout=40)
        reader = csv.DictReader(io.StringIO(raw_csv))
        prev_c = 0.0
        for row in reader:
            dt_str = row.get("time", "")
            prc_str = row.get("PriceUSD", "")
            if not dt_str or not prc_str:
                continue
            try:
                ts = date_str_to_utc_ts(dt_str)
                cl = float(prc_str)
                if cl > 0 and ts >= launch_ts:
                    op = prev_c if prev_c > 0 else cl
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": max(op, cl),
                        "low": min(op, cl),
                        "close": cl
                    })
                    prev_c = cl
            except Exception:
                continue
    except Exception:
        pass
    return rows

def fetch_gate_daily(db_sym, gate_pair, launch_ts):
    url = f"{PROTO}{GATE_HOST}{GATE_PATH}?currency_pair={gate_pair}&interval=1d&limit=1000"
    rows = []
    try:
        raw = json.loads(http_get_text(url))
        if isinstance(raw, list):
            for c in raw:
                ts = normalize_day_ts(c[0])
                cl = float(c[2])
                if cl > 0 and ts >= launch_ts:
                    op = float(c[5]) or cl
                    hi = max(float(c[3]), op, cl)
                    lo = min(float(c[4]), op, cl)
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": hi,
                        "low": lo,
                        "close": cl
                    })
    except Exception:
        pass
    return rows

def fetch_kraken_daily(db_sym, k_pair, launch_ts):
    url = f"{PROTO}{KR_HOST}{KR_PATH}?pair={k_pair}&interval=1440&since={launch_ts}"
    rows = []
    try:
        d = json.loads(http_get_text(url))
        key = next((k for k in d.get("result", {}) if k != "last"), None)
        if key:
            for c in d["result"][key]:
                ts = normalize_day_ts(c[0])
                cl = float(c[4])
                if cl > 0 and ts >= launch_ts:
                    op = float(c[1]) or cl
                    hi = max(float(c[2]), op, cl)
                    lo = min(float(c[3]), op, cl)
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": hi,
                        "low": lo,
                        "close": cl
                    })
    except Exception:
        pass
    return rows

def seed_cryptos():
    print("--- PHASE 1A: SEEDING 18 CRYPTOCURRENCIES (CM + GATE + KRAKEN) ---", flush=True)
    for db_sym, cm_slug, gate_pair, launch_ts in CRYPTO_LIST:
        merged = {}
        for r in fetch_coinmetrics_csv(db_sym, cm_slug, launch_ts):
            merged[r["time"]] = r
        for r in fetch_gate_daily(db_sym, gate_pair, launch_ts):
            merged[r["time"]] = r
        if db_sym == "XMR":
            for r in fetch_kraken_daily(db_sym, "XXMRZUSD", launch_ts):
                merged[r["time"]] = r
        all_rows = list(merged.values())
        saved = upsert_rows(all_rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(0.5)

def seed_commodities():
    print("\n--- PHASE 1B: SEEDING 3 COMMODITIES FROM 2010 (EXPLICIT PERIOD) ---", flush=True)
    now_ts = int(time.time())
    for db_sym, yahoo_tk in COMMODITY_LIST:
        url = f"{PROTO}{YH_HOST}{YH_PATH}{yahoo_tk}?period1={YEAR_2010_TS}&period2={now_ts}&interval=1d"
        rows = []
        try:
            d = json.loads(http_get_text(url))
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

def fetch_tgju_slug(slug, div_f):
    rows = []
    for start_idx in (0, 2500):
        url = f"{PROTO}{TGJU_HOST}{TGJU_PATH}{slug}?lang=fa&order_dir=asc&start={start_idx}&length=2500"
        chunk_rows = []
        for attempt in range(3):
            try:
                d = json.loads(http_get_text(url, timeout=40))
                data_list = d.get("data", [])
                for item in data_list:
                    try:
                        o = float(str(item[0]).replace(",", "")) / div_f
                        l = float(str(item[1]).replace(",", "")) / div_f
                        h = float(str(item[2]).replace(",", "")) / div_f
                        c = float(str(item[3]).replace(",", "")) / div_f
                        dt_str = str(item[6]).strip()
                        ts = date_str_to_utc_ts(dt_str)
                        if c > 0 and ts >= YEAR_2010_TS:
                            op = o if o > 0 else c
                            chunk_rows.append({
                                "timeframe": "1D",
                                "time": ts,
                                "open": op,
                                "high": max(h, op, c) if h > 0 else max(op, c),
                                "low": min(l, op, c) if l > 0 else min(op, c),
                                "close": c
                            })
                    except Exception:
                        continue
                rows.extend(chunk_rows)
                if len(data_list) < 2500:
                    return rows
                break
            except Exception as e:
                if attempt == 2:
                    print(f"  [Slug:{slug} start={start_idx}] Err: {e}", flush=True)
                time.sleep(2.5 * (attempt + 1))
        time.sleep(1.2)
    return rows

def seed_tgju():
    print("\n--- PHASE 1C: SEEDING 27 IRAN FX, USDT & GOLD ITEMS ---", flush=True)
    for db_sym, slugs, div_f in TGJU_LIST:
        all_rows = []
        for slug in slugs:
            fetched = fetch_tgju_slug(slug, div_f)
            if fetched:
                for r in fetched:
                    r["symbol"] = db_sym
                all_rows.extend(fetched)
                break
        saved = upsert_rows(all_rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(1.5)

if __name__ == "__main__":
    print("=== START SEED HISTORY V3 (ALL 48 SYMBOLS) ===", flush=True)
    seed_cryptos()
    seed_commodities()
    seed_tgju()
    print("\n=== SEED HISTORY V3 COMPLETED ===", flush=True)
