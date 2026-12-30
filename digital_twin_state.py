"""Agregator Cyfrowego Blizniaka NEXUS (:5555) — laczy metryki Mercuriusa, Genesisa i Viatora."""
import os, json

def get_digital_twin_snapshot():
    """Odczytuje aktualny stan wszystkich 3 niezaleznych programow z szyny ~/.ecosystem/."""
    eco = os.path.join(os.path.expanduser("~"), ".ecosystem")
    def _rd(fn, default):
        p = os.path.join(eco, fn)
        if os.path.exists(p):
            try: return json.load(open(p, encoding="utf-8"))
            except Exception: pass
        return default
    return {
        "mercurius_paper": _rd("paper_trading_summary.json", {"ai_readiness_pct": 0, "human_readiness_pct": 0, "total_pnl": 0.0}),
        "genesis_future": _rd("genesis_future_db.json", {"recommended_bias": "ADAPTIVE"}),
        "genesis_regions": _rd("region_safety_bridge.json", {"regions": {}}),
        "causal_memory": _rd("causal_memory.json", {"champion": "BASE", "nodes": {}}),
        "alerts_feed": _rd("nexus_alerts_feed.json", [])[-8:]
    }


