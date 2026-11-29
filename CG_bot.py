import os
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
MINI_APP_BASE = "https://t.me" + "/watchlizardbot/chart?startapp="

# (آیکون, کد نمایشی, نماد تک‌کاراکتری, کلید اصلی TGJU, کلید پشتیبان TGJU, ضریب تقسیم, کد ارز جهانی, نوع محاسبه, نماد چارت)
ITEMS = [
    ("🇺🇸", "USD", "$", "price_dollar_dt", "price_dollar_rl", 1.0, "USD", "one", "FX_IDC_USDIRR"),
    ("🇪🇺", "EUR", "€", "price_eur", "price_eur", 1.0, "EUR", "to_usd", "FX_IDC_EURUSD"),
    ("🇬🇧", "GBP", "£", "price_gbp", "price_gbp", 1.0, "GBP", "to_usd", "FX_IDC_GBPUSD"),
    ("🇨🇭", "CHF", "₣", "price_chf", "price_chf", 1.0, "CHF", "per_usd", "FX_IDC_USDCHF"),
    ("🇹🇷", "TRY", "₺", "price_try", "price_try", 1.0, "TRY", "per_usd", "FX_IDC_USDTRY"),
    ("🇯🇵", "JPY", "¥", "price_jpy", "price_jpy", 100.0, "JPY", "per_usd", "FX_IDC_USDJPY"),
    ("🇷🇺", "RUB", "₽", "price_rub", "price_rub", 1.0, "RUB", "per_usd", "FX_IDC_USDRUB"),
    ("🇨🇳", "CNY", "", "price_cny", "price_cny", 1.0, "CNY", "per_usd", "FX_IDC_USDCNY"),
    ("🇦🇪", "AED", "", "price_aed_dt", "price_aed", 1.0, "AED", "per_usd", "FX_IDC_USDAED"),
    ("🇰🇼", "KWD", "", "price_kwd", "price_kwd", 1.0, "KWD", "per_usd", "FX_IDC_USDKWD"),
    ("🇲🇾", "MYR", "", "price_myr", "price_myr", 1.0, "MYR", "per_usd", "FX_IDC_USDMYR"),
    ("🇵🇰", "PKR", "", "price_pkr", "price_pkr", 1.0, "PKR", "per_usd", "FX_IDC_USDPKR"),
    ("🇦🇺", "AUD", "", "price_aud", "price_aud", 1.0, "AUD", "to_usd", "FX_IDC_AUDUSD"),
    ("🇳🇿", "NZD", "", "price_nzd", "price_nzd", 1.0, "NZD", "to_usd", "FX_IDC_NZDUSD"),
    ("🇨🇦", "CAD", "", "price_cad", "price_cad", 1.0, "CAD", "per_usd", "FX_IDC_USDCAD"),
    ("🇸🇬", "SGD", "", "price_sgd", "price_sgd", 1.0, "SGD", "per_usd", "FX_IDC_USDSGD"),
    ("🇳🇴", "NOK", "", "price_nok", "price_nok", 1.0, "NOK", "per_usd", "FX_IDC_USDNOK"),
    ("🇸🇪", "SEK", "", "price_sek", "price_sek", 1.0, "SEK", "per_usd", "FX_IDC_USDSEK"),
    ("🇩🇰", "DKK", "", "price_dkk", "price_dkk", 1.0, "DKK", "per_usd", "FX_IDC_USDDKK"),
    ("🟡", "EMAMI", "", "sekee", "sekee", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟡", "BAHAR", "", "sekeb", "sekeb", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟡", "Half", "", "nim", "nim", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟡", "QTR", "", "rob", "rob", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🧈", "GOLD18", "", "geram18", "geram18", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟨", "Mithq", "", "mesghal", "mesghal", 1.0, "XAU", "gold", "TVC_GOLD"),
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
    # کاهش فاصله سمت چپ تا ریت به نام ارز نزدیک‌تر شود
    w = sum(0.5 if c in "I1()." else (1.05 if c in "WMGO" else 0.85) for c in label)
    return "\u2006" * max(1, round((5.8 - w) * 2))

def build_post(tgju, fx_rates):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]

    # استفاده از دلار نقدی بازار آزاد (price_dollar_dt) برای تطابق با نرخ بازار و نوسان
    usd_obj = tgju.get("price_dollar_dt") or tgju.get("price_dollar_rl") or {}
    usd_toman = parse_num(usd_obj.get("p")) / 10.0
    if usd_toman <= 10000:
        usd_toman = parse_num(tgju.get("price_dollar_rl", {}).get("p")) / 10.0

    for flag, code, sym, key1, key2, div_factor, fx_code, mode, tv_param in ITEMS:
        obj = tgju.get(key1) if parse_num(tgju.get(key1, {}).get("p")) > 0 else tgju.get(key2, {})
        toman_val = (parse_num(obj.get("p")) / 10.0) / div_factor

        # اگر کلید آزاد درهم موجود نبود، بر اساس حباب متعارف درهم حواله (ضریب 3.62) محاسبه شود
        if code == "AED" and key1 not in tgju and usd_toman > 0:
            toman_val = usd_toman / 3.62

        dp = parse_num(obj.get("dp"))
        dt = str(obj.get("dt", "")).lower()
        if dt == "low" and dp > 0:
            dp = -dp

        fx_per_usd = float(fx_rates[fx_code]) if (fx_code in fx_rates and fx_rates[fx_code] > 0) else 0.0
        if toman_val <= 0 and usd_toman > 0 and fx_per_usd > 0:
            toman_val = usd_toman / fx_per_usd

        rate_val = 0.0
        if mode == "one":
            rate_val = 1.0
        elif code == "AED" and toman_val > 0 and usd_toman > 0:
            rate_val = usd_toman / toman_val
        elif mode == "per_usd":
            if fx_per_usd > 0:
                rate_val = fx_per_usd
            elif toman_val > 0 and usd_toman > 0:
                rate_val = usd_toman / toman_val
        elif mode == "to_usd":
            if fx_per_usd > 0:
                rate_val = 1.0 / fx_per_usd
            elif toman_val > 0 and usd_toman > 0:
                rate_val = toman_val / usd_toman
        elif mode == "gold":
            if toman_val > 0 and usd_toman > 0:
                rate_val = toman_val / usd_toman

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
        # افزایش فاصله بین ریت و درصد (\u2002\u2002) تا ریت به درصد نچسبد
        lines.append(f"{flag}{linked_label}{g1}{rate_part}\u2002\u2002{pct}{dot}\u2006\u200eتومن{irt_sep}\u200e{irt_display}")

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
        post_text = build_post(tgju_data, fx_data)
        tg_call("sendMessage", {
            "chat_id": CHANNEL_ID,
            "text": post_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        })
