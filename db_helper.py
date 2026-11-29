import os
import json
import urllib.request

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

def upsert_candles(rows):
    """ارسال دسته‌ای کندل‌ها به جدول candles در Supabase بدون ایجاد رکورد تکراری"""
    if not SUPABASE_URL or not SUPABASE_KEY or not rows:
        return False

    endpoint = f"{SUPABASE_URL}/rest/v1/candles?on_conflict=symbol,timeframe,time"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal"
    }

    # ارسال در دسته‌های ۵۰۰ تایی برای سرعت و پایداری بالا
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
