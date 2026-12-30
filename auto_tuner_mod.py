import report_24h_mod as r24
import os, json, time, math, threading
from datetime import datetime, timezone

TUNER_FILE = "tuner_state.json"
TOURNAMENT_FILE = "evolution_tournament.json"
TOURNAMENT_STRATEGIES = (
    "CHAMPION_LIVE",
    "SNIPER_STRICT",
    "MOMENTUM_RIDER",
    "MEAN_REVERSION_FVG",
    "MUTANT_EXPLORER",
)
_TOURNAMENT_LOCK = threading.RLock()

def get_tier_label(prob):
    """Przypisuje etykiete poziomu jakosci (PLATINUM, GOLD, SILVER, BRONZE). Parametry: prob."""
    p = int(prob or 0)
    if p >= 68: return "💎 PLATINUM (68%+)"
    if p >= 60: return "🥇 GOLD (60-67%)"
    if p >= 52: return "🥈 SILVER (52-59%)"
    return "🥉 BRONZE (45-51%)"

def get_tuner_params():
    """Wczytuje aktualne nastawy wielopoziomowego Auto-Tunera z tuner_state.json."""
    default = {
        "min_prob": 58,
        "scan_floor": 45,
        "sl_mult": 1.0,
        "active_tiers": ["PLATINUM", "GOLD"],
        "last_tune_ts": 0,
        "notes": "Skan 45-100% (4 poziomy) | Alerty od 58%"
    }
    if os.path.exists(TUNER_FILE):
        try: default.update(json.load(open(TUNER_FILE, encoding="utf-8")))
        except Exception: pass
    return default

def get_all_tiers_summary():
    """Zwraca krotki raport liczby probek i wyniku netto (-0.07R) dla wszystkich 4 poziomow."""
    samples = []
    for fn in ("cfd_live_history.json", "market_shadow_lab.json"):
        if os.path.exists(fn):
            try:
                for r in json.load(open(fn, encoding="utf-8")):
                    if r.get("closed_final"): samples.append(r)
            except Exception: pass
    tiers = [("💎PLAT", 68, 100), ("🥇GOLD", 60, 67), ("🥈SILV", 52, 59), ("🥉BRON", 45, 51)]
    parts = []
    for lbl, lo, hi in tiers:
        sub = [r for r in samples if lo <= int(r.get("prob", 0)) <= hi]
        net = round(sum(float(r.get("res_r", 0)) - 0.07 for r in sub), 1)
        parts.append(f"{lbl}:{len(sub)}({net:+.1f}R)")
    return "\n".join(parts)

def run_auto_tuner(hist_file="cfd_live_history.json"):
    """Kalibruje prog alertow i bufor SL na podstawie wynikow LIVE ze wszystkich 4 poziomow. Parametry: hist_file."""
    st = get_tuner_params()
    st["scan_floor"] = 45
    now = time.time()
    if now - st.get("last_tune_ts", 0) < 1800:
        return st, None

    samples = []
    for fn in (hist_file, "market_shadow_lab.json"):
        if os.path.exists(fn):
            try:
                for r in json.load(open(fn, encoding="utf-8")):
                    if r.get("closed_final") and r.get("data_type", "LIVE_FORWARD") == "LIVE_FORWARD":
                        samples.append(r)
            except Exception: pass

    if os.path.exists("paper_trading_learning_log.txt"):
        import re as _re
        for _ln in open("paper_trading_learning_log.txt", encoding="utf-8", errors="ignore").read().splitlines()[-120:]:
            if "SELL_CLOSE" in _ln:
                _mp = _re.search(r"Prob=([0-9]+)%", _ln)
                _mr = _re.search(r"\(([+-]?[0-9.]+)R\)", _ln)
                if _mp and _mr:
                    samples.append({"prob": int(_mp.group(1)), "res_r": float(_mr.group(1)), "status": "❌ SL" if float(_mr.group(1)) < 0 else "✅ TP", "closed_final": True, "data_type": "LIVE_FORWARD"})
    bronze_live = [r for r in samples if 45 <= int(r.get("prob", 0)) <= 51]
    silver_live = [r for r in samples if 52 <= int(r.get("prob", 0)) <= 59]
    gold_live = [r for r in samples if int(r.get("prob", 0)) >= 60]
    reason = None

    if len(bronze_live) >= 10 and sum(float(r.get("res_r", 0)) - 0.07 for r in bronze_live[-20:]) > 1.0:
        st["min_prob"] = 45
        st["active_tiers"] = ["PLATINUM", "GOLD", "SILVER", "BRONZE"]
        reason = "Poziom BRONZE (45-51%) zarabia netto -> odblokowano alerty na wszystkich 4 poziomach!"
    elif len(silver_live) >= 8:
        net_silver = sum(float(r.get("res_r", 0)) - 0.07 for r in silver_live[-20:])
        if net_silver > 0.5 and st["min_prob"] > 52:
            st["min_prob"] = 52
            st["active_tiers"] = ["PLATINUM", "GOLD", "SILVER"]
            reason = f"Poziom SILVER (52-59%) zarabia netto ({net_silver:+.2f}R) -> wlaczono alerty od 52%!"
        elif net_silver < -1.0 and st["min_prob"] < 58:
            st["min_prob"] = 58
            st["active_tiers"] = ["PLATINUM", "GOLD"]
            reason = f"Poziom SILVER na minusie ({net_silver:+.2f}R) -> alerty tylko PLATINUM/GOLD (58%+)"

    if len(gold_live) >= 6:
        sample = gold_live[-15:]
        sl_hits = sum(1 for r in sample if str(r.get("status", "")) == "❌ SL")
        if sl_hits / len(sample) > 0.65 and st["sl_mult"] < 1.35:
            st["sl_mult"] = round(min(1.35, st["sl_mult"] + 0.08), 2)
            reason = f"Wysoki odsetek SL ({sl_hits}/{len(sample)}) -> bufor SL {st['sl_mult']}x"

    st["last_tune_ts"] = now
    if reason:
        st["notes"] = f"[{datetime.now().strftime('%d.%m %H:%M')}] {reason}"
        r24.log_ai_decision("AutoTuner", f"min_prob={st['min_prob']}%, sl_mult={st['sl_mult']}x", reason, st["active_tiers"])
    json.dump(st, open(TUNER_FILE, "w", encoding="utf-8"), indent=2)
    return st, reason


def _empty_tournament_state():
    """Creates the initial persistent state for the five virtual strategy competitors."""
    return {
        "schema_version": 1,
        "updated_at_utc": "",
        "leader": "CHAMPION_LIVE",
        "active_weights": {name: 1.0 for name in TOURNAMENT_STRATEGIES},
        "last_prices": {},
        "strategies": {
            name: {
                "open_positions": {},
                "closed_trades": [],
                "resolved_count": 0,
                "net_r": 0.0,
                "weighted_net_r": 0.0,
            }
            for name in TOURNAMENT_STRATEGIES
        },
    }


def _tournament_strategy_side(strategy_name, candidate, side, win_prob):
    """Applies each competitor's signal rules and returns its virtual trade direction."""
    try:
        adx_value = float(candidate.get("adx", 0.0) or 0.0)
        distance_atr = float(candidate.get("dist_atr", 0.0) or 0.0)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(adx_value) or not math.isfinite(distance_atr):
        return None
    is_triggered = bool(candidate.get("is_trig", False))
    source = str(candidate.get("source", "")).upper()
    if strategy_name == "CHAMPION_LIVE" and win_prob < 60.0:
        return None
    if strategy_name == "SNIPER_STRICT" and (win_prob < 75.0 or not is_triggered):
        return None
    if strategy_name == "MOMENTUM_RIDER" and (win_prob < 55.0 or adx_value < 22.0):
        return None
    if strategy_name == "MEAN_REVERSION_FVG":
        if not (0.0 < distance_atr <= 1.5 or source in ("WILD", "MICRO")):
            return None
        if source in ("WILD", "MICRO") and win_prob < 60.0:
            side = "SHORT" if side == "LONG" else "LONG"
    if strategy_name == "MUTANT_EXPLORER" and win_prob < 60.0:
        side = "SHORT" if side == "LONG" else "LONG"
    return side


def update_real_token_tournament(scan_candidates, market_prices):
    """Settles five virtual strategies on up to 20 real scan tokens using live prices and net R."""
    if not isinstance(market_prices, dict):
        raise TypeError("market_prices must be a symbol-to-price dictionary")
    normalized_prices = {}
    for symbol, raw_price in market_prices.items():
        price = float(raw_price)
        if math.isfinite(price) and price > 0.0:
            normalized_prices[str(symbol).strip().upper()] = price

    if scan_candidates is None:
        candidates = []
    elif isinstance(scan_candidates, dict):
        candidates = [scan_candidates]
    else:
        candidates = list(scan_candidates)
    normalized_candidates = []
    seen_symbols = set()
    for row in candidates:
        candidate = {"symbol": row} if isinstance(row, str) else row
        if not isinstance(candidate, dict):
            continue
        symbol = str(candidate.get("symbol", "")).strip().upper()
        if not symbol.endswith("USDT") or symbol.startswith("SYNTH") or symbol in seen_symbols:
            continue
        price = normalized_prices.get(symbol)
        if price is None:
            try:
                price = float(candidate.get("price", 0.0))
            except (TypeError, ValueError):
                continue
        if not math.isfinite(price) or price <= 0.0:
            continue
        normalized_candidates.append((candidate, symbol, price))
        seen_symbols.add(symbol)
        if len(normalized_candidates) >= 20:
            break

    with _TOURNAMENT_LOCK:
        if os.path.exists(TOURNAMENT_FILE):
            with open(TOURNAMENT_FILE, "r", encoding="utf-8") as tournament_file:
                state = json.load(tournament_file)
            if not isinstance(state, dict):
                raise ValueError("evolution_tournament.json must contain a JSON object")
        else:
            state = _empty_tournament_state()

        defaults = _empty_tournament_state()
        strategies = state.setdefault("strategies", {})
        if not isinstance(strategies, dict):
            raise ValueError("Tournament strategies state must be a JSON object")
        for name in TOURNAMENT_STRATEGIES:
            strategy_state = strategies.setdefault(name, defaults["strategies"][name])
            if not isinstance(strategy_state, dict):
                raise ValueError(f"Tournament state for {name} must be a JSON object")
            strategy_state.setdefault("open_positions", {})
            strategy_state.setdefault("closed_trades", [])
            strategy_state.setdefault("resolved_count", 0)
            strategy_state.setdefault("net_r", 0.0)
            strategy_state.setdefault("weighted_net_r", 0.0)
            if not isinstance(strategy_state["open_positions"], dict) or not isinstance(strategy_state["closed_trades"], list):
                raise ValueError(f"Tournament positions for {name} have an invalid format")

        weights = state.setdefault("active_weights", defaults["active_weights"])
        if not isinstance(weights, dict):
            raise ValueError("Tournament active_weights must be a JSON object")
        for name in TOURNAMENT_STRATEGIES:
            weight = float(weights.get(name, 1.0))
            if not math.isfinite(weight):
                raise ValueError(f"Tournament weight for {name} must be finite")
            weights[name] = max(0.75, min(1.25, weight))
        last_prices = state.setdefault("last_prices", {})
        if not isinstance(last_prices, dict):
            raise ValueError("Tournament last_prices must be a JSON object")

        for strategy_name in TOURNAMENT_STRATEGIES:
            strategy_state = strategies[strategy_name]
            open_positions = strategy_state["open_positions"]
            for symbol, position in list(open_positions.items()):
                current_price = normalized_prices.get(symbol)
                if current_price is None or not isinstance(position, dict):
                    continue
                side = position.get("side")
                direction = 1.0 if side == "LONG" else -1.0
                stop_distance = float(position["risk_distance"])
                close_reason = ""
                gross_r = 0.0
                if direction * (current_price - float(position["stop"])) <= 0.0:
                    close_reason, gross_r = "SL", -1.0
                elif direction * (current_price - float(position["tp1"])) >= 0.0:
                    close_reason = "TP1"
                    gross_r = abs(float(position["tp1"]) - float(position["entry"])) / stop_distance
                if not close_reason:
                    continue
                net_r = gross_r - 0.07
                weighted_net_r = net_r * float(position.get("risk_weight", weights[strategy_name]))
                strategy_state["resolved_count"] = int(strategy_state["resolved_count"]) + 1
                strategy_state["net_r"] = round(float(strategy_state["net_r"]) + net_r, 6)
                strategy_state["weighted_net_r"] = round(
                    float(strategy_state["weighted_net_r"]) + weighted_net_r, 6
                )
                strategy_state["closed_trades"].append({
                    "symbol": symbol,
                    "side": side,
                    "entry": float(position["entry"]),
                    "exit": current_price,
                    "gross_r": round(gross_r, 6),
                    "net_r": round(net_r, 6),
                    "weighted_net_r": round(weighted_net_r, 6),
                    "close_reason": close_reason,
                    "closed_at_utc": datetime.now(timezone.utc).isoformat(),
                    "source": position.get("source", ""),
                })
                strategy_state["closed_trades"] = strategy_state["closed_trades"][-500:]
                del open_positions[symbol]

        for candidate, symbol, price in normalized_candidates:
            previous_price = float(last_prices.get(symbol, 0.0) or 0.0)
            for strategy_name in TOURNAMENT_STRATEGIES:
                strategy_state = strategies[strategy_name]
                if (
                    symbol in strategy_state["open_positions"]
                    or len(strategy_state["open_positions"]) >= 20
                ):
                    continue
                side = str(candidate.get("side", "")).upper()
                try:
                    win_prob = float(candidate.get("win_prob", candidate.get("prob", 55.0)) or 55.0)
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(win_prob):
                    continue
                if side not in ("LONG", "SHORT"):
                    if previous_price <= 0.0 or price == previous_price:
                        continue
                    side = "LONG" if price > previous_price else "SHORT"
                strategy_side = _tournament_strategy_side(strategy_name, candidate, side, win_prob)
                if strategy_side is None:
                    continue

                try:
                    candidate_entry = float(candidate.get("entry", price) or price)
                    raw_stop = candidate.get("stop")
                    risk_distance = abs(candidate_entry - float(raw_stop)) if raw_stop is not None else price * 0.015
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(risk_distance) or risk_distance <= 0.0:
                    continue
                risk_distance = max(price * 0.002, min(price * 0.05, risk_distance))
                raw_tp = candidate.get("tp1")
                if raw_tp is None:
                    targets = candidate.get("tp", [])
                    raw_tp = targets[0] if isinstance(targets, (list, tuple)) and targets else None
                try:
                    reward_distance = abs(float(raw_tp) - candidate_entry) if raw_tp is not None else risk_distance
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(reward_distance):
                    continue
                reward_distance = max(price * 0.002, min(price * 0.10, reward_distance))
                direction = 1.0 if strategy_side == "LONG" else -1.0
                entry = price
                strategy_state["open_positions"][symbol] = {
                    "symbol": symbol,
                    "side": strategy_side,
                    "entry": entry,
                    "stop": entry - direction * risk_distance,
                    "tp1": entry + direction * reward_distance,
                    "risk_distance": risk_distance,
                    "opened_at_utc": datetime.now(timezone.utc).isoformat(),
                    "source": str(candidate.get("source", "TOP60")),
                    "win_prob": win_prob,
                    "risk_weight": weights[strategy_name],
                }
            last_prices[symbol] = price

        state["leader"] = state.get("leader", "CHAMPION_LIVE")
        promotion_message = None
        mutant_state = strategies["MUTANT_EXPLORER"]
        champion_state = strategies["CHAMPION_LIVE"]
        mutant_count = int(mutant_state["resolved_count"])
        mutant_net = float(mutant_state["net_r"])
        champion_net = float(champion_state["net_r"])
        improvement_base = max(abs(champion_net), 1.0)
        relative_improvement = (mutant_net - champion_net) / improvement_base
        if (
            state["leader"] != "MUTANT_EXPLORER"
            and mutant_count >= 25
            and relative_improvement >= 0.12
        ):
            state["leader"] = "MUTANT_EXPLORER"
            weights["CHAMPION_LIVE"] = max(0.75, min(1.25, weights["CHAMPION_LIVE"] * 0.9))
            weights["MUTANT_EXPLORER"] = max(0.75, min(1.25, max(1.1, weights["MUTANT_EXPLORER"] * 1.1)))
            promotion_message = (
                "AWANS MUTANT_EXPLORER: "
                f"N={mutant_count}, net={mutant_net:+.2f}R vs CHAMPION_LIVE={champion_net:+.2f}R "
                f"({relative_improvement * 100.0:+.1f}%); waga={weights['MUTANT_EXPLORER']:.2f}x."
            )

        state["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
        temporary_path = TOURNAMENT_FILE + ".tmp"
        try:
            with open(temporary_path, "w", encoding="utf-8") as tournament_file:
                json.dump(state, tournament_file, ensure_ascii=False, indent=2)
                tournament_file.write("\n")
            os.replace(temporary_path, TOURNAMENT_FILE)
        finally:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
        return promotion_message
