import os
import json
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime
from db_helper import record_live_prices

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
MINI_APP_BASE = "https://t.me" + "/watchlizardbot/chart?startapp="

WATCHLIST = [
    {"symbol": "USDT", "type": "usdt", "tv": "CRYPTO:USDTUSD"},
    {"symbol": "BTC", "type": "crypto", "lookup": "BTC", "tv": "BINANCE:BTCUSDT"},
    {"symbol": "ETH", "type": "crypto", "lookup": "ETH", "tv": "BINANCE:ETHUSDT"},
    {"symbol": "XRP", "type": "crypto", "lookup": "XRP", "tv": "BINANCE:XRPUSDT"},
    {"symbol": "SOL", "type": "crypto", "lookup": "SOL", "tv": "BINANCE:SOLUSDT"},
    {"symbol": "PAXG", "type": "crypto", "lookup": "PAXG", "tv": "BINANCE:PAXGUSDT"},
    {"symbol": "SLVON", "type": "commodity", "tv": "TVC:SILVER"},
    {"symbol": "COPXON", "type": "commodity", "tv": "COMEX:HG1!"},
    {"symbol": "USOON", "type": "commodity", "tv": "TVC:USOIL"},
    {"symbol": "GRAM", "type": "crypto", "lookup": "TON", "tv": "OKX:TONUSDT"},
    {"symbol": "DOGE", "type": "crypto", "lookup": "DOGE", "tv": "BINANCE:DOGEUSDT"},
    {"symbol": "LINK", "type": "crypto", "lookup": "LINK", "tv": "BINANCE:LINKUSDT"},
    {"symbol": "XMR", "type": "crypto", "lookup": "XMR", "tv": "KRAKEN:XMRUSD"},
    {"symbol": "BNB", "type": "crypto", "lookup": "BNB", "tv": "BINANCE:BNBUSDT"},
    {"symbol": "TRX", "type": "crypto", "lookup": "TRX", "tv": "BINANCE:TRXUSDT"},
    {"symbol": "ADA", "type": "crypto", "lookup": "ADA", "tv": "BINANCE:ADAUSDT"},
    {"symbol": "ZEC", "type": "crypto", "lookup": "ZEC", "tv": "BINANCE:ZECUSDT"},
    {"symbol": "SUI", "type": "crypto", "lookup": "SUI", "tv": "BINANCE:SUIUSDT"},
    {"symbol": "LTC", "type": "crypto", "lookup": "LTC", "tv": "BINANCE:LTCUSDT"},
    {"symbol": "NOT", "type": "crypto", "lookup": "NOT", "tv": "BINANCE:NOTUSDT"},
]

def to_arabic(s):
    return s.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))

def to_persian(s):
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def to_subscript(s):
    return s.translate(str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋"))

def fetch_json(host, path):
    scheme = "https" + "://"
    req = urllib.request.Request(
        scheme + host + path,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def get_usdt_irt():
    try:
        d = fetch_json("api.nobitex" + ".ir", "/market/stats?srcCurrency=usdt&dstCurrency=rls")
        p = float(d["stats"]["usdt-rls"]["latest"]) / 10.0
        if p > 10000:
            return p
    except Exception:
        pass
    try:
        d = fetch_json("api.wallex" + ".ir", "/v1/markets")
        p = float(d["result"]["symbols"]["USDTTMN"]["stats"]["lastPrice"])
        if p > 10000:
            return p
    except Exception:
        pass
    return 0.0

def get_cryptos():
    prices = {}
    try:
        for item in fetch_json("api.gateio" + ".ws", "/api/v4/spot/tickers"):
            pair = item.get("currency_pair", "")
            if pair.endswith("_USDT"):
                last = float(item.get("last", 0))
                if last > 0:
                    prices[pair[:-5]] = {"price": last, "chg": float(item.get("change_percentage", 0))}
    except Exception:
        pass
    for sym, kpair in {"XMR": "XXMRZUSD", "TON": "TONUSD", "USDT": "USDTZUSD"}.items():
        if sym not in prices:
            try:
                d = fetch_json("api.kraken" + ".com", "/0/public/Ticker?pair=" + kpair)
                for _, info in d.get("result", {}).items():
                    c_list = info.get("c", [])
                    o_val = float(info.get("o", 0))
                    for c_str in c_list:
                        last = float(c_str)
                        if last > 0:
                            chg = ((last - o_val) / o_val * 100.0) if o_val > 0 else 0.0
                            prices[sym] = {"price": last, "chg": chg}
                        break
            except Exception:
                pass
    return prices

def get_commodities():
    comm = {}
    try:
        xag = fetch_json("api.gold-api" + ".com", "/price/XAG")
        if xag.get("price"):
            comm["SLVON"] = {"price": float(xag["price"]), "chg": 0.0}
    except Exception:
        pass
    for sym, tk in {"COPXON": "HG=F", "USOON": "CL=F"}.items():
        try:
            d = fetch_json("query2.finance.yahoo" + ".com", "/v8/finance/chart/" + tk + "?interval=1d&range=2d")
            for it in d.get("chart", {}).get("result", []):
                meta = it.get("meta", {})
                p = float(meta.get("regularMarketPrice", 0))
                prev = float(meta.get("chartPreviousClose", 0))
                if p > 0:
                    comm[sym] = {"price": p, "chg": ((p - prev) / prev * 100.0) if prev > 0 else 0.0}
                    break
        except Exception:
            pass
    return comm
