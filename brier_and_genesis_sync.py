"""Wtyczka Przemyslu Infinity: Kalibracja Brier Score (uczciwosc prognoz) oraz odbior bazy wyprzedzajacej z GENESIS."""
import os
import re
import json
from datetime import datetime
import crypto_pro as cp

GENESIS_FUT_FILE = os.path.join(os.path.expanduser("~"), ".ecosystem", "genesis_future_db.json")
BRIER_FILE = "brier_calibration_state.json"

def compute_brier_calibration():
    """Wylicza Brier Score (0.00 = idealna prognoza, 0.25 = losowosc) na bazie zamknietych pozycji."""
    log_p = "paper_trading_learning_log.txt"
    if not os.path.exists(log_p):
        return {"brier": None, "n": 0, "verdict": "⏳ Zbieranie próbek do Brier Score"}
    sq_errors, probs, outcomes = [], [], []
    for ln in open(log_p, encoding="utf-8", errors="ignore"):
        if "SELL_CLOSE" not in ln:
            continue
        mp_prob = re.search(r"Prob=([0-9]+)%", ln)
        p_est = (float(mp_prob.group(1)) / 100.0) if mp_prob else 0.75
        is_win = 1.0 if ("Wynik=+" in ln) else 0.0
        sq_errors.append((p_est - is_win) ** 2)
        probs.append(p_est)
        outcomes.append(is_win)
    n = len(sq_errors)
    if n < 5:
        return {"brier": None, "n": n, "verdict": f"⏳ Próba {n}/5 (potrzeba min. 5 zamknięć)"}
    brier = round(sum(sq_errors) / n, 4)
    avg_pred = round((sum(probs) / n) * 100.0, 1)
    avg_real = round((sum(outcomes) / n) * 100.0, 1)
    verdict = "🟢 WYSOKA PRECYZJA" if brier <= 0.18 else ("🟡 UMIARKOWANA" if brier <= 0.24 else "🔴 MODEL ZBYT PEWNY SIEBIE")
    res = {"brier": brier, "n": n, "avg_pred_pct": avg_pred, "avg_real_pct": avg_real, "verdict": verdict, "updated": datetime.now().strftime("%Y-%m-%d %H:%M")}
    json.dump(res, open(BRIER_FILE, "w", encoding="utf-8"), indent=2)
    return res

def read_genesis_future_signal():
    """Odczytuje wskazniki wyprzedzajace z hurtowni danych GENESIS."""
    if os.path.exists(GENESIS_FUT_FILE):
        try:
            return json.load(open(GENESIS_FUT_FILE, encoding="utf-8"))
        except Exception:
            pass
    return {"recommended_bias": "ADAPTIVE", "month_end_opex_window": False}

def on_paper_close(trade_row, net_r):
    """Przelicza Brier Score po kazdym zamknieciu pozycji."""
    compute_brier_calibration()

def on_tg_command(cmd, args, cid, tok):
    """Wyswietla uczciwosc prognoz (Brier Score) oraz stan bazy wyprzedzajacej GENESIS pod komenda /brier."""
    if cmd == "/brier":
        br = compute_brier_calibration()
        gf = read_genesis_future_signal()
        if br.get("brier") is None:
            b_txt = br.get("verdict", "Brak danych")
        else:
            b_txt = (
                f"Wynik Brier Score: <b>{br['brier']}</b> ({br['verdict']})\n"
                f"• Deklarowana szansa: <b>{br['avg_pred_pct']}%</b> vs Realne trafienia: <b>{br['avg_real_pct']}%</b> ({br['n']} prób)"
            )
        cp.send_telegram(
            f"🎯 <b>KALIBRACJA PREDYKCJI (BRIER SCORE) &amp; GENESIS</b>\n"
            f"{b_txt}\n\n"
            f"⚛️ <b>Baza Przyszłości GENESIS:</b>\n"
            f"• Tryb wyprzedzający: <b>{gf.get('recommended_bias', 'ADAPTIVE')}</b>\n"
            f"• Okno wygasania opcji (OPEX): <b>{'TAK (Ostrożnie)' if gf.get('month_end_opex_window') else 'NIE'}</b>"
        )
        return True
    return False

