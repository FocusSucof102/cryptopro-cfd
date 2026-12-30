"""Destylator wiedzy z Paper-Tradingu: Auto-Kalibrator SL/TP (MFE/MAE), Reguly AI oraz Czarna Lista 72H."""
import os
import re
import json
import time
from datetime import datetime

LOG_TXT = "paper_trading_learning_log.txt"
RULES_JSON = "learned_ai_rules.json"
BL72_JSON = "auto_blacklist_72h.json"

def distill_paper_knowledge():
    """Analizuje paper_trading_learning_log.txt i aktualizuje kalibracje SL/TP, reguly AI oraz Czarna Liste 72H."""
    if not os.path.exists(LOG_TXT):
        return {"ok": False, "msg": "Brak pliku paper_trading_learning_log.txt"}
    lines = [ln for ln in open(LOG_TXT, encoding="utf-8", errors="ignore") if "SELL_CLOSE" in ln]
    if not lines:
        return {"ok": False, "msg": "Brak zamknietych pozycji do destylacji"}

    near_miss_sl, near_miss_tp1 = 0, 0
    ctx_stats, sym_streaks = {}, {}

    cutoff_14d = datetime.now().timestamp() - (14 * 86400)
    for ln in lines:
        _w_rec = 4.0
        _mts = re.search(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]", ln)
        if _mts:
            try:
                if datetime.strptime(_mts.group(1), "%Y-%m-%d %H:%M:%S").timestamp() < cutoff_14d:
                    _w_rec = 1.0
            except Exception:
                pass
        ms = re.search(r"\| ([A-Z0-9]+) (LONG|SHORT)", ln)
        mmx = re.search(r"MaxZysk=([+-]?[0-9.]+)R", ln)
        mmn = re.search(r"MaxObsuwa=([+-]?[0-9.]+)R", ln)
        mses = re.search(r"Sesja=([A-Z_]+)", ln)
        mbtc = re.search(r"BTC=([+-]?[0-9]+)", ln)
        is_win = ("Wynik=+" in ln)

        mfe = float(mmx.group(1)) if mmx else 0.0
        mae = float(mmn.group(1)) if mmn else 0.0

        # 1. Wykrywanie wycinki o wlos przed zyskiem oraz niedolotow do TP1
        if not is_win and mfe >= 0.45 and mae <= -0.95:
            near_miss_sl += _w_rec
        if not is_win and 0.55 <= mfe < 0.75:
            near_miss_tp1 += _w_rec

        # 2. Statystyka kontekstu (Sesja + BTC + Kierunek)
        if ms and mses and mbtc:
            key = f"{mses.group(1)}|BTC:{mbtc.group(1)}|{ms.group(2)}"
            st = ctx_stats.get(key, [0, 0])
            st[0] += (_w_rec if is_win else 0.0)
            st[1] += _w_rec
            ctx_stats[key] = st

        # 3. Seria 3 SL z rzedu dla konkretnego tokena -> Czarna Lista 72H
        if ms:
            sym = ms.group(1)
            sym_streaks[sym] = 0 if is_win else (sym_streaks.get(sym, 0) + 1)

    now_ts = int(time.time())
    bl_data = json.load(open(BL72_JSON, encoding="utf-8")) if os.path.exists(BL72_JSON) else {}
    bl_data = {k: v for k, v in bl_data.items() if int(v.get("until", 0)) > now_ts}
    for sym, streak in sym_streaks.items():
        if streak >= 3:
            bl_data[sym] = {"until": now_ts + 259200, "reason": f"3 SL z rzedu w Paper-Tradingu ({datetime.now().strftime('%d.%m %H:%M')})"}
    json.dump(bl_data, open(BL72_JSON, "w", encoding="utf-8"), indent=2)

    blocked_ctx = [k for k, (w, tot) in ctx_stats.items() if tot >= 4 and (w / tot) < 0.28]
    sl_mult = 1.45 if near_miss_sl >= 3 else 1.35
    tp1_r = 0.65 if near_miss_tp1 >= 3 else 0.75

    rules = {
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "analyzed_trades": len(lines),
        "recommended_sl_mult": sl_mult,
        "recommended_tp1_r": tp1_r,
        "blocked_contexts": blocked_ctx,
        "blacklist_72h_count": len(bl_data)
    }
    json.dump(rules, open(RULES_JSON, "w", encoding="utf-8"), indent=2)
    return {"ok": True, "rules": rules}

def is_blocked_by_paper_ai(symbol, side, hour, btc_dir):
    """Sprawdza czy symbol jest na Czarnej Liscie 72H lub czy kontekst zostal zablokowany przez Nocnego Trenera AI."""
    now_ts = int(time.time())
    if os.path.exists(BL72_JSON):
        try:
            bl = json.load(open(BL72_JSON, encoding="utf-8"))
            if int(bl.get(str(symbol).upper(), {}).get("until", 0)) > now_ts:
                return True, "Czarna Lista 72H (3 SL w Paper-Tradingu)"
        except Exception:
            pass
    if os.path.exists(RULES_JSON):
        try:
            rl = json.load(open(RULES_JSON, encoding="utf-8"))
            ses = "NOC_US" if 20 <= int(hour) <= 23 else ("NY" if 14 <= int(hour) < 20 else ("LONDYN" if 8 <= int(hour) < 14 else "AZJA"))
            ctx_k = f"{ses}|BTC:{int(btc_dir):+d}|{str(side).upper()}"
            if ctx_k in rl.get("blocked_contexts", []):
                return True, f"Nocny Trener AI zablokowal kontekst ({ctx_k})"
        except Exception:
            pass
    return False, ""


def build_weekly_evolution_report():
    """Generuje tygodniowe podsumowanie ewolucji strategii, par i kalibracji SL/TP."""
    res = distill_paper_knowledge()
    r = res.get("rules", {})
    ghost_hits = 0
    if os.path.exists(LOG_TXT):
        ghost_hits = open(LOG_TXT, encoding="utf-8", errors="ignore").read().count("TOO_TIGHT_SL")
    return (
        f"🗓️ <b>TYGODNIOWY RAPORT EWOLUCJI AI (ROLLING 14D)</b>\n"
        f"• Przeanalizowane zamknięcia: <b>{r.get('analyzed_trades', 0)}</b>\n"
        f"• Kalibracja SL: <b>{r.get('recommended_sl_mult', 1.35)}x</b> | TP1: <b>{r.get('recommended_tp1_r', 0.75)}R</b>\n"
        f"• Wykryte wycinki zbyt ciasnego SL (Ghost 1H): <b>{ghost_hits}</b>\n"
        f"• Zablokowane konteksty AI: <b>{len(r.get('blocked_contexts', []))}</b> | Czarna Lista 72H: <b>{r.get('blacklist_72h_count', 0)}</b>"
    )


def calc_real_combat_readiness():
    """Wylicza realny procent gotowosci do gry na zywo (0-100%) na bazie 4 twardych kryteriow."""
    import re
    if not os.path.exists(LOG_TXT):
        return {"pct": 0, "trades": 0, "target_trades": 300, "net_usd": 0.0, "wr": 0.0, "verdict": "🔴 ZBIERANIE DANYCH (0/300)"}
    lines = [ln for ln in open(LOG_TXT, encoding="utf-8", errors="ignore") if "SELL_CLOSE" in ln]
    n = len(lines)
    if n == 0:
        return {"pct": 0, "trades": 0, "target_trades": 300, "net_usd": 0.0, "wr": 0.0, "verdict": "🔴 ZBIERANIE DANYCH (0/300)"}
    pnls = []
    for ln in lines:
        mp = re.search(r"Wynik=([+-]?[0-9.]+)\$", ln)
        if mp:
            pnls.append(float(mp.group(1)))
    wins = sum(1 for x in pnls if x > 0)
    wr = round((wins / max(1, len(pnls))) * 100.0, 1)
    net_usd = round(sum(pnls), 2)
    gross_w = sum(x for x in pnls if x > 0)
    gross_l = abs(sum(x for x in pnls if x < 0))
    pf_val = round(gross_w / max(1.0, gross_l), 2)

    # 1. Probka (max 25 pkt za 300 zamknietych pozycji)
    p_sample = min(25.0, (n / 300.0) * 25.0)
    # 2. Rentownosc PF & netto (max 25 pkt; 0 jesli na minusie)
    p_profit = min(25.0, max(0.0, (pf_val - 1.0) * 50.0)) if net_usd > 0 else 0.0
    # 3. Skutecznosc WR (max 25 pkt za WR >= 56%)
    p_wr = min(25.0, max(0.0, ((wr - 42.0) / 14.0) * 25.0)) if net_usd > 0 else 0.0
    # 4. Stabilnosc i dojrzalosc AI (max 25 pkt)
    p_ai = min(25.0, (n / 150.0) * 25.0) if (n >= 20 and net_usd > 0) else min(10.0, (n / 150.0) * 10.0)

    tot_pct = int(round(min(100.0, p_sample + p_profit + p_wr + p_ai)))
    if tot_pct >= 85 and n >= 250 and net_usd > 0:
        verdict = "🟢 GOTOWY DO REALU (Pełna sprawność bojowa)"
    elif tot_pct >= 55 and n >= 100 and net_usd > 0:
        verdict = "🟡 WSTĘPNA GOTOWOŚĆ (Można testować mikrostawką)"
    else:
        verdict = "🔴 TRWA KALIBRACJA (Pozostań na Paper-Tradingu)"
    return {"pct": tot_pct, "trades": n, "target_trades": 300, "net_usd": net_usd, "wr": wr, "pf": pf_val, "verdict": verdict}


def calc_human_readiness_and_history():
    """Wylicza Sprawnosc Ludzka (07:30-23:30, max 3 poz. naraz, opozniona reakcja) oraz dzieli historie na Zyski/Straty."""
    import re
    if not os.path.exists(LOG_TXT):
        return {"human_pct": 0, "human_usd": 0.0, "human_wr": 0.0, "human_trades": 0, "wins": [], "losses": [], "best3": [], "worst3": []}
    wins, losses, all_t = [], [], []
    for ln in open(LOG_TXT, encoding="utf-8", errors="ignore"):
        if "SELL_CLOSE" not in ln:
            continue
        mts = re.search(r"^\[(\d{4}-\d{2}-\d{2} (\d{2}):(\d{2}):\d{2})\]", ln)
        ms = re.search(r"\| ([A-Z0-9]+) (LONG|SHORT)", ln)
        mp = re.search(r"Wynik=([+-]?[0-9.]+)\$", ln)
        mr = re.search(r"\(([+-]?[0-9.]+)R\)", ln)
        mst = re.search(r"Strat=([A-Z0-9_]+)", ln)
        mdur = re.search(r"CzasOdZakupu=([0-9.]+)m", ln)
        if not (ms and mp):
            continue
        hh = int(mts.group(2)) if mts else 12
        mm = int(mts.group(3)) if mts else 0
        pnl = float(mp.group(1))
        r_val = float(mr.group(1)) if mr else round(pnl / 25.0, 2)
        dur = float(mdur.group(1)) if mdur else 0.0
        item = {
            "ts": mts.group(1)[5:16] if mts else "",
            "hour": hh, "min": mm,
            "symbol": ms.group(1), "side": ms.group(2),
            "strat": mst.group(1) if mst else "BREAKOUT",
            "pnl": pnl, "r": r_val, "dur": dur
        }
        all_t.append(item)
        (wins if pnl > 0 else losses).append(item)

    # Realistyczny filtr ludzki: godz. 07:30-23:30, max 2 pozycje rownolegle (kolejna dopiero po zamknieciu), opozniona reakcja (-0.08R poslizgu)
    active_until, h_pnls = [], []
    for t in all_t:
        mins_day = t["hour"] * 60 + t["min"]
        if not (450 <= mins_day <= 1410):
            continue
        if t["dur"] < 10.0:
            continue
        cur_ord = (t["hour"] * 60 + t["min"])
        active_until = [end_m for end_m in active_until if end_m > cur_ord]
        if len(active_until) >= 2:
            continue
        active_until.append(cur_ord + min(480, int(t["dur"])))
        h_pnls.append(round(t["pnl"] - 1.20, 2))

    hn = len(h_pnls)
    h_usd = round(sum(h_pnls), 2)
    h_wins = sum(1 for x in h_pnls if x > 0)
    h_wr = round((h_wins / max(1, hn)) * 100.0, 1) if hn else 0.0
    h_pf = round(sum(x for x in h_pnls if x > 0) / max(1.0, abs(sum(x for x in h_pnls if x < 0))), 2) if hn else 0.0
    h_pct = int(round(min(100.0, (min(120, hn) / 120.0) * 40.0 + (max(0.0, min(25.0, (h_pf - 1.0) * 50.0)) if h_usd > 0 else 0.0) + (max(0.0, min(35.0, ((h_wr - 42.0) / 15.0) * 35.0)) if h_usd > 0 else 0.0))))

    best3 = sorted(all_t, key=lambda x: -x["pnl"])[:3]
    worst3 = sorted(all_t, key=lambda x: x["pnl"])[:3]
    return {"human_pct": h_pct, "human_usd": h_usd, "human_wr": h_wr, "human_trades": hn, "wins": wins[::-1], "losses": losses[::-1], "best3": best3, "worst3": worst3}


def get_session_profitability_ranking():
    """Zwraca ranking 4 sesji dobowych (wynik $, WR%, próby i werdykt GRAJ/UNIKAJ) z Paper-Tradingu."""
    import re
    buckets = {"AZJA (00-07)": [0.0, 0, 0], "LONDYN (08-13)": [0.0, 0, 0], "NY (14-19)": [0.0, 0, 0], "NOC_US (20-23)": [0.0, 0, 0]}
    map_k = {"AZJA": "AZJA (00-07)", "LONDYN": "LONDYN (08-13)", "NY": "NY (14-19)", "NOC_US": "NOC_US (20-23)"}
    if os.path.exists(LOG_TXT):
        for ln in open(LOG_TXT, encoding="utf-8", errors="ignore"):
            if "SELL_CLOSE" not in ln:
                continue
            ms = re.search(r"Sesja=([A-Z_]+)", ln)
            mp = re.search(r"Wynik=([+-]?[0-9.]+)\$", ln)
            if ms and mp and ms.group(1) in map_k:
                bk = map_k[ms.group(1)]
                val = float(mp.group(1))
                buckets[bk][0] = round(buckets[bk][0] + val, 2)
                buckets[bk][1] += (1 if val > 0.05 else 0)
                buckets[bk][2] += 1
    ranked = sorted(buckets.items(), key=lambda x: (-x[1][0], -x[1][2]))
    rows = []
    for name, (pnl, w, tot) in ranked:
        wr = round((w / tot) * 100.0, 1) if tot else 0.0
        tag = "🟢 GRAJ" if (tot >= 3 and pnl > 0) else ("🔴 UNIKAJ" if (tot >= 3 and pnl < 0) else "⏳ ZBIERANIE")
        rows.append({"session": name, "pnl": pnl, "wr": wr, "count": tot, "tag": tag})
    return rows


def render_session_ranking_html():
    """Zwraca gotowy blok HTML z rankingiem najbardziej oplacalnych sesji dobowych."""
    rows = get_session_profitability_ranking()
    lines = []
    for s in rows:
        col = "#3fb950" if s["pnl"] >= 0 else "#f85149"
        lines.append(f"• <b>{s['session']}</b>: <b style='color:{col}'>{s['pnl']:+.2f}$</b> | WR: <b>{s['wr']}%</b> ({s['count']} prób) → <b>{s['tag']}</b>")
    return "<br>".join(lines)


def render_session_verdict_line():
    """Zwraca zwiezly werdykt oplacalnosci sesji dobowych dla Telegrama."""
    return ", ".join(f"{s['session'].split()[0]}:{s['tag']}" for s in get_session_profitability_ranking())


