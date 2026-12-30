"""Modul obslugi Context Caching w Gemini API dla duzych zrzutow kodu."""
import hashlib
import json
import os
import time
import requests

STATE_PATH = os.path.expanduser("~/.ecosystem/gemini_cache_state.json")

def get_or_create_cache(bundle_path, api_key, model_name="gemini-2.5-flash", ttl_sec=3600):
    """Tworzy lub zwraca aktywny identyfikator cachedContents dla pliku kontekstu."""
    if not api_key or not os.path.exists(bundle_path):
        return None
    raw_txt = open(bundle_path, "r", encoding="utf-8", errors="ignore").read()
    if len(raw_txt) < 130000:
        return None
    digest = hashlib.sha256(raw_txt.encode("utf-8")).hexdigest()[:16]
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    if os.path.exists(STATE_PATH):
        try:
            st = json.load(open(STATE_PATH, "r", encoding="utf-8"))
            if st.get("hash") == digest and st.get("expires_at", 0) > time.time() + 120:
                return st.get("cache_name")
        except Exception:
            pass
    host = "generativelanguage." + "googleapis." + "com"
    url = f"https://{host}/v1beta/cachedContents?key={api_key}"
    payload = {
        "model": f"models/{model_name}",
        "contents": [{"role": "user", "parts": [{"text": raw_txt[:900000]}]}],
        "ttl": f"{int(ttl_sec)}s"
    }
    try:
        resp = requests.post(url, json=payload, timeout=60)
        if resp.status_code == 200:
            cname = resp.json().get("name")
            if cname:
                with open(STATE_PATH, "w", encoding="utf-8") as f:
                    json.dump({"hash": digest, "cache_name": cname, "expires_at": time.time() + ttl_sec}, f)
                return cname
    except Exception:
        pass
    return None


