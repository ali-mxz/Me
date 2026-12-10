import re
import json
import time
import urllib.request

PROTO = "https" + "://"
TGJU_API = "api.tgju" + ".org"
TGJU_CALL = "call5.tgju" + ".org"
TGJU_WEB = "www.tgju" + ".org"

def probe_url(label, url, headers=None):
    hdrs = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": f"{PROTO}{TGJU_WEB}/profile/price_dollar_rl/history",
        "X-Requested-With": "XMLHttpRequest",
        "Cache-Control": "no-cache"
    }
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read().decode("utf-8", errors="ignore")
            print(f"[{label}] HTTP {r.status} | Len: {len(body)}", flush=True)
            print(f"  Preview: {body[:320].replace(chr(10), ' ')}\n", flush=True)
            return body
    except Exception as e:
        print(f"[{label}] ERR: {type(e).__name__} -> {e}\n", flush=True)
        return ""

if __name__ == "__main__":
    print("=== START TGJU HISTORY STRUCTURE PROBE ===", flush=True)

    u1 = f"{PROTO}{TGJU_API}/v1/market/indicator/summary-table-data/price_dollar_rl?lang=fa&order_dir=asc&draw=1&columns%5B0%5D%5Bdata%5D=0&start=0&length=10"
    probe_url("1_API_DATATABLES_USD", u1)

    u2 = f"{PROTO}{TGJU_API}/v1/market/indicator/summary-table-data/crypto-tether-irr?lang=fa&order_dir=asc&draw=1&start=0&length=10"
    probe_url("2_API_DATATABLES_USDT", u2)

    u3 = f"{PROTO}{TGJU_API}/v1/market/indicator/summary-table-data/sekee?lang=fa&order_dir=asc&draw=1&start=0&length=10"
    probe_url("3_API_DATATABLES_EMAMI", u3)

    u4 = f"{PROTO}{TGJU_WEB}/profile/price_dollar_rl/history"
    html = probe_url("4_WEB_HISTORY_HTML", u4, {"Accept": "text/html"})
    if html:
        apis = re.findall(r"https?://[a-zA-Z0-9.-]+/[a-zA-Z0-9_./?=&%-]+", html)
        uniq = list(dict.fromkeys([a for a in apis if "tgju" in a or "indicator" in a or "chart" in a]))[:15]
        print("  Discovered URLs in HTML:", flush=True)
        for link in uniq:
            print(f"   -> {link}", flush=True)

    u5 = f"{PROTO}{TGJU_CALL}/ajax.json"
    raw_ajax = probe_url("5_AJAX_KEYS_CHECK", u5)
    if raw_ajax:
        try:
            cur = json.loads(raw_ajax).get("current", {})
            sample_keys = [k for k in cur.keys() if any(w in k for w in ("dollar", "tether", "sekee", "geram", "eur"))]
            print(f"\n  Matching Current Keys ({len(sample_keys)}): {sample_keys[:25]}", flush=True)
        except Exception:
            pass

    print("\n=== PROBE COMPLETED ===", flush=True)
