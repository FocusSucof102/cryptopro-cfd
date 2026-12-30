"""Classifies market regimes and persists the latest regime snapshot."""

import json
import math
import os
import threading

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "market_regime_state.json")
VALID_REGIMES = {
    "TREND_BULL", "TREND_BEAR", "SQUEEZE_BREAKOUT", "CHOP_RANGE", "EXTREME_VOL",
}
VALID_BIASES = {"LONG", "SHORT", "NEUTRAL"}
_STATE_LOCK = threading.RLock()


def compute_market_regime(breadth_pct, avg_funding_rate, atr_ratio, btc_1h_pct=0.0):
    """Classifies market conditions from breadth, funding, ATR compression, and BTC momentum."""
    breadth = float(breadth_pct)
    funding = float(avg_funding_rate)
    atr_multiple = float(atr_ratio)
    btc_change = float(btc_1h_pct)
    values = (breadth, funding, atr_multiple, btc_change)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Market regime inputs must be finite")
    if not 0.0 <= breadth <= 100.0:
        raise ValueError("breadth_pct must be between 0 and 100")
    if atr_multiple <= 0.0:
        raise ValueError("atr_ratio must be greater than zero")

    if atr_multiple >= 2.0 or abs(btc_change) >= 3.0:
        regime = "EXTREME_VOL"
        bias = "LONG" if btc_change > 0 else ("SHORT" if btc_change < 0 else "NEUTRAL")
        risk_multiplier = 0.75
        notes = "Extreme volatility: ATR expansion or BTC 1h move exceeds the risk threshold."
    elif atr_multiple <= 0.75 and abs(btc_change) >= 0.5:
        regime = "SQUEEZE_BREAKOUT"
        bias = "LONG" if btc_change > 0 else "SHORT"
        risk_multiplier = 1.05
        notes = "Compressed ATR with a directional BTC 1h move suggests a squeeze breakout."
    elif breadth >= 65.0 and btc_change >= 0.25:
        regime = "TREND_BULL"
        bias = "LONG"
        risk_multiplier = 1.15
        notes = "Broad market strength is confirmed by positive BTC 1h momentum."
    elif breadth <= 35.0 and btc_change <= -0.25:
        regime = "TREND_BEAR"
        bias = "SHORT"
        risk_multiplier = 1.15
        notes = "Broad market weakness is confirmed by negative BTC 1h momentum."
    else:
        regime = "CHOP_RANGE"
        bias = "NEUTRAL"
        risk_multiplier = 0.85
        notes = "Breadth and BTC momentum do not confirm a directional trend."

    funding_threshold = 0.0005
    funding_crowds_bias = (
        bias == "LONG" and funding >= funding_threshold
    ) or (
        bias == "SHORT" and funding <= -funding_threshold
    )
    funding_confirms_bias = (
        bias == "LONG" and funding <= -funding_threshold
    ) or (
        bias == "SHORT" and funding >= funding_threshold
    )
    confidence = 0.52 + min(0.2, abs(breadth - 50.0) / 250.0)
    confidence += min(0.18, abs(btc_change) / 10.0)
    confidence += min(0.08, abs(atr_multiple - 1.0) / 10.0)
    if funding_crowds_bias:
        risk_multiplier -= 0.05
        confidence -= 0.05
        notes += " Funding is elevated in the direction of the bias; reduce exposure."
    elif funding_confirms_bias:
        confidence += 0.03
        notes += " Funding supports the directional bias."
    elif abs(funding) >= funding_threshold:
        notes += " Funding indicates one-sided positioning."

    return {
        "regime": regime,
        "confidence": round(max(0.0, min(1.0, confidence)), 4),
        "bias": bias,
        "risk_multiplier": round(max(0.75, min(1.15, risk_multiplier)), 4),
        "notes": notes,
    }


def get_cached_regime():
    """Loads the most recently persisted regime snapshot, or returns None if absent."""
    with _STATE_LOCK:
        if not os.path.exists(STATE_FILE):
            return None
        with open(STATE_FILE, "r", encoding="utf-8") as state_file:
            state = json.load(state_file)
    if not isinstance(state, dict):
        raise ValueError("market_regime_state.json must contain a JSON object")
    return state


def save_regime_state(state):
    """Validates and atomically persists a computed market regime snapshot."""
    if not isinstance(state, dict):
        raise TypeError("state must be a dictionary")
    regime = state.get("regime")
    bias = state.get("bias")
    confidence = float(state.get("confidence"))
    risk_multiplier = float(state.get("risk_multiplier"))
    notes = state.get("notes")
    if regime not in VALID_REGIMES:
        raise ValueError("state.regime is not a supported market regime")
    if bias not in VALID_BIASES:
        raise ValueError("state.bias is not a supported market bias")
    if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
        raise ValueError("state.confidence must be finite and between 0 and 1")
    if not math.isfinite(risk_multiplier) or not 0.75 <= risk_multiplier <= 1.15:
        raise ValueError("state.risk_multiplier must be finite and between 0.75 and 1.15")
    if not isinstance(notes, str):
        raise ValueError("state.notes must be a string")

    normalized_state = {
        "regime": regime,
        "confidence": confidence,
        "bias": bias,
        "risk_multiplier": risk_multiplier,
        "notes": notes,
    }
    temp_path = STATE_FILE + ".tmp"
    with _STATE_LOCK:
        try:
            with open(temp_path, "w", encoding="utf-8") as state_file:
                json.dump(normalized_state, state_file, ensure_ascii=False, indent=2)
                state_file.write("\n")
            os.replace(temp_path, STATE_FILE)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


