"""Moduł formatowania kart sygnałowych PRO: pozycjonowanie pod stałe ryzyko, Break-Even i Bateria Kryteriów."""
import json, os

FEE_ROUNDTRIP = 0.0012

def calc_position_and_be(entry, sl, side, capital=200.0, risk_pct=1.5, lev=10):
    """Wylicza liczbę sztuk, margin, cenę Break-Even z prowizją oraz próg alarmowy +0.5R."""
    risk_usd = round(capital * (risk_pct / 100.0), 2)
    dist = abs(entry - sl)
    if dist <= 0 or entry <= 0:
        return {"qty": 0.0, "marg": 0.0, "be_price": entry, "alarm_05r": entry, "risk_usd": risk_usd}
    qty = risk_usd / dist
    marg = (qty * entry) / max(1, lev)
    if side == "LONG":
        be_price, alarm_05r = entry * (1.0 + FEE_ROUNDTRIP), entry + 0.5 * dist
    else:
        be_price, alarm_05r = entry * (1.0 - FEE_ROUNDTRIP), entry - 0.5 * dist
    return {"qty": qty, "marg": marg, "be_price": be_price, "alarm_05r": alarm_05r, "risk_usd": risk_usd}

def fmt_p(val):
    """Formatuje cenę zgodnie z jej rzędem wielkości."""
    if val >= 100: return f"{val:.2f}"
    if val >= 1: return f"{val:.4f}"
    return f"{val:.6f}"

def build_criteria_battery(mtf_cnt=3, btc_ok=True, mom_ok=True, vol_ok=True, ob_ok=True, ent_ok=True, sl_ok=True, sess_ok=True):
    """Buduje graficzną baterię 8 kryteriów jakości setupu i szczegółowy opis."""
    checks = [
        ("1. MTF (1H/4H/1D)", mtf_cnt >= 3, "🟩" if mtf_cnt >= 3 else ("🟨" if mtf_cnt == 2 else "⬛")),
        ("2. Rezim BTC", btc_ok, "🟩" if btc_ok else "🟨"),
        ("3. Momentum / MACD", mom_ok, "🟩" if mom_ok else "⬛"),
        ("4. Wolumen & Plynnosc", vol_ok, "🟩" if vol_ok else "🟨"),
        ("5. Orderbook / Whale", ob_ok, "🟦" if ob_ok else "⬛"),
        ("6. Entropia / Szum", ent_ok, "🟦" if ent_ok else "🟨"),
        ("7. Bufor SL / ATR", sl_ok, "🟩" if sl_ok else "⬛"),
        ("8. Okno Sesyjne", sess_ok, "🟩" if sess_ok else "🟨"),
    ]
    score = sum(1 for _, ok, _ in checks if ok)
    icons = "".join(c[2] for c in checks)
    bar = f"[{icons[:3]} {icons[3:6]} {icons[6:]}]"
    lines = [f"{c[2]} {c[0]}: {'TAK' if c[1] else 'SLABIEJ'}" for c in checks]
    return score, bar, "\n".join(lines)

def format_pro_card_extras(sym, side, entry, sl, mtf_cnt=3, btc_regime=0, hour=12, capital=200.0, risk_pct=1.5, lev=10):
    """Generuje blok parametrów pozycji, Break-Even i jakości do karty Telegrama oraz zapisuje cache kryteriów."""
    pos = calc_position_and_be(entry, sl, side, capital, risk_pct, lev)
    btc_ok = (side == "LONG" and btc_regime >= 0) or (side == "SHORT" and btc_regime <= 0)
    sess_ok = not (8 <= hour <= 13)
    score, bar, details = build_criteria_battery(mtf_cnt=mtf_cnt, btc_ok=btc_ok, sess_ok=sess_ok)

    cache_p = os.path.join(os.getcwd(), "criteria_cache.json")
    try:
        cdata = json.load(open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else {}
    except Exception:
        cdata = {}
    cdata[sym] = f"📋 <b>KRYTERIA JAKOŚCI ({sym} {side}) — {score}/8</b>\n{details}\n\n💡 <i>Stale ryzyko: ${pos['risk_usd']:.2f} | Wolumen: {pos['qty']:.2f} szt.</i>"
    try:
        json.dump(cdata, open(cache_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass

    q_str = f"{pos['qty']:.1f}" if pos['qty'] >= 10 else f"{pos['qty']:.3f}"
    return (
        f"\n📊 <b>Jakość: {score}/8</b> <code>{bar}</code>\n"
        f"⚖️ <b>Pozycja (ryzyko ${pos['risk_usd']:.2f}):</b> <code>{q_str} szt.</code> | <b>MARG:</b> <code>${pos['marg']:.2f}</code> ({lev}x)\n"
        f"🛡️ <b>BE (z prowizją):</b> <code>{fmt_p(pos['be_price'])}</code> | 🔔 <b>Alarm +0.5R:</b> <code>{fmt_p(pos['alarm_05r'])}</code>"
    )


def calc_bitbase_3usd_plan(symbol, side, entry, stop, risk_usd=3.0, lev=10):
    """Wylicza kompletny plan BitBase Futures (Wejscie, Sztuki pod stale ryzyko, SL, TP1-TP3, Marg)."""
    en, sl = float(entry), float(stop)
    sd = abs(en - sl) or (en * 0.015)
    td = 1 if str(side).upper() == "LONG" else -1
    qty_raw = float(risk_usd) / sd
    qty = round(qty_raw, 1) if qty_raw >= 10 else round(qty_raw, 3)
    marg = round((qty_raw * en) / max(1, int(lev)), 2)
    return {
        "symbol": str(symbol).upper(),
        "side": "LONG" if td == 1 else "SHORT",
        "entry": round(en, 6),
        "sl": round(sl, 6),
        "tp1": round(en + td * sd * 0.75, 6),
        "tp2": round(en + td * sd * 1.50, 6),
        "tp3": round(en + td * sd * 2.50, 6),
        "qty": qty,
        "lev": int(lev),
        "marg": marg,
        "risk_usd": float(risk_usd)
    }


