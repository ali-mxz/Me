import os
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
MINI_APP_BASE = "https://t.me" + "/watchlizardbot/chart?startapp="

# (پرچم, کد انگلیسی, نماد تک‌کاراکتری, کلید در TGJU, کد ارز جهانی, نوع محاسبه, نماد چارت)
ITEMS = [
    ("🇺🇸", "USD", "$", "price_dollar_rl", "USD", "one", "FX_IDC_USDIRR"),
    ("🇪🇺", "EUR", "€", "price_eur", "EUR", "to_usd", "FX_IDC_EURUSD"),
    ("🇬🇧", "GBP", "£", "price_gbp", "GBP", "to_usd", "FX_IDC_GBPUSD"),
    ("🇨🇭", "CHF", "₣", "price_chf", "CHF", "per_usd", "FX_IDC_USDCHF"),
    ("🇦🇪", "AED", "", "price_aed", "AED", "per_usd", "FX_IDC_USDAED"),
    ("🇹🇷", "TRY", "₺", "price_try", "TRY", "per_usd", "FX_IDC_USDTRY"),
    ("🇯🇵", "JPY", "¥", "price_jpy", "JPY", "per_usd", "FX_IDC_USDJPY"),
    ("🇨🇳", "CNY", "¥", "price_cny", "CNY", "per_usd", "FX_IDC_USDCNY"),
    ("🇷🇺", "RUB", "₽", "price_rub", "RUB", "per_usd", "FX_IDC_USDRUB"),
    ("🇰🇼", "KWD", "", "price_kwd", "KWD", "to_usd", "FX_IDC_KWDUSD"),
    ("🇲🇾", "MYR", "", "price_myr", "MYR", "per_usd", "FX_IDC_USDMYR"),
    ("🇵🇰", "PKR", "₨", "price_pkr", "PKR", "per_usd", "FX_IDC_USDPKR"),
    ("🇦🇺", "AUD", "", "price_aud", "AUD", "to_usd", "FX_IDC_AUDUSD"),
    ("🇳🇿", "NZD", "", "price_nzd", "NZD", "to_usd", "FX_IDC_NZDUSD"),
    ("🇨🇦", "CAD", "", "price_cad", "CAD", "per_usd", "FX_IDC_USDCAD"),
    ("🇸🇬", "SGD", "", "price_sgd", "SGD", "per_usd", "FX_IDC_USDSGD"),
    ("🇳🇴", "NOK", "", "price_nok", "NOK", "per_usd", "FX_IDC_USDNOK"),
    ("🇸🇪", "SEK", "", "price_sek", "SEK", "per_usd", "FX_IDC_USDSEK"),
    ("🇩🇰", "DKK", "", "price_dkk", "DKK", "per_usd", "FX_IDC_USDDKK"),
    ("🪙", "EMAMI", "", "sekee", "XAU", "gold", "TVC_GOLD"),
    ("🪙", "BAHAR", "", "sekeb", "XAU", "gold", "TVC_GOLD"),
    ("🪙", "NIM", "", "nim", "XAU", "gold", "TVC_GOLD"),
    ("🪙", "ROB", "", "rob", "XAU", "gold", "TVC_GOLD"),
    ("🪙", "GERAMI", "", "gerami", "XAU", "gold", "TVC_GOLD"),
    ("🧈", "GOLD18", "", "geram18", "XAU", "gold", "TVC_GOLD"),
    ("🟨", "ABSHODEH", "", "mesghal", "XAU", "gold", "TVC_GOLD"),
]

def to_arabic(s):
    return s.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))

def to_persian(s):
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def to_subscript(s):
    return s.translate(str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋"))

def fetch_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def get_tgju_data():
    try:
        d = fetch_json("https://call5.tgju" + ".org/ajax.json")
        return d.get("current", {})
    except Exception as e:
        print(f"TGJU Err: {e}")
        return {}

def get_fallback_usd():
    try:
        d = fetch_json("https://api.nobitex" + ".ir/market/stats?srcCurrency=usdt&dstCurrency=rls")
        p = float(d["stats"]["usdt-rls"]["latest"]) / 10.0
        if p > 10000:
            return p
    except Exception:
        pass
    return 0.0

def get_fx_rates():
    try:
        d = fetch_json("https://open.er-api" + ".com/v6/latest/USD")
        return d.get("rates", {})
    except Exception:
        return {}

def parse_num(s):
    if not s:
        return 0.0
    try:
        return float(str(s).replace(",", "").strip())
    except Exception:
        return 0.0

def fmt_rate(val, mode):
    if val <= 0:
        return "—"
    if mode == "one":
        return "1.00"
    if mode in ("to_usd", "gold"):
        if val >= 100:
            return f"{val:,.0f}"
        if val >= 10:
            return f"{val:,.1f}"
        return f"{val:,.2f}"
    if val >= 100:
        return f"{val:,.0f}"
    if val >= 10:
        return f"{val:,.1f}"
    return f"{val:,.2f}"

def pad_left(label):
    w = sum(0.5 if c in "I1()." else (1.05 if c in "WMGO" else 0.85) for c in label)
    return "\u2006" * max(1, round((9.5 - w) * 2))

def build_post(tgju, fx_rates, fallback_usd):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]

    usd_obj = tgju.get("price_dollar_rl", {})
    usd_toman = parse_num(usd_obj.get("p")) / 10.0
    if usd_toman <= 10000:
        usd_toman = fallback_usd

    for flag, code, sym, tgju_key, fx_code, mode, tv_param in ITEMS:
        obj = tgju.get(tgju_key, {})
        toman_val = parse_num(obj.get("p")) / 10.0

        dp = parse_num(obj.get("dp"))
        dt = str(obj.get("dt", "")).lower()
        if dt == "low" and dp > 0:
            dp = -dp

        if toman_val <= 0 and usd_toman > 0 and fx_code in fx_rates and fx_rates[fx_code] > 0:
            if mode == "per_usd":
                toman_val = usd_toman / float(fx_rates[fx_code])
            elif mode == "to_usd":
                toman_val = usd_toman * (1.0 / float(fx_rates[fx_code]))

        rate_val = 0.0
        if mode == "one":
            rate_val = 1.0
        elif mode == "per_usd":
            if fx_code in fx_rates and fx_rates[fx_code] > 0:
                rate_val = float(fx_rates[fx_code])
            elif toman_val > 0 and usd_toman > 0:
                rate_val = usd_toman / toman_val
        elif mode in ("to_usd", "gold"):
            if toman_val > 0 and usd_toman > 0:
                rate_val = toman_val / usd_toman
            elif mode == "to_usd" and fx_code in fx_rates and fx_rates[fx_code] > 0:
                rate_val = 1.0 / float(fx_rates[fx_code])

        # ساخت برچسب چپ فقط با نمادهای تک‌کاراکتری و لینک کردن به چارت مینی‌اپ
        left_label = f"{code} {sym}" if sym else code
        g1 = pad_left(left_label)
        app_url = f"{MINI_APP_BASE}{tv_param}"
        linked_label = f'<a href="{app_url}">{left_label}</a>'

        rate_num = fmt_rate(rate_val, mode)
        if rate_num == "—":
            rate_part = "—"
        elif mode in ("to_usd", "gold", "one"):
            rate_part = f"$<code>{rate_num}</code>"
        else:
            rate_part = f"<code>{rate_num}</code>"

        if dp > 0:
            dot, pct = "🟢", to_subscript(f"+{dp:.1f}")
        elif dp < 0:
            dot, pct = "🔴", to_subscript(f"{dp:.1f}")
        else:
            dot, pct = "⚪️", to_subscript("0.0")

        if toman_val > 0:
            raw_irt = f"{toman_val:,.0f}"
            irt_display = f"<code>{raw_irt}</code>" if code == "USD" else to_persian(raw_irt)
        else:
            irt_display = "—"

        irt_sep = "\u200a" if toman_val >= 100_000_000 else "\u2009"
        lines.append(f"{flag}{linked_label}{g1}{rate_part}\u2006{pct}{dot}\u2006\u200eتومن{irt_sep}\u200e{irt_display}")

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
        time.sleep(150)
        tgju_data = get_tgju_data()
        fx_data = get_fx_rates()
        fb_usd = get_fallback_usd()
        post_text = build_post(tgju_data, fx_data, fb_usd)
        tg_call("sendMessage", {
            "chat_id": CHANNEL_ID,
            "text": post_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        })
