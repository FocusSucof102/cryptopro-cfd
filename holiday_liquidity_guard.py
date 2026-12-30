"""Wtyczka Kalendarza Swiatecznego i Niskiej Plynnosci: chroni kapital w swieta USA/UE i okres 23.12-02.01."""
import os
import json
from datetime import datetime

ECO_DIR = os.path.join(os.path.expanduser("~"), ".ecosystem")

def get_holiday_regime(dt=None):
    """Sprawdza czy dzis wypada swieto gieldowe lub okres niskiej plynnosci swiatecznej."""
    now = dt or datetime.now()
    m, d = now.month, now.day
    fixed_holidays = {
        (1, 1): "Nowy Rok (Giełdy zamknięte)",
        (5, 1): "Święto Pracy (UE zamknięte)",
        (7, 4): "Dzień Niepodległości USA (NYSE zamknięte)",
        (12, 24): "Wigilia (Skrócona sesja / niska płynność)",
        (12, 25): "Boże Narodzenie (Giełdy USA/UE zamknięte)",
        (12, 26): "Drugi Dzień Świąt (Niska płynność)",
        (12, 31): "Sylwester (Niska płynność instytucjonalna)",
    }
    if (m, d) in fixed_holidays:
        return {"is_holiday": True, "label": fixed_holidays[(m, d)], "block_tradfi": True, "risk_mult": 0.60, "min_vol_usd": 4000000.0}
    if (m == 12 and d >= 23) or (m == 1 and d <= 2):
        return {"is_holiday": True, "label": "Okres Świąteczno-Noworoczny (Thin Liquidity)", "block_tradfi": False, "risk_mult": 0.65, "min_vol_usd": 4500000.0}
    return {"is_holiday": False, "label": "Normalny kalendarz sesyjny", "block_tradfi": False, "risk_mult": 1.0, "min_vol_usd": 10000000.0}

def sync_holiday_to_ecosystem():
    """Zapisuje stan kalendarza swiatecznego w ~/.ecosystem/holiday_regime.json dla Mercuriusa i Nexusa."""
    os.makedirs(ECO_DIR, exist_ok=True)
    st = get_holiday_regime()
    st["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(st, open(os.path.join(ECO_DIR, "holiday_regime.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return st

def on_tg_command(cmd, args, cid, tok):
    """Wyswietla status kalendarza swiatecznego pod komenda /swieta."""
    if cmd == "/swieta":
        import crypto_pro as cp
        st = sync_holiday_to_ecosystem()
        cp.send_telegram(
            f"📅 <b>KALENDARZ PŁYNNOŚCI &amp; ŚWIĄT</b>\n"
            f"• Status: <b>{st['label']}</b>\n"
            f"• Mnożnik ryzyka: <b>{st['risk_mult']}x</b> | Próg płynności: <b>${st['min_vol_usd']/1e6:.1f}M</b>\n"
            f"• Blokada TradFi: <b>{'TAK' if st['block_tradfi'] else 'NIE'}</b>"
        )
        return True
    return False

sync_holiday_to_ecosystem()

