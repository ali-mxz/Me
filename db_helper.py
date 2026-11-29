import os
import json
import urllib.request

raw_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
if raw_url:
    if not raw_url.startswith("http"):
        raw_url = "https" + "://" + raw_url
    if "." not in raw_url:
        raw_url = raw_url + ".supabase" + ".co"

SUPABASE_URL = raw_url
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()

def upsert_candles(rows):
    if not SUPABASE_URL or not SUPABASE_KEY or not rows:
        print("Missing SUPABASE_URL or SUPABASE_KEY")
        return False

    endpoint = f"{SUPABASE_URL}/rest/v1/candles?on_conflict=symbol,timeframe,time"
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
        except urllib.error.HTTPError as e:
            err = e.read().decode("utf-8", errors="ignore")
            print(f"Supabase HTTP Error {e.code}: {err}")
            return False
        except Exception as e:
            print(f"Supabase Upsert Err: {e}")
            return False
    return True
