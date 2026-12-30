"""Lekarz Konta, korelacja kierunkowa LONG vs SHORT oraz rozwijane opisy paneli UI."""
import os, json
from datetime import datetime

LEGENDS = {
    "csv": (
        "ℹ️ <b>LEGENDA TELEMETRII LIVE CFD:</b>\n"
        "• <b>Do czego służy:</b> Baza treningowa Auto-Tunera i Meta-Brain (weryfikuje każdy sygnał na świecach 1m).\n"
        "• <b>MFE:</b> Maksymalny zysk w <code>R</code>, jaki rynek osiągnął po sygnale.\n"
        "• <b>BE+TP1 / TP3:</b> Zrealizowane cele zysku po odliczeniu prowizji (<code>-0.07R</code>).\n"
        "• <b>Analiza %:</b> Pokazuje, które przedziały szans realnie zarabiają netto."
    ),
    "doc": (
        "ℹ️ <b>LEGENDA DIAGNOZY & KORELACJI AI:</b>\n"
        "• <b>Do czego służy:</b> Analizuje przewagę 🟢 LONG vs 🔴 SHORT i automatycznie aktualizuje <code>tuner_state.json</code>.\n"
        "• <b>Korelacja:</b> Jeśli jeden kierunek wyraźnie traci, system automatycznie podbija dla niego próg wejścia o <b>+10 pkt</b>."
    ),
    "chart": (
        "ℹ️ <b>LEGENDA WARSTW WYKRESU:</b>\n"
        "• <b>EMA 5/13:</b> Szybkie średnie kierunku impetu.\n"
        "• <b>SMC / POC:</b> Struktura BOS/CHoCH, luki FVG oraz linia największego wolumenu (POC).\n"
        "• <b>Hurst / CHOP:</b> Siła trendu (Hurst >100% = wybicie, CHOP >61.8 = konsolidacja)."
    ),
    "pf": (
        "ℹ️ <b>LEGENDA PORTFELA CFD:</b>\n"
        "• <b>Margin:</b> Depozyt zablokowany pod pozycję (bezpieczny limit do 80% kapitału).\n"
        "• <b>TP1–TP5:</b> Kliknij <code>TP1</code> po realizacji 50% pozycji, aby strażnik przesunął SL na Break-Even."
    )
}

def get_legend_text(section_key):
    """Zwraca rozwijany opis i legendę dla danej sekcji panelu Telegrama."""
    return LEGENDS.get(section_key, "ℹ️ Brak dodatkowego opisu dla tej sekcji.")

def check_sniper_quality(side, btc_dir, kl_15m):
    """Filtr Sniper Mode: wymaga zgodnosci z reżimem BTC i odrzuca swiece z dlugim knotem (>45%)."""
    if btc_dir != 0:
        if side == "LONG" and btc_dir != 1:
            return False, "Pod prad bessy BTC"
        if side == "SHORT" and btc_dir != -1:
            return False, "Pod prad hossy BTC"
    if kl_15m and len(kl_15m.get("c", [])) >= 2:
        o, h, l, c = float(kl_15m["o"][-1]), float(kl_15m["h"][-1]), float(kl_15m["l"][-1]), float(kl_15m["c"][-1])
        rng = max(1e-9, h - l)
        opp_wick = (h - max(o, c)) if side == "LONG" else (min(o, c) - l)
        if (opp_wick / rng) > 0.45:
            return False, "Zbyt dlugi przeciwny knot (>45%)"
    return True, "SNIPER OK"

def build_action_instruction(sym, side, entry, stop, tp1, is_trig):
    """Generuje jednoznaczna instrukcje 'CO TERAZ ZROBIC' bez zbednego szumu."""
    order_t = "RYNKOWYM (MARKET)" if is_trig else f"OCZEKUJACYM (LIMIT na {entry})"
    return (
        f"👉 <b>CO TERAZ ZROBIC:</b>\n"
        f"1️⃣ Otworz <b>{sym}</b> na BitBase ({side}) zleceniem <b>{order_t}</b>.\n"
        f"2️⃣ Wpisz SL: <code>{stop}</code> (ryzyko max <b>0.5%-1.0%</b> konta).\n"
        f"3️⃣ Po dojsciu do TP1 (<code>{tp1}</code>) zamknij 50% i przesun SL na wejscie (zero ryzyka)."
    )

def sync_doctor_correlation(net_l, cnt_l, net_s, cnt_s):
    """Zapisuje wynik korelacji LONG vs SHORT do tuner_state.json i doctor_state.json."""
    short_pen = 10 if (cnt_s >= 10 and net_s < -5.0 and net_l > 0) else 0
    long_pen = 10 if (cnt_l >= 10 and net_l < -5.0 and net_s > 0) else 0
    bias = "LONG" if net_l > net_s + 5.0 else ("SHORT" if net_s > net_l + 5.0 else "BALANCED")
    state = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "long_net_r": net_l, "long_count": cnt_l,
        "short_net_r": net_s, "short_count": cnt_s,
        "direction_bias": bias,
        "short_prob_penalty": short_pen,
        "long_prob_penalty": long_pen
    }
    try:
        json.dump(state, open("doctor_state.json", "w", encoding="utf-8"), indent=2)
        if os.path.exists("tuner_state.json"):
            td = json.load(open("tuner_state.json", encoding="utf-8"))
            td["direction_bias"] = bias
            td["short_prob_penalty"] = short_pen
            td["long_prob_penalty"] = long_pen
            json.dump(td, open("tuner_state.json", "w", encoding="utf-8"), indent=2)
    except Exception:
        pass
    return state

def run_account_doctor():
    """Analizuje historie zamknietych pozycji, koreluje wyniki z Auto-Tunerem i zwraca raport."""
    rows = []
    for fn in ("cfd_live_history.json", "market_shadow_lab.json"):
        if os.path.exists(fn):
            try: rows.extend(json.load(open(fn, encoding="utf-8")))
            except Exception: pass
    closed = [r for r in rows if r.get("closed_final")]
    if not closed:
        return "🩺 <b>LEKARZ KONTA:</b> Brak zamknietych transakcji do analizy. Zbieramy pierwsze probki w Sniper Mode."
    longs = [r for r in closed if r.get("side") == "LONG"]
    shorts = [r for r in closed if r.get("side") == "SHORT"]
    net_l = round(sum(float(r.get("res_r", 0)) - 0.07 for r in longs), 2)
    net_s = round(sum(float(r.get("res_r", 0)) - 0.07 for r in shorts), 2)
    st = sync_doctor_correlation(net_l, len(longs), net_s, len(shorts))
    wicks = sum(1 for r in closed if r.get("fail_reason") == "SL_WICK_REVERSAL")
    c_btc = sum(1 for r in closed if r.get("fail_reason") == "COUNTER_BTC_FAIL")
    corr_note = f" | Korekta Auto-Tunera: <b>SHORT +{st['short_prob_penalty']} pkt</b>" if st["short_prob_penalty"] else (f" | Korekta: <b>LONG +{st['long_prob_penalty']} pkt</b>" if st["long_prob_penalty"] else "")
    advice = "Utrzymaj Sniper Mode (zgodnosc z BTC + SL 1.8x ATR)."
    if wicks >= 3: advice = "Zbyt wiele wycinan na szpilce — trzymaj szerszy SL 1.8x ATR i mniejsza dzwignie!"
    elif c_btc >= 2: advice = "Straty pochodzily z gry pod prad BTC — blokada Sniper Mode juz to odcina."
    return (
        f"🩺 <b>DIAGNOZA WYNIKOW ({len(closed)} zamknietych):</b>\n"
        f"• 🟢 LONG ({len(longs)}): <b>{net_l:+.2f}R</b> | 🔴 SHORT ({len(shorts)}): <b>{net_s:+.2f}R</b>\n"
        f"• Wyciete szpilka SL: <b>{wicks}</b> | Pod prad BTC: <b>{c_btc}</b>{corr_note}\n"
        f"💡 <b>Zalecenie:</b> {advice}"
    )


