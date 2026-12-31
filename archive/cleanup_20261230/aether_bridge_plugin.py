"""Wtyczka mostu AETHER (:5095) dla bota Telegrama — obsluguje /aether oraz przycisk zrzutu."""
import os
import sys
import threading

AETHER_DIR = os.path.expanduser("~/aether_os")

def _trigger_aether_export():
    """Uruchamia w watku w tle generowanie raportu dobowego oraz pelnego zrzutu TXT z AETHER."""
    if os.path.isdir(AETHER_DIR):
        if AETHER_DIR not in sys.path:
            sys.path.insert(0, AETHER_DIR)
        import telegram_bridge as atb
        atb.send_full_status_and_bundle()

def on_tg_command(command, args, chat_id, tok):
    """Przechwytuje komende /aether oraz /aether_zrzut i wysyla raport + plik TXT."""
    if command in ("/aether", "/aether_zrzut"):
        threading.Thread(target=_trigger_aether_export, daemon=True).start()
        return True
    return False

def on_tg_button(cb, chat_id, tok):
    """Przechwytuje przycisk aether_full_dump i wysyla raport + pelny zrzut TXT."""
    if cb == "aether_full_dump":
        threading.Thread(target=_trigger_aether_export, daemon=True).start()
        return True
    return False

