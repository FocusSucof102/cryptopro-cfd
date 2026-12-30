"""Auto-Pilot Sesyjny (08:30 i 19:55) oraz Wspólny Briefing Dowódcy (Mercurius + Genesis + Viator)."""
import os, json
from datetime import datetime

def build_commander_briefing(mode="MORNING"):
    """Buduje zwięzły meldunek łączący dane z Genesis, Mercurius CFD oraz Viator."""
    home = os.environ.get("HOME", os.path.expanduser("~"))
    # 1. Odczyt makro z Genesis
    gen_line = "Brak nowych anomalii makro."
    sig_p = os.path.join(home, ".ecosystem", "market_signals_bridge.json")
    if os.path.exists(sig_p):
        try:
            gd = json.load(open(sig_p, encoding="utf-8"))
            sig_list = gd.get("signals", [])[-2:]
            if sig_list:
                gen_line = " | ".join(f"{s.get('asset','MACRO')}: {s.get('bias','NEUTRAL')}" for s in sig_list)
        except Exception:
            pass

    # 2. Odczyt okazji z Viatora
    via_line = "Skaner lotniczy w gotowości."
    via_p = os.path.join(home, "loty_pro", "baza_lotow.json")
    if os.path.exists(via_p):
        try:
            vd = json.load(open(via_p, encoding="utf-8"))
            if isinstance(vd, list) and vd:
                top_v = vd[-1]
                via_line = f"{top_v.get('route','Trasa')} od {top_v.get('price','?')} PLN"
        except Exception:
            pass

    # 3. Odczyt stanu Mercurius CFD
    doc_p = os.path.join(os.getcwd(), "doctor_state.json")
    bias = "ZBALANSOWANY"
    if os.path.exists(doc_p):
        try:
            bias = json.load(open(doc_p, encoding="utf-8")).get("direction_bias", "ZBALANSOWANY")
        except Exception:
            pass

    if mode == "EVENING_US":
        hdr = "🌙 <b>BRIEFING WIECZORNY US (19:55 — ZŁOTE OKNO 20:00–23:00)</b>"
        note = "Historycznie najzyskowniejsza sesja (+12.75R / 66.7% WR). Skaner przechodzi w tryb pełnej aktywności."
    else:
        hdr = "☀️ <b>PORANNY RAPORT DOWÓDCY (08:30 — TARCZA LONDYŃSKA)</b>"
        note = "Sesja Londyńska (08–13) chroniona filtrem PLATINUM >=78% + 1H EMA200."

    return (
        f"{hdr}\n"
        f"• ₿ <b>MERCURIUS (Bias AI):</b> {bias}\n"
        f"• ⚛ <b>GENESIS (Makro):</b> {gen_line}\n"
        f"• 🧭 <b>VIATOR (Podróże):</b> {via_line}\n"
        f"💡 <i>{note}</i>"
    )


