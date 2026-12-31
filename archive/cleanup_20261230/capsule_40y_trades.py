"""Wtyczka archiwizacji 100-letniej wynikow transakcji Mercuriusa (W3C-PROV-O / FAIR / SHA3-512)."""
import os
import sys

def on_trade_closed(ctx: dict) -> None:
    """Zapisuje zamknieta transakcje Paper-Tradingu jako samoopisujaca sie kapsule 100-letnia."""
    try:
        omnia_dir = os.path.expanduser("~/omnia")
        if omnia_dir not in sys.path:
            sys.path.insert(0, omnia_dir)
        from scientific_capsule_40y import append_scientific_capsule
        r_mult = float(ctx.get("r_mult", 0.0))
        strat = str(ctx.get("strategy", "UNKNOWN"))
        sym = str(ctx.get("symbol", "UNKNOWN"))
        append_scientific_capsule(
            archive_name="mercurius_trades_40y",
            domain="MERCURIUS_CFD_QUANT",
            series_id=f"strat_{strat}",
            co_mierzy="Zrealizowany zwrot z transakcji kryptowalutowej w jednostkach ryzyka R oraz USD",
            jednostka_si="wielokrotność ryzyka początkowego [R] oraz dolar amerykański [USD]",
            punkt_odniesienia="Punkt zerowy (Break-Even) = 0.00R; pełny Stop-Loss = -1.00R; próg rentowności > +0.35R",
            jak_mierzy="Symulacja realizacji zlecenia z uwzględnieniem poślizgu, prowizji Maker/Taker i finansowania 8h",
            skad_dane=f"Bybit / Binance Futures Perps (para: {sym}, strategia: {strat})",
            primary_value=r_mult,
            payload=dict(ctx),
            ambient_context={"regime": ctx.get("regime", "UNKNOWN"), "prob_pct": ctx.get("prob", 50)},
        )
    except Exception:
        pass

