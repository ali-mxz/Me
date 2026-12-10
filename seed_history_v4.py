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
TGJU_API = "api.tgju" + ".org"
TGJU_WEB = "www.tgju" + ".org"
TGJU_PATH = "/v1/market/indicator/summary-table-data/"
KR_HOST = "api.kraken" + ".com"
KR_PATH = "/0/public/OHLC"
KC_HOST = "api.kucoin" + ".com"
KC_PATH = "/api/v1/market/candles"

REMAINING_CRYPTOS = [
    ("SOL", "SOLUSD", "SOL-USDT", 1586476800),
    ("AVAX", "AVAXUSD", "AVAX-USDT", 1600732800),
    ("SHIB", "SHIBUSD", "SHIB-USDT", 1618012800),
    ("GRAM", "TONUSD", "TON-USDT", 1630022400),
    ("SUI", "SUIUSD", "SUI-USDT", 1683072000),
]

TGJU_LIST = [
    ("USDT_IRT", ["crypto-tether-irr"], 10.0),
    ("USD", ["price_dollar_rl", "price_dollar_dt"], 10.0),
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

def http_get_json(url, referer=None, timeout=30):
    hdrs = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
        "X-Requested-With": "XMLHttpRequest",
        "Cache-Control": "no-cache"
    }
    if referer:
        hdrs["Referer"] = referer
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", errors="ignore")
        return json.loads(raw)

def normalize_day_ts(ts):
    return (int(ts) // 86400) * 86400

def parse_any_date_to_utc_ts(dt_str):
    s = str(dt_str).strip().replace("/", "-")[:10]
    dt = datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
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

def fetch_kucoin_all_daily(db_sym, kc_pair, launch_ts):
    rows = []
    end_at = int(time.time())
    while end_at > launch_ts:
        start_at = max(launch_ts, end_at - (1400 * 86400))
        url = f"{PROTO}{KC_HOST}{KC_PATH}?type=1day&symbol={kc_pair}&startAt={start_at}&endAt={end_at}"
        try:
            d = http_get_json(url)
            items = d.get("data", [])
            if not items:
                break
            for c in items:
                ts = normalize_day_ts(int(c[0]))
                op = float(c[1])
                cl = float(c[2])
                hi = float(c[3])
                lo = float(c[4])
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
            end_at = start_at - 86400
            time.sleep(0.5)
        except Exception:
            break
    return rows

def fetch_kraken_daily(db_sym, kr_pair, launch_ts):
    rows = []
    url = f"{PROTO}{KR_HOST}{KR_PATH}?pair={kr_pair}&interval=1440&since={launch_ts}"
    try:
        d = http_get_json(url)
        key = next((k for k in d.get("result", {}) if k != "last"), None)
        if key:
            for c in d["result"][key]:
                ts = normalize_day_ts(c[0])
                cl = float(c[4])
                if cl > 0 and ts >= launch_ts:
                    op = float(c[1]) or cl
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": max(float(c[2]), op, cl),
                        "low": min(float(c[3]), op, cl),
                        "close": cl
                    })
    except Exception:
        pass
    return rows

def seed_remaining_cryptos():
    print("--- PHASE 4A: COMPLETING 5 REMAINING CRYPTOS FROM LAUNCH ---", flush=True)
    for db_sym, kr_pair, kc_pair, launch_ts in REMAINING_CRYPTOS:
        merged = {}
        for r in fetch_kucoin_all_daily(db_sym, kc_pair, launch_ts):
            merged[r["time"]] = r
        for r in fetch_kraken_daily(db_sym, kr_pair, launch_ts):
            merged[r["time"]] = r
        all_rows = list(merged.values())
        saved = upsert_rows(all_rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(0.6)

def fetch_tgju_full_history(slug, div_f):
    rows = []
    start_idx = 0
    page_len = 1000
    total_records = None
    ref_url = f"{PROTO}{TGJU_WEB}/profile/{slug}/history"

    while True:
        url = (
            f"{PROTO}{TGJU_API}{TGJU_PATH}{slug}"
            f"?lang=fa&order_dir=asc&draw=1&columns%5B0%5D%5Bdata%5D=0"
            f"&start={start_idx}&length={page_len}"
        )
        chunk_data = None
        for attempt in range(3):
            try:
                d = http_get_json(url, referer=ref_url, timeout=35)
                if total_records is None:
                    total_records = int(d.get("recordsTotal", 0))
                chunk_data = d.get("data", [])
                break
            except Exception as e:
                if attempt == 2:
                    print(f"  [Slug:{slug} start={start_idx}] Err: {e}", flush=True)
                time.sleep(2.0 * (attempt + 1))

        if not chunk_data:
            break

        for item in chunk_data:
            try:
                o = float(str(item[0]).replace(",", "")) / div_f
                l = float(str(item[1]).replace(",", "")) / div_f
                h = float(str(item[2]).replace(",", "")) / div_f
                c = float(str(item[3]).replace(",", "")) / div_f
                dt_raw = str(item[6]).strip()
                if not dt_raw or "-" == dt_raw:
                    dt_raw = str(item[7]).strip()
                ts = parse_any_date_to_utc_ts(dt_raw)
                if c > 0 and ts >= YEAR_2010_TS:
                    op = o if o > 0 else c
                    rows.append({
                        "timeframe": "1D",
                        "time": ts,
                        "open": op,
                        "high": max(h, op, c) if h > 0 else max(op, c),
                        "low": min(l, op, c) if l > 0 else min(op, c),
                        "close": c
                    })
            except Exception:
                continue

        start_idx += len(chunk_data)
        if len(chunk_data) < page_len:
            break
        if total_records and start_idx >= total_records:
            break
        time.sleep(0.7)

    return rows

def seed_tgju_all():
    print("\n--- PHASE 4B: SEEDING ALL 27 IRAN FX, USDT & GOLD ITEMS ---", flush=True)
    for db_sym, slugs, div_f in TGJU_LIST:
        all_rows = []
        for slug in slugs:
            fetched = fetch_tgju_full_history(slug, div_f)
            if fetched:
                for r in fetched:
                    r["symbol"] = db_sym
                all_rows.extend(fetched)
                break
        saved = upsert_rows(all_rows)
        first_dt = datetime.fromtimestamp(min(x["time"] for x in all_rows), tz=timezone.utc).strftime("%Y-%m-%d") if all_rows else "N/A"
        print(f"[{db_sym:8s}] Saved: {saved:5d} rows | Start: {first_dt}", flush=True)
        time.sleep(1.0)

if __name__ == "__main__":
    print("=== START SEED HISTORY V4 (COMPLETING ALL ARCHIVES) ===", flush=True)
    seed_remaining_cryptos()
    seed_tgju_all()
    print("\n=== SEED HISTORY V4 COMPLETED ===", flush=True)
