"""Modul szybkiego kopiowania parametrow pozycji pod BitBase Futures (1 dotkniecie = kopiuj)."""
import trade_card_mod as tcm

def build_bitbase_1click_messages(symbol, side, entry, stop, tp_list=None, risk_usd=3.0):
    """Buduje liste osobnych wiadomosci z danymi gotowymi do skopiowania jednym dotknieciem (Wejscie, Sztuki, SL, TP1-TP3)."""
    p = tcm.calc_bitbase_3usd_plan(symbol, side, entry, stop, risk_usd=risk_usd)
    tps = list(tp_list) if tp_list else [p["tp1"], p["tp2"], p["tp3"]]
    while len(tps) < 3:
        tps.append(p[f"tp{len(tps)+1}"])
    header = f"🎯 <b>BITBASE 1-KLIK ({p['symbol']} {p['side']})</b> — dotknij liczbę, aby skopiować:"
    return [
        f"{header}\n1️⃣ Wejście: <code>{p['entry']}</code>",
        f"2️⃣ Sztuki (ryzyko ${p['risk_usd']:.2f} | {p['lev']}x): <code>{p['qty']}</code>",
        f"3️⃣ Stop Loss: <code>{p['sl']}</code>",
        f"4️⃣ TP1 (50%): <code>{round(float(tps[0]), 6)}</code> | TP2 (30%): <code>{round(float(tps[1]), 6)}</code> | TP3 (20%): <code>{round(float(tps[2]), 6)}</code>"
    ]


