import json
import time
import urllib.request
from db_helper import upsert_candles

def fetch_json(host, path):
    url = "https" + "://" + host + path
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

def seed_gateio():
    pairs = [
        ("BTC", "BTC_USDT"), ("ETH", "ETH_USDT"), ("XRP", "XRP_USDT"),
        ("SOL", "SOL_USDT"), ("PAXG", "PAXG_USDT"), ("GRAM", "TON_USDT"),
        ("DOGE", "DOGE_USDT"), ("LINK", "LINK_USDT"), ("XMR", "XMR_USDT"),
        ("BNB", "BNB_USDT"), ("TRX", "TRX_USDT"), ("ADA", "ADA_USDT"),
        ("ZEC", "ZEC_USDT"), ("SUI", "SUI_USDT"), ("LTC", "LTC_USDT"),
        ("NOT", "NOT_USDT")
    ]
    all_rows = []
    host = "api.gateio" + ".ws"
    for sym, pair in pairs:
        for tf, gate_tf, lim in [("1D", "1d", 1000), ("1H", "1h", 720)]:
            try:
                path = f"/api/v4/spot/candlesticks?currency_pair={pair}&interval={gate_tf}&limit={lim}"
                data = fetch_json(host, path)
                if isinstance(data, list):
                    for c in data:
                        ts = int(c.pop(0))
                        _vol = c.pop(0)
                        cl = float(c.pop(0))
                        hi = float(c.pop(0))
                        lo = float(c.pop(0))
                        op = float(c.pop(0))
                        all_rows.append({
                            "symbol": sym, "timeframe": tf, "time": ts,
                            "open": op, "high": hi, "low": lo, "close": cl
                        })
                print(f"Gateio {sym} {tf}: OK ({len(data)} rows)")
                time.sleep(0.15)
            except Exception as e:
                print(f"Gateio {sym} {tf} Err: {e}")
    res = upsert_candles(all_rows)
    print(f"Gateio Upsert Result: {res} | Total rows: {len(all_rows)}")

def seed_nobitex_irt():
    markets = [("USD", "USDTIRT"), ("PAXG_IRT", "PAXGIRT")]
    now_ts = int(time.time())
    all_rows = []
    host = "apiv2.nobitex" + ".ir"
    for sym, mkt in markets:
        for tf, res, days in [("1D", "D", 1000), ("1H", "60", 45)]:
            try:
                frm = now_ts - (days * 86400)
                path = f"/market/udf/history?symbol={mkt}&resolution={res}&from={frm}&to={now_ts}"
                d = fetch_json(host, path)
                if d.get("s") == "ok" and d.get("t"):
                    t_list, o_list, h_list, l_list, c_list = d["t"], d["o"], d["h"], d["l"], d["c"]
                    while t_list:
                        all_rows.append({
                            "symbol": sym,
                            "timeframe": tf,
                            "time": int(t_list.pop(0)),
                            "open": float(o_list.pop(0)) / 10.0,
                            "high": float(h_list.pop(0)) / 10.0,
                            "low": float(l_list.pop(0)) / 10.0,
                            "close": float(c_list.pop(0)) / 10.0
                        })
                print(f"Nobitex {sym} {tf}: OK")
            except Exception as e:
                print(f"Nobitex {sym} {tf} Err: {e}")
    res = upsert_candles(all_rows)
    print(f"Nobitex Upsert Result: {res} | Total rows: {len(all_rows)}")

def seed_tgju_daily():
    tgju_map = [
        ("Emami", "sekee"), ("Bahar", "sekeb"), ("Half", "nim"),
        ("Qtr", "rob"), ("Mithqal", "mesghal"), ("Gold18", "geram18"),
        ("EUR", "price_eur"), ("GBP", "price_gbp"), ("AED", "price_aed"),
        ("TRY", "price_try"), ("CHF", "price_chf"), ("CAD", "price_cad"),
        ("AUD", "price_aud"), ("NZD", "price_nzd"), ("SGD", "price_sgd"),
        ("KWD", "price_kwd"), ("MYR", "price_myr"), ("PKR", "price_pkr"),
        ("DKK", "price_dkk"), ("SEK", "price_sek"), ("NOK", "price_nok"),
        ("RUB", "price_rub"), ("CNY", "price_cny"), ("JPY", "price_jpy")
    ]
    all_rows = []
    host = "api.tgju" + ".org"
    for sym, slug in tgju_map:
        div = 100.0 if sym == "JPY" else 1.0
        try:
            path = f"/v1/market/indicator/summary-table-data/{slug}?length=1000"
            d = fetch_json(host, path)
            rows = d.get("data", [])
            for r in rows:
                if len(r) >= 7:
                    o = float(str(r.pop(0)).replace(",", "")) / (10.0 * div)
                    l = float(str(r.pop(0)).replace(",", "")) / (10.0 * div)
                    h = float(str(r.pop(0)).replace(",", "")) / (10.0 * div)
                    c = float(str(r.pop(0)).replace(",", "")) / (10.0 * div)
                    _chg = r.pop(0)
                    _pct = r.pop(0)
                    date_str = str(r.pop(0)).split(" ").pop(0)
                    ts = int(time.mktime(time.strptime(date_str, "%Y/%m/%d")))
                    if c > 0:
                        all_rows.append({
                            "symbol": sym, "timeframe": "1D", "time": ts,
                            "open": o or c, "high": h or c, "low": l or c, "close": c
                        })
            print(f"TGJU {sym}: {len(rows)} days")
            time.sleep(0.25)
        except Exception as e:
            print(f"TGJU {sym} Err: {e}")
    res = upsert_candles(all_rows)
    print(f"TGJU Upsert Result: {res} | Total rows: {len(all_rows)}")

if __name__ == "__main__":
    print("Starting historical backfill...")
    seed_gateio()
    seed_nobitex_irt()
    seed_tgju_daily()
    print("Done!")
