"""Wtyczka eksportujaca aktualny stan Paper-Tradingu (KRYPTO vs TRADFI + Sprawnosc AI/Ludzka) do szyny NEXUS."""
import os
import json
from datetime import datetime
import demo_sim_mod as ds24
import paper_ai_distiller_mod as paid

def on_paper_close(trade_row, net_r):
    """Aktualizuje plik wspoldzielony dla kokpitu NEXUS (:5555) po kazdym zamknieciu pozycji."""
    try:
        eco_dir = os.path.join(os.path.expanduser("~"), ".ecosystem")
        os.makedirs(eco_dir, exist_ok=True)
        rep = ds24.get_demo_pro_report() or {}
        ai_r = paid.calc_real_combat_readiness()
        hu_r = paid.calc_human_readiness_and_history()
        out = {
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "ai_readiness_pct": ai_r.get("pct", 0),
            "human_readiness_pct": hu_r.get("human_pct", 0),
            "total_pnl": rep.get("total_pnl", 0.0),
            "win_rate": rep.get("win_rate", 0.0),
        }
        json.dump(out, open(os.path.join(eco_dir, "paper_trading_summary.json"), "w", encoding="utf-8"), indent=2)
    except Exception:
        pass

