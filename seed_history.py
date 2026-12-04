import os
import json
import time
import urllib.request

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

if SUPABASE_URL.endswith("/rest/v1"):
    SUPABASE_URL = SUPABASE_URL[:-8]

CRYPTO_LIST = [
    ("BTC", "BTC"), ("ETH", "ETH"), ("XRP", "XRP"), ("SOL", "SOL"),
    ("PAXG", "PAXG"), ("GRAM", "TON"), ("DOGE", "DOGE"), ("LINK", "LINK"),
    ("XMR", "XMR"), ("BNB", "BNB"), ("TRX", "TRX"), ("ADA", "ADA"),
    ("ZEC", "ZEC"), ("SUI", "SUI"), ("LTC", "LTC"), ("NOT", "NOT")
]

TGJU_LIST = [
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
    ("Emami", "sekee", 10.0),
    ("Bahar", "sekeb", 10.0),
    ("Half", "nim", 10.0),
    ("Qtr", "rob", 10.0),
    ("Mithqal", "mesghal", 10.0),
    ("Gold18", "geram18", 10.0),
]

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def upsert_rows(rows):
    if not rows or not SUPABASE_URL or not SUPABASE_KEY:
        return
    url = f"{SUPABASE_URL}/rest/v1/candles?on_conflict=symbol,timeframe,time"
    for i in range(0, len(rows), 500):
        chunk = rows[i:i+500]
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
        except Exception as e:
            print(f"DB Err: {e}")

if __name__ == "__main__":
    for db_sym, cc_sym in CRYPTO_LIST:
        try:
            url = f"https://cryptocompare.com{cc_sym}&tsym=USD&limit=2000&aggregate=1"
            d = get_json(url)
            raw = d.get("Data", {}).get("Data", [])
            rows = []
            for c in raw:
                if float(c.get("close", 0)) > 0:
                    rows.append({
                        "symbol": db_sym,
                        "timeframe": "1D",
                        "time": int(c["time"]),
                        "open": float(c["open"]),
                        "high": float(c["high"]),
                        "low": float(c["low"]),
                        "close": float(c["close"])
                    })
            upsert_rows(rows)
            print(f"{db_sym}: {len(rows)} rows")
            time.sleep(0.4)
        except Exception as e:
            print(f"{db_sym} err: {e}")

    for db_sym, slug, div_f in TGJU_LIST:
        try:
            url = f"https://tgju.org{slug}?lang=fa&order_dir=asc&length=5000"
            d = get_json(url)
            rows = []
            for item in d.get("data", []):
                try:
                    o = float(str(item[0]).replace(",", "")) / div_f
                    l = float(str(item[1]).replace(",", "")) / div_f
                    h = float(str(item[2]).replace(",", "")) / div_f
                    c = float(str(item[3]).replace(",", "")) / div_f
                    dt_str = str(item[6]).strip()
                    ts = int(time.mktime(time.strptime(dt_str[:10], "%Y-%m-%d")))
                    if c > 0:
                        rows.append({
                            "symbol": db_sym,
                            "timeframe": "1D",
                            "time": ts,
                            "open": o,
                            "high": h,
                            "low": l,
                            "close": c
                        })
                except Exception:
                    continue
            upsert_rows(rows)
            print(f"{db_sym}: {len(rows)} rows")
            time.sleep(0.4)
        except Exception as e:
            print(f"{db_sym} err: {e}")
