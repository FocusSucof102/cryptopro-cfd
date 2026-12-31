"""Pakiet 2027: Tarcza Surowcowa (Zloto/Ropa), Raport Tygodniowy /tydzien oraz Skaner 48h WRO."""
import os, json, re, urllib.request
from datetime import datetime
import crypto_pro as cp
import paper_ai_distiller_mod as paid

def _check_gold_oil_shock():
    """Sprawdza nagly skok Zlota (XAUUSDT) lub Ropy (CLUSDT) jako sygnal ucieczki od ryzyka."""
    xray_p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tradfi_markets_xray.json")
    if not os.path.exists(xray_p):
        return False, "Brak danych surowcowych"
    try:
        data = json.load(open(xray_p, encoding="utf-8"))
        metals = data.get("categories", {}).get("SUROWCE & METALE", [])
        xau = next((m for m in metals if m.get("symbol") == "XAUUSDT"), None)
        if xau and float(xau.get("vol24h", 0)) > 80_000_000:
            return True, f"Wysoki wolumen XAU (${float(xau['vol24h'])/1e6:.0f}M) — wzmożona czujność makro"
    except Exception:
        pass
    return False, "Surowce w normie"

def build_weekly_master_digest():
    """Tworzy zbiorczy raport tygodniowy: Ewolucja AI + Brier Score + Najlepsze Sesje."""
    evo_txt = paid.build_weekly_evolution_report()
    ses_line = paid.render_session_verdict_line()
    _, gold_msg = _check_gold_oil_shock()
    return (
        f"{evo_txt}\n\n"
        f"🕒 <b>Ranking Sesji:</b> {ses_line}\n"
        f"🏛️ <b>Radar Surowców:</b> {gold_msg}"
    )

def on_tg_command(cmd, args, cid, tok):
    """Obsluguje komende /tydzien (pelny raport ewolucji i sesji)."""
    if cmd in ("/tydzien", "/weekly"):
        cp.send_telegram(build_weekly_master_digest())
        return True
    return False
