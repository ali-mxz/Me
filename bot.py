import os
import json
import time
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
    {"symbol": "AVAX", "type": "crypto", "lookup": "AVAX", "tv": "BINANCE:AVAXUSDT"},
    {"symbol": "SHIB", "type": "crypto", "lookup": "SHIB", "tv": "BINANCE:SHIBUSDT"},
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
    sep = "&" if "?" in path else "?"
    full_url = f"{scheme}{host}{path}{sep}_t={int(time.time() * 1000)}"
    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def get_usdt_irt():
    rates = []
    try:
        d = fetch_json("api.wallex" + ".ir", "/v1/markets")
        p = float(d["result"]["symbols"]["USDTTMN"]["stats"]["lastPrice"])
        if p > 10000:
            rates.append(p)
    except Exception:
        pass
    try:
        d = fetch_json("api.bitpin" + ".ir", "/v1/mkt/markets/")
        for item in d.get("results", []):
            if item.get("code") == "USDT_IRT":
                p = float(item.get("price", 0))
                if p > 10000:
                    rates.append(p)
                break
    except Exception:
        pass
    try:
        d = fetch_json("call5.tgju" + ".org", "/ajax.json")
        raw = str(d.get("current", {}).get("crypto-tether-irr", {}).get("p", "")).replace(",", "").strip()
        if raw and float(raw) > 100000:
            rates.append(float(raw) / 10.0)
    except Exception:
        pass
    if not rates:
        return 0.0
    rates.sort()
    mid = len(rates) // 2
    return rates[mid] if len(rates) % 2 == 1 else (rates[mid - 1] + rates[mid]) / 2.0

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
    for sym, tickers in {
        "SLVON": ["SLV", "SI=F"],
        "COPXON": ["HG=F", "CPER"],
        "USOON": ["CL=F", "USO"]
    }.items():
        for tk in tickers:
            try:
                d = fetch_json("query2.finance.yahoo" + ".com", "/v8/finance/chart/" + tk + "?interval=1d&range=2d")
                for it in d.get("chart", {}).get("result", []):
                    meta = it.get("meta", {})
                    p = float(meta.get("regularMarketPrice", 0))
                    prev = float(meta.get("chartPreviousClose", 0))
                    if p > 0:
                        comm[sym] = {"price": p, "chg": ((p - prev) / prev * 100.0) if prev > 0 else 0.0}
                        break
                if sym in comm:
                    break
            except Exception:
                pass
    if "SLVON" not in comm:
        try:
            d = fetch_json("call5.tgju" + ".org", "/ajax.json")
            ag = d.get("current", {}).get("silver", {})
            p = float(str(ag.get("p", "0")).replace(",", ""))
            dp = float(str(ag.get("dp", "0")).replace(",", ""))
            if str(ag.get("dt", "")).lower() == "low" and dp > 0:
                dp = -dp
            if p > 0:
                comm["SLVON"] = {"price": p, "chg": dp}
        except Exception:
            pass
    return comm
def fmt_num(v, is_usdt=False):
    if v <= 0:
        return "—"
    if is_usdt:
        return f"{v:,.4f}"
    if v >= 1000:
        return f"{v:,.0f}"
    if v >= 10:
        return f"{v:,.2f}"
    if v >= 1:
        return f"{v:,.3f}"
    if v >= 0.01:
        return f"{v:,.5f}"
    if v >= 0.0001:
        return f"{v:,.7f}"
    return f"{v:,.8f}"

def pad_compact(sym):
    w_s = sum(0.5 if c in "I1" else (1.05 if c in "WMGO" else 0.85) for c in sym)
    g1 = "\u2006" * max(1, round((5.0 - w_s) * 2))
    g2 = "\u2006" * 2
    return g1, g2

def build_post(usdt_irt, cryptos, comms):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]
    tracker = []
    for it in WATCHLIST:
        sym, tp = it["symbol"], it["type"]
        safe_tv = it["tv"].replace(":", "_").replace("!", "")
        app_url = f"{MINI_APP_BASE}{safe_tv}"
        link = f'<a href="{app_url}">{sym}</a>'

        usd, chg = 0.0, None
        if tp == "usdt":
            if "USDT" in cryptos:
                usd = cryptos["USDT"]["price"]
                chg = cryptos["USDT"]["chg"]
            else:
                usd = 1.0
        elif tp == "crypto" and it["lookup"] in cryptos:
            usd, chg = cryptos[it["lookup"]]["price"], cryptos[it["lookup"]]["chg"]
        elif tp == "commodity" and sym in comms:
            usd, chg = comms[sym]["price"], comms[sym]["chg"]

        irt_val = usd * usdt_irt if (usd > 0 and usdt_irt > 0) else 0
        if irt_val > 0:
            raw_irt = f"{irt_val:,.0f}" if irt_val >= 10 else f"{irt_val:,.2f}"
            irt_display = f"<code>{raw_irt}</code>" if tp == "usdt" else to_persian(raw_irt)
        else:
            irt_display = "—"

        num_str = fmt_num(usd, is_usdt=(tp == "usdt"))
        if chg is not None:
            dot = "🟢" if chg >= 0 else "🔴"
            pct = to_subscript(f"{'+' if chg > 0 else ''}{chg:.1f}")
            if tp != "usdt":
                tracker.append({"sym": sym, "chg": chg})
        else:
            dot, pct = "⚪️", to_subscript("0.0")

        g1, g2 = pad_compact(sym)
        if irt_val >= 10_000_000_000:
            g1 = ""
            g2_use = ""
            pre_toman = ""
            irt_sep = "\u200a"
        elif irt_val >= 1_000_000_000:
            g1 = "\u200a"
            g2_use = "\u200a"
            pre_toman = ""
            irt_sep = "\u200a"
        elif irt_val >= 100_000_000:
            g2_use = g2
            pre_toman = "\u2006"
            irt_sep = "\u200a"
        else:
            g2_use = g2
            pre_toman = "\u2006"
            irt_sep = "\u2009"

        if num_str == "—":
            usd_part = "—"
        elif tp == "usdt":
            usd_part = f"${num_str}"
        else:
            usd_part = f"$<code>{num_str}</code>"

        lines.append(f"▸{link}{g1}{usd_part}{g2_use}{dot}{pct}{pre_toman}\u200eتومن{irt_sep}\u200e{irt_display}")

    if len(tracker) >= 2:
        hi = max(tracker, key=lambda x: x["chg"])
        lo = min(tracker, key=lambda x: x["chg"])
        lines.append("")
        lines.append(f"<blockquote>📊 24h: 🚀 {hi['sym']} {hi['chg']:+.1f}% | 🔻 {lo['sym']} {lo['chg']:+.1f}%</blockquote>")
    return "\n".join(lines)

def tg_call(method, payload):
    url = "https" + "://api.telegram" + ".org/bot" + BOT_TOKEN + "/" + method
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"TG Error: {e}")
        return None

if __name__ == "__main__":
    if BOT_TOKEN and CHANNEL_ID:
        u = get_usdt_irt()
        c = get_cryptos()
        cm = get_commodities()

        live_map = {}
        if u > 0:
            live_map["USDT_IRT"] = u
        for it in WATCHLIST:
            sym, tp = it["symbol"], it["type"]
            if tp == "crypto" and it["lookup"] in c:
                live_map[sym] = c[it["lookup"]]["price"]
            elif tp == "commodity" and sym in cm:
                live_map[sym] = cm[sym]["price"]
        record_live_prices(live_map)

        post_text = build_post(u, c, cm)
        tg_call("sendMessage", {
            "chat_id": CHANNEL_ID,
            "text": post_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        })
