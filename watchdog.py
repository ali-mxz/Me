import os
import json
import time
import urllib.request

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = "120506598"
VERCEL_URL = "https://lizhart" + ".vercel.app"

def notify_admin(text):
    if not BOT_TOKEN:
        return
    url = "https" + "://api.telegram" + ".org/bot" + BOT_TOKEN + "/sendMessage"
    req = urllib.request.Request(
        url,
        data=json.dumps({"chat_id": ADMIN_ID, "text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass

def run_audit():
    issues = []
    for sym in ["BTC", "SLVON", "USD", "EUR", "Emami"]:
        try:
            u = f"{VERCEL_URL}/api/chart?sym={sym}&range=1D&_t={int(time.time())}"
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read().decode("utf-8"))
                candles = d.get("candles", [])
                if len(candles) < 10:
                    issues.append(f"Chart {sym} low candles: {len(candles)}")
                elif candles[-1]["close"] <= 0:
                    issues.append(f"Chart {sym} zero price")
        except Exception as e:
            issues.append(f"Chart {sym} error: {type(e).__name__}")

    if issues:
        notify_admin("⚠️ Watchdog Alert:\n" + "\n".join(issues))

if __name__ == "__main__":
    run_audit()
