"""Dedicated scanner for TradFi assets (Commodities, Indices/ETFs, Tech/AI & Crypto-Equities) tailored to market-hours microstructure."""
import json
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

def _scan_one_tradfi(args):
    """Evaluates one non-crypto contract using TradFi-adapted volatility and gap tolerances."""
    cp_mod, acm_mod, item = args
    sym = item.get("symbol", "")
    price = float(item.get("price", 0) or 0)
    if not sym or price <= 0:
        return None
    _, cat_name, desc_pl = acm_mod.classify_symbol(sym)
    h4 = cp_mod.fetch_klines("BITGET", sym, "4h", 70)
    h1 = cp_mod.fetch_klines("BITGET", sym, "1h", 120)
    if not h4 or not h1 or len(h1.get("c", [])) < 55:
        return None
    td4 = cp_mod.get_trend(h4["c"])
    td1 = cp_mod.get_trend(h1["c"])
    td = td1 if td1 != 0 else (td4 if td4 != 0 else (-1 if h1["c"][-1] < h1["c"][-6] else 1))
    i = len(h1["c"]) - 1
    atr_val = cp_mod.atr(h1["h"], h1["l"], h1["c"])[i]
    if atr_val <= 0:
        return None
    lvl = max(h1["h"][i - 48:i]) if td == 1 else min(h1["l"][i - 48:i])
    dist_atr = (lvl - price) / atr_val if td == 1 else (price - lvl) / atr_val
    eta_str, mom = cp_mod.analyze_trajectory(h1["c"], lvl, td, atr_val)
    side = "LONG" if td == 1 else "SHORT"
    prob = 58
    if td1 == td4 and td1 != 0:
        prob += 12
    if -1.5 <= dist_atr <= 1.8:
        prob += 10
        status = "GOTOWY"
    elif dist_atr < -1.5:
        status = "WYBICIE"
    else:
        status = "RADAR"
    entry = price if status == "WYBICIE" else lvl
    stop_d = max(1.35 * atr_val, entry * 0.008)
    stop = round(entry - td * stop_d, 4)
    tp1 = round(entry + td * 1.5 * stop_d, 4)
    return {
        "symbol": sym,
        "category": cat_name,
        "desc": desc_pl,
        "side": side,
        "status": status,
        "win_prob": min(92, prob),
        "price": price,
        "entry": round(entry, 4),
        "stop": stop,
        "tp1": tp1,
        "dist_atr": round(dist_atr, 2),
        "eta_str": eta_str,
        "mom": mom,
    }

def run_tradfi_dedicated_scan(cp_mod, acm_mod):
    """Scans all TradFi assets separately and returns a clean categorized Telegram report."""
    if not os.path.exists("tradfi_markets_xray.json"):
        cp_mod.get_market_meta("BITGET", 100)
    if not os.path.exists("tradfi_markets_xray.json"):
        return "⚠️ Brak danych rynków tradycyjnych (uruchom najpierw skan główny)."
    data = json.load(open("tradfi_markets_xray.json", encoding="utf-8"))
    cats = data.get("categories", {})
    all_items = [it for rows in cats.values() for it in rows][:28]
    if not all_items:
        return "🏛️ Brak aktywnych kontraktów TradFi powyżej 15M USDT obrotu."
    results = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for res in pool.map(_scan_one_tradfi, [(cp_mod, acm_mod, it) for it in all_items]):
            if res:
                results.append(res)
    grouped = {}
    for r in results:
        grouped.setdefault(r["category"], []).append(r)
    lines = [f"🏛️ <b>SKAN RYNKÓW TRADYCYJNYCH & MAKRO</b> ({len(results)} aktywów)\n<i>(Osobny silnik dopasowany do luk sesyjnych i zmienności TradFi)</i>"]
    order = ["SUROWCE & METALE", "INDEKSY & ETF-Y", "TECH & AI (AKCJE)", "KRYPTO-SPOLKI & INNE", "POZOSTALE AKTYWA / ETF"]
    for cat in order:
        rows = sorted(grouped.get(cat, []), key=lambda x: (-x["win_prob"], abs(x["dist_atr"])))
        if not rows:
            continue
        lines.append(f"\n📂 <b>{cat} ({len(rows)}):</b>")
        for r in rows[:6]:
            s = r["symbol"].replace("USDT", "")
            ic = "🟢" if r["side"] == "LONG" else "🔴"
            lines.append(
                f"{ic} <b>{s}</b> (<i>{r['desc']}</i>) | {r['side']} [{r['status']} {r['win_prob']}%]\n"
                f"   Cena: <code>{r['price']}</code> | Wej: <code>{r['entry']}</code> | SL: <code>{r['stop']}</code> | TP1: <code>{r['tp1']}</code> | {r['dist_atr']:+.1f}A ({r['eta_str']})"
            )
    return "\n".join(lines)


