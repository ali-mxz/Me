import os
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()

# (پرچم, کد انگلیسی, نماد ارز, کلید در TGJU, کد ارز جهانی, نوع محاسبه)
ITEMS = [
    ("🇺🇸", "USD", "$", "price_dollar_rl", "USD", "one"),
    ("🇪🇺", "EUR", "€", "price_eur", "EUR", "to_usd"),
    ("🇬🇧", "GBP", "£", "price_gbp", "GBP", "to_usd"),
    ("🇨🇭", "CHF", "₣", "price_chf", "CHF", "per_usd"),
    ("🇦🇪", "AED", "د.إ", "price_aed", "AED", "per_usd"),
    ("🇹🇷", "TRY", "₺", "price_try", "TRY", "per_usd"),
    ("🇯🇵", "JPY", "¥", "price_jpy", "JPY", "per_usd"),
    ("🇨🇳", "CNY", "¥", "price_cny", "CNY", "per_usd"),
    ("🇷🇺", "RUB", "₽", "price_rub", "RUB", "per_usd"),
    ("🇰🇼", "KWD", "د.ك", "price_kwd", "KWD", "to_usd"),
    ("🇲🇾", "MYR", "RM", "price_myr", "MYR", "per_usd"),
    ("🇵🇰", "PKR", "₨", "price_pkr", "PKR", "per_usd"),
    ("🇦🇺", "AUD", "A$", "price_aud", "AUD", "to_usd"),
    ("🇳🇿", "NZD", "NZ$", "price_nzd", "NZD", "to_usd"),
    ("🇨🇦", "CAD", "C$", "price_cad", "CAD", "per_usd"),
    ("🇸🇬", "SGD", "S$", "price_sgd", "SGD", "per_usd"),
    ("🇳🇴", "NOK", "kr", "price_nok", "NOK", "per_usd"),
    ("🇸🇪", "SEK", "kr", "price_sek", "SEK", "per_usd"),
    ("🇩🇰", "DKK", "kr", "price_dkk", "DKK", "per_usd"),
    ("🪙", "EMAMI", "", "sekee", "XAU", "gold"),
    ("🪙", "BAHAR", "", "sekeb", "XAU", "gold"),
    ("🪙", "NIM", "", "nim", "XAU", "gold"),
    ("🪙", "ROB", "", "rob", "XAU", "gold"),
    ("🪙", "GERAMI", "", "gerami", "XAU", "gold"),
    ("🧈", "GOLD18", "", "geram18", "XAU", "gold"),
    ("🟨", "ABSHODEH", "", "mesghal", "XAU", "gold"),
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

    # قیمت دلار آزاد به تومان (TGJU قیمت‌ها را به ریال می‌دهد، پس تقسیم بر 10 می‌شود)
    usd_obj = tgju.get("price_dollar_rl", {})
    usd_toman = parse_num(usd_obj.get("p")) / 10.0
    if usd_toman <= 10000:
        usd_toman = fallback_usd

    for flag, code, sym, tgju_key, fx_code, mode in ITEMS:
        obj = tgju.get(tgju_key, {})
        # قیمت معاملاتی بازار ایران به تومان (با لحاظ حباب برای سکه‌ها)
        toman_val = parse_num(obj.get("p")) / 10.0

        # درصد تغییر ۲۴ ساعته از TGJU
        dp = parse_num(obj.get("dp"))
        dt = str(obj.get("dt", "")).lower()
        if dt == "low" and dp > 0:
            dp = -dp

        # اگر در TGJU آن ارز موجود نبود، از نرخ جهانی ضربدر دلار محاسبه کن
        if toman_val <= 0 and usd_toman > 0 and fx_code in fx_rates and fx_rates[fx_code] > 0:
            if mode == "per_usd":
                toman_val = usd_toman / float(fx_rates[fx_code])
            elif mode == "to_usd":
                toman_val = usd_toman * (1.0 / float(fx_rates[fx_code]))

        # محاسبه ریت نسبت به دلار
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

        # ساخت برچسب چپ (مثلاً GBP £ یا EMAMI)
        left_label = f"{code} {sym}" if sym else code
        g1 = pad_left(left_label)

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
        lines.append(f"{flag}{left_label}{g1}{rate_part}\u2006{pct}{dot}\u2006\u200eتومن{irt_sep}\u200e{irt_display}")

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
        # تاخیر ۱۵۰ ثانیه‌ای برای انتشار دقیقاً بین دو پست کریپتو (فاصله ۲:۳۰)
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
