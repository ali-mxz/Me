import os
import json
import time
import urllib.request

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

def _base_url():
    return SUPABASE_URL[:-8] if SUPABASE_URL.endswith("/rest/v1") else SUPABASE_URL

def upsert_candles(rows):
    if not SUPABASE_URL or not SUPABASE_KEY or not rows:
        return False

    endpoint = f"{_base_url()}/rest/v1/candles?on_conflict=symbol,timeframe,time"
    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal"
    }

    chunk_size = 500
    for i in range(0, len(rows), chunk_size):
        chunk = rows[i:i + chunk_size]
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(chunk).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                pass
        except Exception as e:
            print(f"Supabase Upsert Err: {e}")
            return False
    return True

def record_live_prices(price_map):
    """ثبت قیمت‌های لحظه‌ای در کندل‌های جاری 15m، 1H و 1D"""
    if not SUPABASE_URL or not SUPABASE_KEY or not price_map:
        return

    now_ts = int(time.time())
    tfs = [("15m", 900), ("1H", 3600), ("1D", 86400)]
    base = _base_url()
    rows_to_save = []

    for sym, price in price_map.items():
        if not price or price <= 0:
            continue
        for tf_name, sec in tfs:
            bucket = (now_ts // sec) * sec
            # خواندن کندل جاری در صورت وجود برای حفظ open, high, low
            q_url = f"{base}/rest/v1/candles?symbol=eq.{sym}&timeframe=eq.{tf_name}&time=eq.{bucket}&select=open,high,low"
            req = urllib.request.Request(q_url, headers={"apikey": SUPABASE_KEY})
            op, hi, lo = price, price, price
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    existing = json.loads(r.read().decode("utf-8"))
                    if existing:
                        cur = existing.pop(0)
                        op = float(cur.get("open", price))
                        hi = max(float(cur.get("high", price)), price)
                        lo = min(float(cur.get("low", price)), price)
            except Exception:
                pass

            rows_to_save.append({
                "symbol": sym,
                "timeframe": tf_name,
                "time": bucket,
                "open": op,
                "high": hi,
                "low": lo,
                "close": price
            })

    upsert_candles(rows_to_save)
