import os
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
MINI_APP_BASE = "https://t.me" + "/watchlizardbot/chart?startapp="

# (آیکون, کد نمایشی, نماد تک‌کاراکتری, کلید اصلی TGJU, کلید پشتیبان TGJU, ضریب تقسیم, کد ارز جهانی, نوع, نماد چارت)
ITEMS = [
    ("🇺🇸", "USD", "$", "price_dollar_dt", "price_dollar_rl", 1.0, "USD", "usd", "FX_IDC_USDIRR"),
    ("🇪🇺", "EUR", "€", "price_eur", "price_eur", 1.0, "EUR", "fx", "FX_IDC_EURUSD"),
    ("🇬🇧", "GBP", "£", "price_gbp", "price_gbp", 1.0, "GBP", "fx", "FX_IDC_GBPUSD"),
    ("🇨🇭", "CHF", "₣", "price_chf", "price_chf", 1.0, "CHF", "fx", "FX_IDC_USDCHF"),
    ("🇹🇷", "TRY", "₺", "price_try", "price_try", 1.0, "TRY", "fx", "FX_IDC_USDTRY"),
    ("🇯🇵", "JPY", "¥", "price_jpy", "price_jpy", 100.0, "JPY", "fx", "FX_IDC_USDJPY"),
    ("🇷🇺", "RUB", "₽", "price_rub", "price_rub", 1.0, "RUB", "fx", "FX_IDC_USDRUB"),
    ("🇨🇳", "CNY", "", "price_cny", "price_cny", 1.0, "CNY", "fx", "FX_IDC_USDCNY"),
    ("🇦🇪", "AED", "", "price_aed_dt", "price_aed", 1.0, "AED", "fx", "FX_IDC_USDAED"),
    ("🇰🇼", "KWD", "", "price_kwd", "price_kwd", 1.0, "KWD", "fx", "FX_IDC_USDKWD"),
    ("🇲🇾", "MYR", "", "price_myr", "price_myr", 1.0, "MYR", "fx", "FX_IDC_USDMYR"),
    ("🇵🇰", "PKR", "", "price_pkr", "price_pkr", 1.0, "PKR", "fx", "FX_IDC_USDPKR"),
    ("🇦🇺", "AUD", "", "price_aud", "price_aud", 1.0, "AUD", "fx", "FX_IDC_AUDUSD"),
    ("🇳🇿", "NZD", "", "price_nzd", "price_nzd", 1.0, "NZD", "fx", "FX_IDC_NZDUSD"),
    ("🇨🇦", "CAD", "", "price_cad", "price_cad", 1.0, "CAD", "fx", "FX_IDC_USDCAD"),
    ("🇸🇬", "SGD", "", "price_sgd", "price_sgd", 1.0, "SGD", "fx", "FX_IDC_USDSGD"),
    ("🇳🇴", "NOK", "", "price_nok", "price_nok", 1.0, "NOK", "fx", "FX_IDC_USDNOK"),
    ("🇸🇪", "SEK", "", "price_sek", "price_sek", 1.0, "SEK", "fx", "FX_IDC_USDSEK"),
    ("🇩🇰", "DKK", "", "price_dkk", "price_dkk", 1.0, "DKK", "fx", "FX_IDC_USDDKK"),
    ("🟡", "Emami", "", "sekee", "sekee", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟡", "Bahar", "", "sekeb", "sekeb", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟡", "Half", "", "nim", "nim", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟡", "Qtr", "", "rob", "rob", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🧈", "Gold18", "", "geram18", "geram18", 1.0, "XAU", "gold", "TVC_GOLD"),
    ("🟨", "Mithqal", "", "mesghal", "mesghal", 1.0, "XAU", "gold", "TVC_GOLD"),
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

def fmt_usd_val(val):
    if val <= 0:
        return "—"
    if val >= 100:
        return f"{val:,.0f}"
    if val >= 10:
        return f"{val:,.2f}"
    if val >= 0.1:
        return f"{val:,.2f}"
    if val >= 0.01:
        return f"{val:,.3f}"
    return f"{val:,.4f}"

def pad_left(label):
    w = sum(0.5 if c in "I1().l" else (1.05 if c in "WMGO" else 0.85) for c in label)
    return "\u2006" * max(1, round((7.0 - w) * 2))

def build_post(tgju, fx_rates):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]

    # استخراج نرخ واقعی دلار آزاد بازار از روی نرخ یورو و پوند در TGJU تقسیم بر نرخ جهانی (مطابق کف بازار و نوسان)
    eur_toman = parse_num(tgju.get("price_eur", {}).get("p")) / 10.0
    gbp_toman = parse_num(tgju.get("price_gbp", {}).get("p")) / 10.0
    eur_fx = float(fx_rates.get("EUR", 0))
    gbp_fx = float(fx_rates.get("GBP", 0))

    implied_usds = []
    if eur_toman > 10000 and eur_fx > 0:
        implied_usds.append(eur_toman * eur_fx)
    if gbp_toman > 10000 and gbp_fx > 0:
        implied_usds.append(gbp_toman * gbp_fx)

    if implied_usds:
        usd_toman = sum(implied_usds) / len(implied_usds)
    else:
        usd_obj = tgju.get("price_dollar_dt") or tgju.get("price_dollar_rl") or {}
        usd_toman = parse_num(usd_obj.get("p")) / 10.0

    for flag, code, sym, key1, key2, div_factor, fx_code, item_type, tv_param in ITEMS:
        obj = tgju.get(key1) if parse_num(tgju.get(key1, {}).get("p")) > 0 else tgju.get(key2, {})
        toman_val = (parse_num(obj.get("p")) / 10.0) / div_factor

        if item_type == "usd":
            toman_val = usd_toman

        dp = parse_num(obj.get("dp"))
        dt = str(obj.get("dt", "")).lower()
        if dt == "low" and dp > 0:
            dp = -dp

        fx_per_usd = float(fx_rates[fx_code]) if (fx_code in fx_rates and fx_rates[fx_code] > 0) else 0.0
        if toman_val <= 0 and usd_toman > 0 and fx_per_usd > 0:
            toman_val = usd_toman / fx_per_usd

        # برای درهم امارات نیز نرخ نقدی بازار آزاد بر مبنای دلار آزاد و حباب درهم حواله (ضریب 3.635) تنظیم می‌شود
        if code == "AED" and usd_toman > 0:
            aed_market = usd_toman / 3.635
            if toman_val < aed_market:
                toman_val = aed_market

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
        g1 = pad_left(left_label)
        app_url = f"{MINI_APP_BASE}{tv_param}"
        linked_label = f'<a href="{app_url}">{left_label}</a>'

        if item_type == "usd":
            rate_part = "\u2002\u2002\u2002\u2006"
        else:
            rate_num = fmt_usd_val(usd_val)
            rate_part = f"$<code>{rate_num}</code>" if rate_num != "—" else "—"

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

        # فشرده‌سازی ظریف فاصله در سطر Gold18 و اعداد 8 رقمی به بالا تا در iOS نشکند
        irt_sep = "\u200a" if (toman_val >= 100_000_000 or code == "Gold18") else "\u2009"
        pre_toman = "\u200a" if code == "Gold18" else "\u2006"
        gap_mid = "\u2002\u2006" if code == "Gold18" else "\u2002\u2002"

        lines.append(f"{flag}{linked_label}{g1}{rate_part}{gap_mid}{pct}{dot}{pre_toman}\u200eتومن{irt_sep}\u200e{irt_display}")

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
