import os
import re
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
import jdatetime

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
MINI_APP_BASE = "https://t.me" + "/watchlizardbot/chart?startapp="

# (آیکون, کد نمایشی, نماد تک‌کاراکتری, کلید TGJU, ضریب تقسیم TGJU, کد ارز جهانی, نوع محاسبه, نماد چارت, نام دقیق در جدول زنده سایت نوسان)
ITEMS = [
    ("🇺🇸", "USD", "$", "price_dollar_rl", 1.0, "USD", "one", "FX_IDC_USDIRR", "دلار آمریکا"),
    ("🇪🇺", "EUR", "€", "price_eur", 1.0, "EUR", "to_usd", "FX_IDC_EURUSD", "یورو"),
    ("🇬🇧", "GBP", "£", "price_gbp", 1.0, "GBP", "to_usd", "FX_IDC_GBPUSD", "پوند انگلیس"),
    ("🇨🇭", "CHF", "₣", "price_chf", 1.0, "CHF", "per_usd", "FX_IDC_USDCHF", "فرانک سویس"),
    ("🇹🇷", "TRY", "₺", "price_try", 1.0, "TRY", "per_usd", "FX_IDC_USDTRY", "لیر ترکیه"),
    ("🇯🇵", "JPY", "¥", "price_jpy", 100.0, "JPY", "per_usd", "FX_IDC_USDJPY", "ین ژاپن"),
    ("🇨🇳", "CNY", "¥", "price_cny", 1.0, "CNY", "per_usd", "FX_IDC_USDCNY", "یوان چین"),
    ("🇷🇺", "RUB", "₽", "price_rub", 1.0, "RUB", "per_usd", "FX_IDC_USDRUB", "روبل روسیه"),
    ("🇦🇪", "AED", "", "price_aed", 1.0, "AED", "per_usd", "FX_IDC_USDAED", "درهم امارات"),
    ("🇰🇼", "KWD", "", "price_kwd", 1.0, "KWD", "per_usd", "FX_IDC_USDKWD", "دینار کویت"),
    ("🇲🇾", "MYR", "", "price_myr", 1.0, "MYR", "per_usd", "FX_IDC_USDMYR", "رینگیت مالزی"),
    ("🇵🇰", "PKR", "", "price_pkr", 1.0, "PKR", "per_usd", "FX_IDC_USDPKR", "روپیه پاکستان"),
    ("🇦🇺", "AUD", "", "price_aud", 1.0, "AUD", "to_usd", "FX_IDC_AUDUSD", "دلار استرالیا"),
    ("🇳🇿", "NZD", "", "price_nzd", 1.0, "NZD", "to_usd", "FX_IDC_NZDUSD", "دلار نیوزلند"),
    ("🇨🇦", "CAD", "", "price_cad", 1.0, "CAD", "per_usd", "FX_IDC_USDCAD", "دلار کانادا"),
    ("🇸🇬", "SGD", "", "price_sgd", 1.0, "SGD", "per_usd", "FX_IDC_USDSGD", "دلار سنگاپور"),
    ("🇳🇴", "NOK", "", "price_nok", 1.0, "NOK", "per_usd", "FX_IDC_USDNOK", "کرون نروژ"),
    ("🇸🇪", "SEK", "", "price_sek", 1.0, "SEK", "per_usd", "FX_IDC_USDSEK", "کرون سوئد"),
    ("🇩🇰", "DKK", "", "price_dkk", 1.0, "DKK", "per_usd", "FX_IDC_USDDKK", "کرون دانمارک"),
    ("🟡", "EMAMI", "", "sekee", 1.0, "XAU", "gold", "TVC_GOLD", "سکه طرح امامی"),
    ("🟡", "BAHAR", "", "sekeb", 1.0, "XAU", "gold", "TVC_GOLD", "سکه بهار آزادی"),
    ("🟡", "Half", "", "nim", 1.0, "XAU", "gold", "TVC_GOLD", "سکه نیم"),
    ("🟡", "QTR", "", "rob", 1.0, "XAU", "gold", "TVC_GOLD", "سکه ربع"),
    ("🧈", "GOLD18", "", "geram18", 1.0, "XAU", "gold", "TVC_GOLD", "یک گرم طلا 18 عیار"),
    ("🟨", "Mithq", "", "mesghal", 1.0, "XAU", "gold", "TVC_GOLD", "مثقال طلای آبشده"),
]

def to_arabic(s):
    return s.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))

def to_persian(s):
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def to_english_digits(s):
    return s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))

def to_subscript(s):
    return s.translate(str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋"))

def fetch_text(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7"
        }
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="ignore")

def get_navasan_live_site():
    """خواندن مستقیم جدول لحظه‌ای صفحه اول سایت نوسان"""
    prices = {}
    try:
        html = fetch_text("http://www.navasan" + ".net/")
        clean = to_english_digits(re.sub(r'<[^>]+>', '\n', html))
        lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
        for i, ln in enumerate(lines):
            for _, code, _, _, div_f, _, _, _, nav_title in ITEMS:
                if code not in prices and ln == nav_title:
                    # جستجو در چند سطر بعدی جدول برای یافتن عدد قیمت
                    for j in range(1, 5):
                        if i + j < len(lines):
                            cand = lines[i + j].replace(",", "")
                            if re.match(r'^\d+(\.\d+)?$', cand):
                                val = float(cand)
                                if val > 0:
                                    prices[code] = val / div_f
                                    break
    except Exception as e:
        print(f"Navasan Live Site Err: {e}")
    return prices

def get_tgju_data():
    try:
        raw = fetch_text("https://call5.tgju" + ".org/ajax.json")
        return json.loads(raw).get("current", {})
    except Exception:
        return {}

def get_fx_rates():
    try:
        raw = fetch_text("https://open.er-api" + ".com/v6/latest/USD")
        return json.loads(raw).get("rates", {})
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
    return "\u2006" * max(1, round((7.2 - w) * 2))

def build_post(nav_live, tgju, fx_rates):
    now = datetime.now(timezone(timedelta(hours=3, minutes=30)))
    j_str = to_arabic(jdatetime.datetime.fromgregorian(datetime=now).strftime("%Y/%m/%d"))
    lines = [
        f"{now.strftime('%a')}, {now.strftime('%Y-%m-%d')}  🗓  {now.strftime('%H:%M')}  ⏰  {j_str}",
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
    ]

    # دلار نقدی آزاد: اولویت اول سایت زنده نوسان، پشتیبان: دلار آزاد TGJU
    usd_toman = nav_live.get("USD", 0.0)
    if usd_toman <= 10000:
        usd_toman = parse_num(tgju.get("price_dollar_rl", {}).get("p")) / 10.0

    for flag, code, sym, tgju_key, div_factor, fx_code, mode, tv_param, _ in ITEMS:
        obj = tgju.get(tgju_key, {})

        # ۱. اولویت قیمت تومانی با جدول لحظه‌ای سایت نوسان، سپس TGJU
        toman_val = nav_live.get(code, 0.0)
        if toman_val <= 0:
            toman_val = (parse_num(obj.get("p")) / 10.0) / div_factor

        fx_per_usd = float(fx_rates[fx_code]) if (fx_code in fx_rates and fx_rates[fx_code] > 0) else 0.0
        if toman_val <= 0 and usd_toman > 0 and fx_per_usd > 0:
            toman_val = usd_toman / fx_per_usd

        # درصد تغییر ۲۴ ساعته از TGJU
        dp = parse_num(obj.get("dp"))
        dt = str(obj.get("dt", "")).lower()
        if dt == "low" and dp > 0:
            dp = -dp

        # ۲. محاسبه ریت نسبت به دلار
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
        lines.append(f"{flag}{linked_label}{g1}{rate_part}\u2002{pct}{dot}\u2006\u200eتومن{irt_sep}\u200e{irt_display}")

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
        nav_live = get_navasan_live_site()
        tgju_data = get_tgju_data()
        fx_data = get_fx_rates()
        post_text = build_post(nav_live, tgju_data, fx_data)
        tg_call("sendMessage", {
            "chat_id": CHANNEL_ID,
            "text": post_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        })
