"""Shadow Reject Auditor: records blocked trade setups and evaluates whether each filter saved losses or missed wins."""
import json
import os
import time
from datetime import datetime

SHADOW_FILE = "shadow_rejects.jsonl"

def log_shadow_reject(symbol, side, entry, sl, tp, blocked_by):
    """Records a setup blocked by a specific filter for later 4h-24h candle verification."""
    try:
        if not entry or not sl or not tp or entry <= 0:
            return
        now = time.time()
        recent_key = f"{symbol}_{side}_{blocked_by}"
        state_p = "shadow_dedup.json"
        dedup = json.load(open(state_p, encoding="utf-8")) if os.path.exists(state_p) else {}
        if now - float(dedup.get(recent_key, 0)) < 14400:
            return
        dedup[recent_key] = now
        with open(state_p, "w", encoding="utf-8") as df:
            json.dump(dedup, df)
        rec = {
            "ts": int(now),
            "dt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": symbol,
            "side": side,
            "entry": round(float(entry), 6),
            "sl": round(float(sl), 6),
            "tp": round(float(tp), 6),
            "blocked_by": str(blocked_by),
            "status": "OPEN",
            "outcome": None,
        }
        with open(SHADOW_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    except Exception:
        pass

def evaluate_shadow_rejects(fetch_klines_fn):
    """Evaluates OPEN shadow rejects older than 4h against real 1h candles and summarizes per-filter accuracy."""
    if not os.path.exists(SHADOW_FILE):
        return "Brak danych shadow_rejects.jsonl (zbieranie w toku)."
    now = time.time()
    rows = []
    changed = False
    try:
        with open(SHADOW_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    except Exception:
        return "Blad odczytu shadow_rejects.jsonl."

    for r in rows[-150:]:
        if r.get("status") != "OPEN":
            continue
        age_h = (now - float(r.get("ts", now))) / 3600.0
        if age_h < 4.0:
            continue
        kl = fetch_klines_fn("BITBASE", r["symbol"], "1h", min(48, int(age_h) + 2))
        if not kl or not kl.get("h"):
            continue
        highs = kl["h"][-int(age_h):]
        lows = kl["l"][-int(age_h):]
        side = r.get("side", "LONG")
        sl = float(r["sl"])
        tp = float(r["tp"])
        outcome = "EXPIRED_FLAT" if age_h >= 24.0 else None
        for hi, lo in zip(highs, lows):
            if side == "LONG":
                if lo <= sl:
                    outcome = "SAVED_LOSS"
                    break
                if hi >= tp:
                    outcome = "MISSED_WIN"
                    break
            else:
                if hi >= sl:
                    outcome = "SAVED_LOSS"
                    break
                if lo <= tp:
                    outcome = "MISSED_WIN"
                    break
        if outcome:
            r["status"] = "CLOSED"
            r["outcome"] = outcome
            changed = True

    if changed:
        tmp = SHADOW_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            for r in rows[-300:]:
                f.write(json.dumps(r) + "\n")
        os.replace(tmp, SHADOW_FILE)

    stats = {}
    open_cnt = 0
    for r in rows:
        b = r.get("blocked_by", "UNKNOWN")
        stats.setdefault(b, {"SAVED_LOSS": 0, "MISSED_WIN": 0, "OPEN": 0})
        if r.get("status") == "OPEN":
            stats[b]["OPEN"] += 1
            open_cnt += 1
        elif r.get("outcome") in ("SAVED_LOSS", "MISSED_WIN"):
            stats[b][r["outcome"]] += 1

    out_lines = [f"Lacznie wpisow shadow: {len(rows)} (Oczekujace <4h: {open_cnt})"]
    for b, st in sorted(stats.items()):
        sl_c = st["SAVED_LOSS"]
        mw_c = st["MISSED_WIN"]
        tot = sl_c + mw_c
        acc = f"{(sl_c / tot * 100):.1f}%" if tot > 0 else "w trakcie"
        verdict = "ZOSTAWIC" if (tot >= 5 and sl_c >= mw_c) else ("POLUZOWAC!" if (tot >= 5 and mw_c > sl_c) else "ZBIERANIE PROBEK")
        out_lines.append(f"  - {b}: Uratowane_SL={sl_c} | Utracone_TP={mw_c} | Open={st['OPEN']} -> Skutecznosc={acc} [{verdict}]")
    return "\n".join(out_lines)


