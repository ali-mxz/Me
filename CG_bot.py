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

def fetch_json(url, headers=None):
    hdrs = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))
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

def get_last_nonzero_closes():
    closes = {}
    if not SUPABASE_URL or not SUPABASE_KEY:
        return closes
    base = SUPABASE_URL[:-8] if SUPABASE_URL.endswith("/rest/v1") else SUPABASE_URL
    try:
        url = f"{base}/rest/v1/candles?timeframe=eq.1D&order=time.desc&limit=500&select=symbol,open,close"
        rows = fetch_json(url, {"apikey": SUPABASE_KEY})
        latest = {}
        for r in rows:
            s = r.get("symbol")
            c = float(r.get("close") or 0)
            o = float(r.get("open") or 0)
            if not s or c <= 0:
                continue
            if s not in latest:
                latest[s] = c
                if o > 0 and abs(c - o) > 0.0001:
                    closes[s] = o
            elif s not in closes and abs(c - latest[s]) > 0.0001:
                closes[s] = c
    except Exception:
        pass
    return closes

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
def build_post(tgju, fx_rates, prev_closes):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]

    candidates = []
    eur_toman = parse_num(tgju.get("price_eur", {}).get("p")) / 10.0
    gbp_toman = parse_num(tgju.get("price_gbp", {}).get("p")) / 10.0
    eur_fx = float(fx_rates.get("EUR", 0))
    gbp_fx = float(fx_rates.get("GBP", 0))

    if eur_toman > 10000 and eur_fx > 0:
        candidates.append(eur_toman * eur_fx)
    if gbp_toman > 10000 and gbp_fx > 0:
        candidates.append(gbp_toman * gbp_fx)

    aed_dt = parse_num(tgju.get("price_aed_dt", {}).get("p")) / 10.0
    if aed_dt > 1000:
        candidates.append(aed_dt * 3.6725)

    harat_usd = parse_num(tgju.get("price_dollar_harat", {}).get("p")) / 10.0
    if harat_usd > 10000:
        candidates.append(harat_usd)

    tehran_usd = parse_num((tgju.get("price_dollar_dt") or tgju.get("price_dollar_rl") or {}).get("p")) / 10.0
    if tehran_usd > 10000:
        candidates.append(tehran_usd)

    if candidates:
        candidates.sort()
        mid = len(candidates) // 2
        usd_toman = candidates[mid] if len(candidates) % 2 == 1 else (candidates[mid - 1] + candidates[mid]) / 2.0
    else:
        usd_toman = 0.0

    saved_prices = {}
    for flag, code, sym, key1, key2, div_factor, fx_code, item_type, db_sym in ITEMS:
        obj = tgju.get(key1) if parse_num(tgju.get(key1, {}).get("p")) > 0 else tgju.get(key2, {})
        toman_val = (parse_num(obj.get("p")) / 10.0) / div_factor

        if item_type == "usd":
            toman_val = usd_toman

        fx_per_usd = float(fx_rates[fx_code]) if (fx_code in fx_rates and fx_rates[fx_code] > 0) else 0.0
        if toman_val <= 0 and usd_toman > 0 and fx_per_usd > 0:
            toman_val = usd_toman / fx_per_usd

        if code == "AED" and usd_toman > 0:
            aed_market = usd_toman / 3.635
            if toman_val < aed_market:
                toman_val = aed_market

        if toman_val > 0:
            saved_prices[db_sym] = toman_val

        dp = parse_num(obj.get("dp"))
        dt = str(obj.get("dt", "")).lower()
        if dt == "low" and dp > 0:
            dp = -dp

        if abs(dp) < 0.01 and toman_val > 0 and db_sym in prev_closes and prev_closes[db_sym] > 0:
            dp = ((toman_val - prev_closes[db_sym]) / prev_closes[db_sym]) * 100.0

        usd_val = 0.0
        if item_type == "fx":
            if fx_per_usd > 0:
                usd_val = 1.0 / fx_per_usd
            elif toman_val > 0 and usd_toman > 0:
                usd_val = toman_val / usd_toman
        elif item_type == "gold":
            if toman_val > 0 and usd_toman > 0:
                usd_val = toman_val / usd_toman

        left_label = f"{code} {sym}" if sym else code
        g1 = "\u2009" if code == "Gold18" else pad_left(left_label)
        app_url = f"{MINI_APP_BASE}{db_sym}"
        linked_label = f'<a href="{app_url}">{left_label}</a>'

        if item_type == "usd":
            rate_part = "\u2002\u2002\u2002\u2002\u2002"
        else:
            rate_num = fmt_usd_val(usd_val)
            rate_part = f"$<code>{rate_num}</code>" if rate_num != "—" else "—"

        if dp >= 0.01:
            dot, pct = "🟢", to_subscript(f"+{dp:.1f}")
        elif dp <= -0.01:
            dot, pct = "🔴", to_subscript(f"{dp:.1f}")
        else:
            dot, pct = "⚪️", to_subscript("0.0")

        if toman_val > 0:
            raw_irt = f"{toman_val:,.0f}" if toman_val >= 10 else f"{toman_val:,.2f}"
            irt_display = f"<code>{raw_irt}</code>"
        else:
            irt_display = "—"

        is_long = (toman_val >= 10_000_000)
        irt_sep = "\u200a" if is_long else "\u2009"
        pre_toman = "\u200a" if is_long else "\u2006"
        gap_mid = "\u2002\u200a" if code == "Gold18" else ("\u2002\u2006" if is_long else "\u2002\u2002")

        lines.append(f"{flag}{linked_label}{g1}{rate_part}{gap_mid}{dot}{pct}{pre_toman}\u200eتومن{irt_sep}\u200e{irt_display}")

    return "\n".join(lines), saved_prices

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
        time.sleep(150)
        tgju_data = get_tgju_data()
        fx_data = get_fx_rates()
        prev_closes = get_last_nonzero_closes()
        post_text, saved_prices = build_post(tgju_data, fx_data, prev_closes)
        record_live_prices(saved_prices)
        tg_call("sendMessage", {
            "chat_id": CHANNEL_ID,
            "text": post_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        })
