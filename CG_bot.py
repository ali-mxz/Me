import os
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime
from db_helper import record_live_prices

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
MINI_APP_BASE = "https://t.me" + "/watchlizardbot/chart?startapp="

ITEMS = [
    ("🇺🇸", "USD", "$", "price_dollar_dt", "price_dollar_rl", 1.0, "USD", "usd", "USD"),
    ("🇪🇺", "EUR", "€", "price_eur", "price_eur", 1.0, "EUR", "fx", "EUR"),
    ("🇬🇧", "GBP", "£", "price_gbp", "price_gbp", 1.0, "GBP", "fx", "GBP"),
    ("🇨🇭", "CHF", "₣", "price_chf", "price_chf", 1.0, "CHF", "fx", "CHF"),
    ("🇹🇷", "TRY", "₺", "price_try", "price_try", 1.0, "TRY", "fx", "TRY"),
    ("🇯🇵", "JPY", "¥", "price_jpy", "price_jpy", 100.0, "JPY", "fx", "JPY"),
    ("🇹🇭", "THB", "฿", "price_thb", "price_thb", 1.0, "THB", "fx", "THB"),
    ("🇷🇺", "RUB", "₽", "price_rub", "price_rub", 1.0, "RUB", "fx", "RUB"),
    ("🇨🇳", "CNY", "", "price_cny", "price_cny", 1.0, "CNY", "fx", "CNY"),
    ("🇦🇪", "AED", "", "price_aed_dt", "price_aed", 1.0, "AED", "fx", "AED"),
    ("🇸🇬", "SGD", "", "price_sgd", "price_sgd", 1.0, "SGD", "fx", "SGD"),
    ("🇨🇦", "CAD", "", "price_cad", "price_cad", 1.0, "CAD", "fx", "CAD"),
    ("🇦🇺", "AUD", "", "price_aud", "price_aud", 1.0, "AUD", "fx", "AUD"),
    ("🇳🇿", "NZD", "", "price_nzd", "price_nzd", 1.0, "NZD", "fx", "NZD"),
    ("🇰🇼", "KWD", "", "price_kwd", "price_kwd", 1.0, "KWD", "fx", "KWD"),
    ("🇲🇾", "MYR", "", "price_myr", "price_myr", 1.0, "MYR", "fx", "MYR"),
    ("🇩🇰", "DKK", "", "price_dkk", "price_dkk", 1.0, "DKK", "fx", "DKK"),
    ("🇸🇪", "SEK", "", "price_sek", "price_sek", 1.0, "SEK", "fx", "SEK"),
    ("🇳🇴", "NOK", "", "price_nok", "price_nok", 1.0, "NOK", "fx", "NOK"),
    ("🇮🇶", "IQD", "", "price_iqd", "price_iqd", 1.0, "IQD", "fx", "IQD"),
    ("🟡", "Emami", "", "sekee", "sekee", 1.0, "XAU", "gold", "Emami"),
    ("🟡", "Bahar", "", "sekeb", "sekeb", 1.0, "XAU", "gold", "Bahar"),
    ("🟡", "Half", "", "nim", "nim", 1.0, "XAU", "gold", "Half"),
    ("🟡", "Qtr", "", "rob", "rob", 1.0, "XAU", "gold", "Qtr"),
    ("🟨", "Mithqal", "", "mesghal", "mesghal", 1.0, "XAU", "gold", "Mithqal"),
    ("🧈", "Gold18", "", "geram18", "geram18", 1.0, "XAU", "gold", "Gold18"),
]

def to_arabic(s):
    return s.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))

def to_subscript(s):
    return s.translate(str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋"))

def fetch_json(url, headers=None, method="GET", body=None):
    sep = "&" if "?" in url else "?"
    full_url = f"{url}{sep}_t={int(time.time() * 1000)}"
    hdrs = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Cache-Control": "no-cache"}
    if headers:
        hdrs.update(headers)
    data_bytes = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(full_url, data=data_bytes, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=20) as r:
        txt = r.read().decode("utf-8")
        return json.loads(txt) if txt.strip() else {}

def get_live_usdt_toman():
    rates = []
    try:
        w = fetch_json("https://api.wallex" + ".ir/v1/markets")
        p = float(w["result"]["symbols"]["USDTTMN"]["stats"]["lastPrice"])
        if p > 10000:
            rates.append(p)
    except Exception:
        pass
    try:
        b = fetch_json("https://api.bitpin" + ".ir/v1/mkt/markets/")
        for it in b.get("results", []):
            if it.get("code") == "USDT_IRT":
                p = float(it.get("price", 0))
                if p > 10000:
                    rates.append(p)
                break
    except Exception:
        pass
    try:
        d = fetch_json("https://call5.tgju" + ".org/ajax.json")
        raw = str(d.get("current", {}).get("crypto-tether-irr", {}).get("p", "")).replace(",", "").strip()
        if raw and float(raw) > 100000:
            rates.append(float(raw) / 10.0)
    except Exception:
        pass
    if not rates:
        return 0.0
    rates.sort()
    return rates[len(rates) // 2]

def get_tgju_data():
    try:
        d = fetch_json("https://call5.tgju" + ".org/ajax.json")
        return d.get("current", {})
    except Exception:
        return {}

def get_fx_rates():
    try:
        d = fetch_json("https://open.er-api" + ".com/v6/latest/USD")
        return d.get("rates", {})
    except Exception:
        return {}
        def sync_night_state(day_usd, live_usdt, is_board_closed):
    if not SUPABASE_URL or not SUPABASE_KEY or live_usdt <= 0:
        return day_usd, 0.0
    base = SUPABASE_URL[:-8] if SUPABASE_URL.endswith("/rest/v1") else SUPABASE_URL
    headers = {"apikey": SUPABASE_KEY, "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates"}
    ref_close = 0.0
    ratio = 0.0
    try:
        q = f"{base}/rest/v1/candles?symbol=eq.NIGHT_STATE&timeframe=eq.1D&limit=1"
        rows = fetch_json(q, {"apikey": SUPABASE_KEY})
        if isinstance(rows, list) and rows:
            ratio = float(rows[0].get("open") or 0)
            ref_close = float(rows[0].get("close") or 0)
    except Exception:
        pass

    if not is_board_closed and day_usd > 10000:
        new_ratio = day_usd / live_usdt
        try:
            payload = [{"symbol": "NIGHT_STATE", "timeframe": "1D", "time": 1700000000, "open": new_ratio, "high": day_usd, "low": live_usdt, "close": day_usd}]
            fetch_json(f"{base}/rest/v1/candles?on_conflict=symbol,timeframe,time", headers, "POST", payload)
        except Exception:
            pass
        return day_usd, 0.0

    if ratio <= 0.5 or ratio >= 1.2:
        ratio = (day_usd / live_usdt) if day_usd > 10000 else 0.975
        ref_close = day_usd if day_usd > 10000 else (live_usdt * ratio)
        try:
            payload = [{"symbol": "NIGHT_STATE", "timeframe": "1D", "time": 1700000000, "open": ratio, "high": ref_close, "low": live_usdt, "close": ref_close}]
            fetch_json(f"{base}/rest/v1/candles?on_conflict=symbol,timeframe,time", headers, "POST", payload)
        except Exception:
            pass

    night_usd = live_usdt * ratio
    night_chg = ((night_usd - ref_close) / ref_close * 100.0) if ref_close > 0 else 0.0
    return night_usd, night_chg

def parse_num(s):
    if not s:
        return 0.0
    try:
        return float(str(s).replace(",", "").strip())
    except Exception:
        return 0.0

def fmt_usd_val(val):
    if val <= 0:
        return "—"
    if val >= 100:
        return f"{val:,.0f}"
    if val >= 0.1:
        return f"{val:,.2f}"
    if val >= 0.01:
        return f"{val:,.3f}"
    return f"{val:,.4f}"

def pad_left(label):
    w = sum(0.5 if c in "I1().l" else (1.05 if c in "WMGO" else 0.85) for c in label)
    return "\u2006" * max(1, round((6.8 - w) * 2))

def build_post(tgju, fx_rates, live_usdt):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]

    usd_obj = tgju.get("price_dollar_dt") if parse_num(tgju.get("price_dollar_dt", {}).get("p")) > 0 else tgju.get("price_dollar_rl", {})
    raw_day_usd = parse_num(usd_obj.get("p")) / 10.0
    raw_day_dp = parse_num(usd_obj.get("dp"))
    is_board_closed = (abs(raw_day_dp) < 0.05)

    active_usd, night_usd_chg = sync_night_state(raw_day_usd, live_usdt, is_board_closed)

    ons_dp = parse_num(tgju.get("ons", {}).get("dp"))
    if str(tgju.get("ons", {}).get("dt", "")).lower() == "low" and ons_dp > 0:
        ons_dp = -ons_dp

    saved_prices = {}
    for flag, code, sym, key1, key2, div_factor, fx_code, item_type, db_sym in ITEMS:
        obj = tgju.get(key1) if parse_num(tgju.get(key1, {}).get("p")) > 0 else tgju.get(key2, {})
        board_toman = (parse_num(obj.get("p")) / 10.0) / div_factor
        dp = parse_num(obj.get("dp"))
        if str(obj.get("dt", "")).lower() == "low" and dp > 0:
            dp = -dp

        fx_per_usd = float(fx_rates[fx_code]) if (fx_code in fx_rates and fx_rates[fx_code] > 0) else 0.0
        if item_type == "usd":
            toman_val = active_usd
            if is_board_closed and abs(night_usd_chg) >= 0.05:
                dp = night_usd_chg
        elif item_type == "fx":
            if is_board_closed and active_usd > 0 and fx_per_usd > 0:
                toman_val = active_usd / fx_per_usd
                if abs(night_usd_chg) >= 0.05:
                    dp = night_usd_chg
            else:
                toman_val = board_toman if board_toman > 0 else (active_usd / fx_per_usd if fx_per_usd > 0 else 0.0)
        else:
            toman_val = board_toman
            if abs(dp) < 0.05 and abs(ons_dp) >= 0.05:
                dp = ons_dp

        if toman_val > 0:
            saved_prices[db_sym] = toman_val

        usd_val = (1.0 / fx_per_usd) if (item_type == "fx" and fx_per_usd > 0) else (toman_val / active_usd if (item_type == "gold" and active_usd > 0) else 0.0)
        left_label = f"{code} {sym}" if sym else code
        g1 = "\u2009" if code == "Gold18" else pad_left(left_label)
        linked_label = f'<a href="{MINI_APP_BASE}{db_sym}">{left_label}</a>'
        rate_part = "\u2002\u2002\u2002\u2002\u2002" if item_type == "usd" else (f"$<code>{fmt_usd_val(usd_val)}</code>" if usd_val > 0 else "—")

        if dp >= 0.05:
            dot, pct = "🟢", to_subscript(f"+{dp:.1f}")
        elif dp <= -0.05:
            dot, pct = "🔴", to_subscript(f"{dp:.1f}")
        else:
            dot, pct = "⚪️", to_subscript("0.0")

        irt_display = f"<code>{toman_val:,.0f}</code>" if toman_val >= 10 else (f"<code>{toman_val:,.2f}</code>" if toman_val > 0 else "—")
        is_long = (toman_val >= 10_000_000)
        gap_mid = "\u2002\u200a" if code == "Gold18" else ("\u2002\u2006" if is_long else "\u2002\u2002")
        pre_toman = "\u200a" if is_long else "\u2006"
        irt_sep = "\u200a" if is_long else "\u2009"
        ltr_mark = "\u200e"
        lines.append(f"{flag}{linked_label}{g1}{rate_part}{gap_mid}{dot}{pct}{pre_toman}{ltr_mark}تومن{irt_sep}{ltr_mark}{irt_display}")

    return "\n".join(lines), saved_prices

if __name__ == "__main__":
    if BOT_TOKEN and CHANNEL_ID:
        time.sleep(150)
        tgju_data = get_tgju_data()
        fx_data = get_fx_rates()
        live_usdt = get_live_usdt_toman()
        post_text, saved_prices = build_post(tgju_data, fx_data, live_usdt)
        record_live_prices(saved_prices)
        url = "https" + "://api.telegram" + ".org/bot" + BOT_TOKEN + "/sendMessage"
        req = urllib.request.Request(url, data=json.dumps({"chat_id": CHANNEL_ID, "text": post_text, "parse_mode": "HTML", "disable_web_page_preview": True}).encode("utf-8"), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=15).read()
