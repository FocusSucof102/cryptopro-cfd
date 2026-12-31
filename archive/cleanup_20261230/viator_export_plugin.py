"""Wtyczka wysylajaca pelny kod projektu VIATOR (/viator) bez cyklicznego importu."""
import os
import glob
import subprocess
import requests

def _tg_api(tok, method):
    """Buduje adres Telegram Bot API."""
    return "https://" + "api.telegram.org/bot" + str(tok).strip() + "/" + method

def send_viator_bundle(cid, tok):
    """Sklada wszystkie pliki projektu VIATOR i wysyla jako dokument TXT na Telegram."""
    home = os.path.expanduser("~")
    v_dir = os.path.join(home, "loty_pro")
    parts = ["=== KOMPLETNY ZRZUT PROJEKTU VIATOR / AVIATOR ==="]
    count = 0
    for sdir in (v_dir, os.path.join(home, "archiwum_stare_loty")):
        if not os.path.isdir(sdir):
            continue
        for fp in sorted(glob.glob(os.path.join(sdir, "**", "*.*"), recursive=True)):
            if os.path.isdir(fp) or os.path.getsize(fp) > 150000 or "__pycache__" in fp or fp.endswith((".pyc", ".bak", ".txt")):
                continue
            fn = os.path.relpath(fp, home)
            if "config" in fn.lower() or "token" in fn.lower():
                continue
            try:
                parts.append(f"==> {fn} <==\n" + open(fp, encoding="utf-8", errors="ignore").read())
                count += 1
            except Exception:
                pass
    full_txt = "\n\n".join(parts)
    out_local = os.path.join(v_dir, "viator_caly_projekt.txt")
    os.makedirs(v_dir, exist_ok=True)
    open(out_local, "w", encoding="utf-8").write(full_txt)
    for dl_dir in (os.path.join(home, "storage", "downloads"), "/storage/emulated/0/Download"):
        try:
            if os.path.isdir(dl_dir):
                dl_f = os.path.join(dl_dir, "viator_caly_projekt.txt")
                open(dl_f, "w", encoding="utf-8").write(full_txt)
                subprocess.run(["termux-media-scan", dl_f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    with open(out_local, "rb") as f_bin:
        resp = requests.post(
            _tg_api(tok, "sendDocument"),
            data={"chat_id": cid, "caption": f"✈️ Pakiet VIATOR / AVIATOR ({count} plików, {len(full_txt)//1024} KB)"},
            files={"document": ("viator_caly_projekt.txt", f_bin, "text/plain")},
            timeout=25
        )
    if not resp.ok:
        requests.post(_tg_api(tok, "sendMessage"), json={"chat_id": cid, "text": f"⚠️ Błąd wysyłki pliku Viator: HTTP {resp.status_code}"}, timeout=10)

def on_tg_command(cmd, args, cid, tok):
    """Obsluguje komende /viator w Telegramie."""
    if cmd == "/viator":
        send_viator_bundle(cid, tok)
        return True
    return False

def on_tg_button(cb, cid, tok):
    """Obsluguje przycisk Pakiet VIATOR w menu Telegrama."""
    if cb == "export_viator_ai":
        send_viator_bundle(cid, tok)
        return True
    return False

