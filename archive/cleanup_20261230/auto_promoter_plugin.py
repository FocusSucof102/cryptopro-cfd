"""Wtyczka Przemyslu Infinity: Automatyczna promocja zwycieskiego wariantu z Laboratorium Hipotez po 50 probach."""
import os
import json
from datetime import datetime
import crypto_pro as cp

HYP_FILE = "hypothesis_evolution.json"
PROMO_FILE = "promoted_strategy_params.json"

def on_paper_close(trade_row, net_r):
    """Sprawdza czy lider ewolucji osiagnal 50+ prob i przewage > +2.0R; jesli tak, promuje jego parametry."""
    if not os.path.exists(HYP_FILE):
        return
    try:
        st = json.load(open(HYP_FILE, encoding="utf-8"))
        cycles = int(st.get("cycles", 0))
        if cycles < 50:
            return
        variants = st.get("variants", {})
        if not variants:
            return
        best_name, best_r = max(variants.items(), key=lambda x: x[1])
        if best_r <= 2.0:
            return
        prev = json.load(open(PROMO_FILE, encoding="utf-8")) if os.path.exists(PROMO_FILE) else {}
        if prev.get("active_champion") == best_name:
            return
        mapping = {
            "STRICT_SL_0.8x": {"sl_mult": 0.85, "tp1_r": 0.75},
            "WIDE_SL_1.3x": {"sl_mult": 1.35, "tp1_r": 0.75},
            "FAST_SCALP_1.2R": {"sl_mult": 1.00, "tp1_r": 0.65},
            "RUNNER_3.5R": {"sl_mult": 1.10, "tp1_r": 0.90},
        }
        params = mapping.get(best_name, {"sl_mult": 1.0, "tp1_r": 0.75})
        payload = {
            "active_champion": best_name,
            "cycles": cycles,
            "net_r": best_r,
            "params": params,
            "promoted_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        json.dump(payload, open(PROMO_FILE, "w", encoding="utf-8"), indent=2)
        cp.send_telegram(
            f"🏆♾️ <b>AUTOPROMOCJA STRATEGII AI!</b>\n"
            f"Po <b>{cycles}</b> cyklach zwyciężył wariant: <b>{best_name}</b> (<code>{best_r:+.2f}R</code>)\n"
            f"⚙️ Nowe parametry aktywne: SL <b>{params['sl_mult']}x</b> | TP1 <b>{params['tp1_r']}R</b>"
        )
    except Exception:
        pass

