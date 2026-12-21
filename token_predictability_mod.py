"""Rejestr tokenow o najbardziej przewidywalnym zachowaniu (365 dni historii + ciagla aktualizacja z Paper-Tradingu)."""
import os
import json
import time
from datetime import datetime
import crypto_pro as cp
import alpha_pro_mod as apm

REG_JSON = "token_predictability_registry.json"
REG_TXT = "token_predictability_ranking.txt"

def _score_token_history(sym, d):
    """Wylicza Indeks Przewidywalnosci (0-100) na podstawie 365 dni danych oraz ostatnich 60 dni."""
    c, h, l = d["c"], d["h"], d["l"]
    n = len(c)
    if n < 65:
        return None
    er_60 = abs(c[-1] - c[-60]) / max(1e-9, sum(abs(c[i] - c[i-1]) for i in range(n - 59, n)))
    er_yr = abs(c[-1] - c[0]) / max(1e-9, sum(abs(c[i] - c[i-1]) for i in range(1, n)))
    er_blend = 0.70 * er_60 + 0.30 * er_yr

    wins, trials = 0, 0
    for i in range(20, n - 5):
        atr_i = sum(h[k] - l[k] for k in range(i - 14, i)) / 14.0
        if atr_i <= 0:
            continue
        hi_14, lo_14 = max(h[i - 14:i]), min(l[i - 14:i])
        if c[i] > hi_14:
            trials += 1
            if (max(h[i+1:i+6]) - c[i]) >= 1.4 * atr_i and (c[i] - min(l[i+1:i+6])) < 1.0 * atr_i:
                wins += 1
        elif c[i] < lo_14:
            trials += 1
            if (c[i] - min(l[i+1:i+6])) >= 1.4 * atr_i and (max(h[i+1:i+6]) - c[i]) < 1.0 * atr_i:
                wins += 1
    ft_rate = (wins / trials) if trials >= 5 else 0.40

    spikes = sum(1 for i in range(1, n) if abs(c[i] - c[i-1]) / max(1e-9, c[i-1]) > 0.18)
    spike_pen = min(20.0, spikes * 2.5)

    live_bonus = 0.0
    if os.path.exists("paper_trading_learning_log.txt"):
        txt = open("paper_trading_learning_log.txt", encoding="utf-8", errors="ignore").read()
        sym_lines = [ln for ln in txt.splitlines() if f"| {sym} " in ln and "TRADE_CLOSED" in ln]
        if sym_lines:
            pos_cnt = sum(1 for ln in sym_lines if "PnL=+" in ln)
            live_bonus = ((pos_cnt / len(sym_lines)) - 0.50) * 20.0

    raw_score = (er_blend * 110.0) + (ft_rate * 65.0) + (5.0 if n >= 250 else 0.0) - spike_pen + live_bonus
    return {
        "symbol": sym,
        "days": n,
        "score": round(max(10.0, min(99.0, raw_score)), 1),
        "follow_through_pct": round(ft_rate * 100.0, 1),
        "efficiency_pct": round(er_blend * 100.0, 1),
        "spikes": spikes,
        "live_bonus": round(live_bonus, 1)
    }

def build_predictability_registry(max_symbols=120):
    """Buduje i aktualizuje pelny rejestr przewidywalnosci tokenow (365d + live)."""
    import sys
    syms = apm.get_cfd_top60_symbols()[:max_symbols]
    tot = max(1, len(syms))
    t0 = time.time()
    results = []
    for idx, sym in enumerate(syms, 1):
        pct = int(idx * 100 / tot)
        eta = max(0, int((tot - idx) * ((time.time() - t0) / idx)))
        bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
        sys.stdout.write(f"\r🔬 Profilowanie 365D: [{bar}] {pct:3d}% ({idx}/{tot}) | ETA ~{eta}s   ")
        sys.stdout.flush()
        hist = cp.fetch_klines("BITGET", sym, "1d", 365)
        if hist and hist.get("c"):
            scored = _score_token_history(sym, hist)
            if scored:
                results.append(scored)
        time.sleep(0.06)
    results.sort(key=lambda x: -x["score"])
    payload = {"updated": datetime.now().strftime("%Y-%m-%d %H:%M"), "count": len(results), "ranking": results}
    json.dump(payload, open(REG_JSON, "w", encoding="utf-8"), indent=2)
    lines = [f"=== REJESTR PRZEWIDYWALNOSCI TOKENOW (365D + CONTINUOUS LEARNING) | {payload['updated']} ===\n"]
    for i, item in enumerate(results, 1):
        lines.append(f"{i:3d}. {item['symbol']:<14} | Score: {item['score']:5.1f}/100 | FollowThrough: {item['follow_through_pct']:4.1f}% | TrendEff: {item['efficiency_pct']:4.1f}% | Dni: {item['days']} | Szpilki: {item['spikes']}")
    open(REG_TXT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"\r✅ Zbudowano rejestr dla {len(results)} tokenów w {round(time.time()-t0, 1)}s!                    ", flush=True)
    return payload

_MEM_CACHE = {"ts": 0.0, "syms": []}

def get_top_predictable_symbols(limit=45):
    """Zwraca liste najbardziej przewidywalnych par z pamieci RAM (odswiezana co 10 min)."""
    now = time.time()
    if _MEM_CACHE["syms"] and (now - _MEM_CACHE["ts"]) < 600:
        return _MEM_CACHE["syms"][:limit]
    if os.path.exists(REG_JSON):
        try:
            data = json.load(open(REG_JSON, encoding="utf-8"))
            _MEM_CACHE["syms"] = [x["symbol"] for x in data.get("ranking", [])]
            _MEM_CACHE["ts"] = now
            return _MEM_CACHE["syms"][:limit]
        except Exception:
            pass
    return []
