import re
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta

WEB_TARGETS = [
    ("IranJib_Currency", "https://www.iranjib" + ".ir/showgroup/23/realtime_price/"),
    ("IranJib_Gold", "https://www.iranjib" + ".ir/showgroup/45/realtime_price/"),
    ("Rahavard365_FX", "https://rahavard365" + ".com/currency"),
    ("ArzDigital_FX", "https://arzdigital" + ".com/currencies/"),
    ("ArzDigital_Gold", "https://arzdigital" + ".com/coins/"),
    ("TGJU_Main", "https://www.tgju" + ".org"),
    ("Alanchand_Main", "https://alanchand" + ".com"),
    ("Navasan_Main", "https://www.navasan" + ".net"),
    ("Bonbast_Main", "https://www.bonbast" + ".com"),
    ("Mazaneh_Main", "https://mazaneh" + ".net"),
    ("Chand_Main", "https://chand" + ".ir"),
    ("TehranGold_Union", "https://www.estjt" + ".ir"),
    ("EghtesadNews_FX", "https://www.eghtesadnews" + ".com"),
    ("DonyaEqtesad_FX", "https://donya-e-eqtesad" + ".com"),
    ("KhabarOnline_FX", "https://www.khabaronline" + ".ir"),
    ("Tasnim_FX", "https://www.tasnimnews" + ".com"),
]

API_TARGETS = [
    ("TGJU_Ajax", "https://call5.tgju" + ".org/ajax.json"),
    ("Wallex_API", "https://api.wallex" + ".ir/v1/markets"),
    ("Bitpin_API", "https://api.bitpin" + ".ir/v1/mkt/markets/"),
    ("Tabdeal_API", "https://api.tabdeal" + ".org/r/plots/currency_prices/"),
    ("OMPFinex_API", "https://api.ompfinex" + ".com/v1/market"),
    ("Bit24_API", "https://api.bit24" + ".cash/api/v3/markets"),
    ("Nobitex_API", "https://api.nobitex" + ".ir/market/stats?srcCurrency=usdt&dstCurrency=rls"),
    ("Ramzinex_API", "https://publicapi.ramzinex" + ".com/exchange/api/v1.0/exchange/pairs"),
    ("AbanTether_API", "https://abantether" + ".com/api/v1/otc/coin-price"),
    ("Tetherland_API", "https://api.tetherland" + ".com/api/v5/currencies"),
    ("Excoino_API", "https://market-api.excoino" + ".com/market/symbol-thumb-trend"),
    ("Arzpaya_API", "https://api.arzpaya" + ".com/api/v1/Market/GetMarketInfo"),
    ("OpenER_FX_API", "https://open.er-api" + ".com/v6/latest/USD"),
    ("Frankfurter_FX", "https://api.frankfurter" + ".app/latest?from=USD"),
]

def fetch_raw(url, accept="text/html"):
    sep = "&" if "?" in url else "?"
    full_url = f"{url}{sep}_t={int(time.time() * 1000)}"
    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Accept": accept,
            "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
            "Cache-Control": "no-cache"
        }
    )
    with urllib.request.urlopen(req, timeout=18) as r:
        return r.read().decode("utf-8", errors="ignore")

def analyze_html(html):
    fa_digits = html.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    text = re.sub(r"<script[^>]*>.*?</script>", " ", fa_digits, flags=re.S | re.I)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)

    has_usd = ("دلار" in text or "USD" in text)
    has_eur = ("یورو" in text or "EUR" in text)
    has_emami = ("امامی" in text or "Emami" in text)

    nums = re.findall(r"\b\d{2,3}(?:,\d{3})+\b", text)
    usd_candidates = [int(n.replace(",", "")) for n in nums if 250000 <= int(n.replace(",", "")) <= 350000]
    emami_candidates = [int(n.replace(",", "")) for n in nums if 200000000 <= int(n.replace(",", "")) <= 350000000]

    api_hints = re.findall(r"https?://[a-zA-Z0-9.-]+/(?:api|v1|v2|ajax|market|price)[a-zA-Z0-9_./-]*", html)
    unique_apis = list(dict.fromkeys(api_hints))[:3]

    return {
        "has_usd": has_usd,
        "has_eur": has_eur,
        "has_emami": has_emami,
        "usd_sample": usd_candidates[0] if usd_candidates else 0,
        "emami_sample": emami_candidates[0] if emami_candidates else 0,
        "discovered_apis": unique_apis
    }

if __name__ == "__main__":
    now_ir = datetime.now(timezone(timedelta(hours=3, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")
    print(f"=== OMNI 30-SOURCE RADAR & DISCOVERY AUDIT ({now_ir} IRST) ===\n", flush=True)

    print("--- PART 1: WEB PORTALS (HTML & EMBEDDED API DISCOVERY) ---", flush=True)
    for name, url in WEB_TARGETS:
        try:
            raw = fetch_raw(url, "text/html")
            info = analyze_html(raw)
            status = "RICH_DATA" if (info["usd_sample"] > 0 or info["emami_sample"] > 0) else "SPA_OR_PROTECTED"
            print(
                f"{name:18s} | {status:16s} | USD:{info['usd_sample']:7d} | Emami:{info['emami_sample']:10d} | APIs:{info['discovered_apis']}",
                flush=True
            )
        except Exception as e:
            print(f"{name:18s} | BLOCKED/ERR      | {type(e).__name__}", flush=True)

    print("\n--- PART 2: DIRECT JSON APIS ---", flush=True)
    for name, url in API_TARGETS:
        try:
            raw = fetch_raw(url, "application/json")
            data = json.loads(raw)
            size = len(raw)
            print(f"{name:18s} | JSON_OK          | Bytes: {size:7d}", flush=True)
        except Exception as e:
            print(f"{name:18s} | BLOCKED/ERR      | {type(e).__name__}", flush=True)
