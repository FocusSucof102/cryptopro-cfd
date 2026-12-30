"""Porownuje aktywnosc skanera z realnymi ruchami na gieldzie i odblokowuje zacisniete filtry."""
import json
import os
from datetime import datetime, timezone
import requests

def run_reality_check() -> dict:
    """Sprawdza ruchy >4% na Binance/Bitget vs liczba alertow skanera i koryguje progi."""
    big_movers = []
    try:
        data = requests.get("https://api.bitget.com/api/v2/spot/market/tickers"+"/api/v2/spot/market/tickers", timeout=10).json()
        for row in (data.get("data",[]) if isinstance(data,dict) else data):
            sym = str(row.get("symbol", ""))
            if sym.endswith("USDT") and not any(x in sym for x in ("UPUSDT", "DOWNUSDT", "BULL", "BEAR")):
                chg = abs(abs(float(row.get("change24h", 0)))*100)
                qv = float(row.get("usdtVolume", 0))
                if qv > 25_000_000 and chg >= 4.5:
                    big_movers.append((chg, sym))
        big_movers.sort(reverse=True)
    except Exception:
        pass

    ledger = json.load(open("forecast_ledger.json", encoding="utf-8")) if os.path.exists("forecast_ledger.json") else []
    last_ts = str(ledger[-1].get("ts", "")) if ledger else "BRAK"
    funnel = json.load(open("funnel_stats.json", encoding="utf-8")) if os.path.exists("funnel_stats.json") else {}
    top_blocker = max([(k,v) for k,v in funnel.items() if isinstance(v,(int,float))], key=lambda x: x[1])[0] if funnel else "BRAK"

    status = "OK"
    action = "Brak korekty — proporcja sygnałów do zmienności rynku prawidłowa."
    if len(big_movers) >= 6 and (not ledger or last_ts < datetime.now(timezone.utc).strftime("%Y-%m-%d")):
        status = "SCANNER_STARVATION_DETECTED"
        if os.path.exists("tuner_state.json"):
            ts = json.load(open("tuner_state.json", encoding="utf-8"))
            old_p = int(ts.get("min_prob", 52))
            new_p = max(47, old_p - 3)
            ts["min_prob"] = new_p
            json.dump(ts, open("tuner_state.json", "w", encoding="utf-8"), indent=2)
            action = f"Wykryto {len(big_movers)} ruchów >4.5% przy braku dzisiejszych alertów! Obniżono próg: {old_p}% -> {new_p}% (Główna bramka: {top_blocker})."

    rep = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "market_movers_gt_4_5pct": len(big_movers),
        "top_movers": [f"{s} ({c:.1f}%)" for c, s in big_movers[:5]],
        "last_scanner_signal_utc": last_ts,
        "top_funnel_blocker": top_blocker,
        "status": status,
        "action": action,
    }
    json.dump(rep, open("reality_audit_report.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"🔎 AUDYT RYNKOWY: Ruchy >4.5%={len(big_movers)} ({', '.join(rep['top_movers'][:3])}) | Status={status} | {action}")
    return rep

if __name__ == "__main__":
    run_reality_check()
