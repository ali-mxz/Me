import json
import time
import urllib.request
from db_helper import upsert_candles

def fetch_json(url):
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
    """دریافت تاریخچه کندل‌های روزانه (1D) و ساعتی (1H) کریپتوها از Gate.io"""
    pairs = [
        ("BTC", "BTC_USDT"), ("ETH", "ETH_USDT"), ("XRP", "XRP_USDT"),
        ("SOL", "SOL_USDT"), ("PAXG", "PAXG_USDT"), ("GRAM", "TON_USDT"),
        ("DOGE", "DOGE_USDT"), ("LINK", "LINK_USDT"), ("XMR", "XMR_USDT"),
        ("BNB", "BNB_USDT"), ("TRX", "TRX_USDT"), ("ADA", "ADA_USDT"),
        ("ZEC", "ZEC_USDT"), ("SUI", "SUI_USDT"), ("LTC", "LTC_USDT"),
        ("NOT", "NOT_USDT")
    ]
    all_rows = []
    for sym, pair in pairs:
        for tf, gate_tf, lim in [("1D", "1d", 1000), ("1H", "1h", 720)]:
            try:
                url = f"https://gateio.ws{pair}&interval={gate_tf}&limit={lim}"
                data = fetch_json(url)
                if isinstance(data, list):
                    for c in data:
                        all_rows.append({
                            "symbol": sym,
                            "timeframe": tf,
                            "time": int(c[0]),
                            "open": float(c[5]),
                            "high": float(c[3]),
                            "low": float(c[4]),
                            "close": float(c[2])
                        })
                print(f"Gateio {sym} {tf}: OK")
                time.sleep(0.2)
            except Exception as e:
                print(f"Gateio {sym} {tf} Err: {e}")
    upsert_candles(all_rows)

def seed_nobitex_irt():
    """دریافت تاریخچه تتر تومانی (USD) و طلای تومانی از آرشیو نوبیتکس"""
    markets = [("USD", "USDTIRT"), ("PAXG_IRT", "PAXGIRT")]
    now_ts = int(time.time())
    all_rows = []
    for sym, mkt in markets:
        for tf, res, days in [("1D", "D", 1000), ("1H", "60", 45)]:
            try:
                frm = now_ts - (days * 86400)
                url = f"https://nobitex.ir{mkt}&resolution={res}&from={frm}&to={now_ts}"
                d = fetch_json(url)
                if d.get("s") == "ok" and d.get("t"):
                    for i in range(len(d["t"])):
                        # تبدیل ریال به تومان (تقسیم بر 10)
                        all_rows.append({
                            "symbol": sym,
                            "timeframe": tf,
                            "time": int(d["t"][i]),
                            "open": float(d["o"][i]) / 10.0,
                            "high": float(d["h"][i]) / 10.0,
                            "low": float(d["l"][i]) / 10.0,
                            "close": float(d["c"][i]) / 10.0
                        })
                print(f"Nobitex {sym} {tf}: OK")
            except Exception as e:
                print(f"Nobitex {sym} {tf} Err: {e}")
    upsert_candles(all_rows)

def seed_tgju_daily():
    """دریافت آرشیو روزانه چندساله سکه، طلا و ارزها از TGJU"""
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
    for sym, slug in tgju_map:
        div = 100.0 if sym == "JPY" else 1.0
        try:
            url = f"https://tgju.org{slug}?length=1000"
            d = fetch_json(url)
            rows = d.get("data", [])
            for r in rows:
                # ستون 0: باز، 1: کمترین، 2: بیشترین، 3: پایانی، 6: تاریخ میلادی
                if len(r) >= 7:
                    o = float(str(r[0]).replace(",", "")) / (10.0 * div)
                    l = float(str(r[1]).replace(",", "")) / (10.0 * div)
                    h = float(str(r[2]).replace(",", "")) / (10.0 * div)
                    c = float(str(r[3]).replace(",", "")) / (10.0 * div)
                    date_str = str(r[6]).split(" ")[0]
                    ts = int(time.mktime(time.strptime(date_str, "%Y/%m/%d")))
                    if c > 0:
                        all_rows.append({
                            "symbol": sym, "timeframe": "1D", "time": ts,
                            "open": o or c, "high": h or c, "low": l or c, "close": c
                        })
            print(f"TGJU {sym}: {len(rows)} days")
            time.sleep(0.3)
        except Exception as e:
            print(f"TGJU {sym} Err: {e}")
    upsert_candles(all_rows)

if __name__ == "__main__":
    print("Starting historical backfill...")
    seed_gateio()
    seed_nobitex_irt()
    seed_tgju_daily()
    print("Done!")
