"""Records forecast outcomes and derives session/regime calibration weights."""

import json
import math
import os
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Set

FORECAST_LEDGER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "forecast_ledger.json")
CALIBRATION_WEIGHTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration_weights.json")
COMMISSION_R = 0.07
EMA_ALPHA = 0.15
MIN_CALIBRATION_SAMPLES = 20
MIN_WEIGHT = 0.95
MAX_WEIGHT = 1.05
GLOBAL_GROUP_KEY = "__all__"
_LOCK = threading.RLock()


def _utc_timestamp() -> str:
    """Returns the current UTC time as an ISO-8601 timestamp."""
    return datetime.now(timezone.utc).isoformat()


def _load_json(path: str, default: Any) -> Any:
    """Loads JSON from path, returning default only when the file is absent."""
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as json_file:
        return json.load(json_file)


def _write_json_atomic(path: str, value: Any) -> None:
    """Atomically writes JSON data to path."""
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as json_file:
        json.dump(value, json_file, ensure_ascii=False, indent=2)
        json_file.write("\n")
    os.replace(temp_path, path)


def _normalize_probability(value: Any) -> float:
    """Converts a probability or percentage to a finite value between zero and one."""
    probability = float(value)
    if not math.isfinite(probability):
        raise ValueError("pred_win_prob must be finite")
    if probability > 1.0:
        probability /= 100.0
    if probability < 0.0 or probability > 1.0:
        raise ValueError("pred_win_prob must be in [0, 1] or [0, 100]")
    return probability


def _normalize_direction(value: Any) -> str:
    """Normalizes supported trade direction labels to LONG or SHORT."""
    direction = str(value or "").strip().upper()
    if direction in ("LONG", "BUY"):
        return "LONG"
    if direction in ("SHORT", "SELL"):
        return "SHORT"
    return direction


def _group_key(regime: Any, session: Any) -> str:
    """Builds a stable key for a regime/session calibration group."""
    return json.dumps([str(regime or ""), str(session or "")], ensure_ascii=False, separators=(",", ":"))


def _optional_number(value: Any, field_name: str) -> Optional[float]:
    """Converts an optional numeric field and rejects non-finite values."""
    if value is None:
        return None
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{field_name} must be finite")
    return number


def record_forecast(
    symbol: str,
    direction: str,
    pred_win_prob: float,
    regime: str,
    session: str,
    rr_target: float,
    *,
    entry_price: Optional[float] = None,
    stop_loss: Optional[float] = None,
    take_profit: Optional[float] = None,
) -> str:
    """Records an OPEN forecast with optional price levels in the bounded local ledger."""
    normalized_direction = _normalize_direction(direction)
    if normalized_direction not in ("LONG", "SHORT"):
        raise ValueError("direction must be LONG or SHORT")
    normalized_rr_target = _optional_number(rr_target, "rr_target")
    if normalized_rr_target is None:
        raise ValueError("rr_target must not be empty")
    forecast = {
        "forecast_id": uuid.uuid4().hex,
        "timestamp_utc": _utc_timestamp(),
        "symbol": str(symbol).strip().upper(),
        "direction": normalized_direction,
        "pred_win_prob": _normalize_probability(pred_win_prob),
        "regime": str(regime or ""),
        "session": str(session or ""),
        "rr_target": normalized_rr_target,
        "status": "OPEN",
    }
    if not forecast["symbol"]:
        raise ValueError("symbol must not be empty")
    for field_name, value in (
        ("entry_price", entry_price),
        ("stop_loss", stop_loss),
        ("take_profit", take_profit),
    ):
        number = _optional_number(value, field_name)
        if number is not None:
            forecast[field_name] = number
    with _LOCK:
        ledger = _load_json(FORECAST_LEDGER_FILE, [])
        if not isinstance(ledger, list):
            raise ValueError("forecast_ledger.json must contain a JSON list")
        ledger.append(forecast)
        _write_json_atomic(FORECAST_LEDGER_FILE, ledger[-500:])
    return forecast["forecast_id"]


def _find_open_forecast(
    ledger: List[Dict[str, Any]],
    trade: Dict[str, Any],
    used_forecast_ids: Set[str],
) -> Optional[Dict[str, Any]]:
    """Finds the oldest matching OPEN forecast, preferring explicit ID and entry price."""
    requested_id = str(trade.get("forecast_id", "") or "")
    symbol = str(trade.get("symbol", "") or "").strip().upper()
    direction = _normalize_direction(trade.get("direction", trade.get("side", "")))
    candidates = [
        row for row in ledger
        if isinstance(row, dict)
        and row.get("status") == "OPEN"
        and row.get("forecast_id") not in used_forecast_ids
    ]
    if requested_id:
        for row in candidates:
            if row.get("forecast_id") == requested_id:
                return row
    candidates = [
        row for row in candidates
        if str(row.get("symbol", "")).strip().upper() == symbol
        and _normalize_direction(row.get("direction", "")) == direction
    ]
    if not candidates:
        return None
    trade_entry = trade.get("entry_price", trade.get("entry", trade.get("en_f")))
    if trade_entry is not None:
        entry_value = float(trade_entry)
        priced_candidates = [row for row in candidates if row.get("entry_price") is not None]
        if priced_candidates:
            return min(priced_candidates, key=lambda row: abs(float(row["entry_price"]) - entry_value))
    return candidates[0]


def evaluate_closed_forecasts(closed_trades: Iterable[Dict[str, Any]]) -> int:
    """Audits matching forecasts using closed-trade R results net of the 0.07R fee."""
    audited_count = 0
    with _LOCK:
        ledger = _load_json(FORECAST_LEDGER_FILE, [])
        if not isinstance(ledger, list):
            raise ValueError("forecast_ledger.json must contain a JSON list")
        used_forecast_ids = set()
        for trade in closed_trades:
            if not isinstance(trade, dict):
                raise ValueError("closed_trades entries must be dictionaries")
            if trade.get("closed_final") is False or str(trade.get("status", "")).upper() == "OPEN":
                continue
            forecast = _find_open_forecast(ledger, trade, used_forecast_ids)
            if forecast is None:
                continue
            gross_r = trade.get("res_r", trade.get("gross_r"))
            if gross_r is None:
                continue
            net_r = float(gross_r) - COMMISSION_R
            if not math.isfinite(net_r):
                raise ValueError("closed trade R result must be finite")
            forecast["net_r"] = net_r
            forecast["won"] = net_r > 0.0
            forecast["status"] = "AUDITED"
            forecast["closed_at_utc"] = _utc_timestamp()
            if trade.get("id") is not None:
                forecast["trade_id"] = str(trade["id"])
            used_forecast_ids.add(forecast["forecast_id"])
            audited_count += 1
        if audited_count:
            _write_json_atomic(FORECAST_LEDGER_FILE, ledger[-500:])
    return audited_count


def _calibration_groups(ledger: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Groups audited forecasts by regime/session and returns their outcome records."""
    groups = {}
    for forecast in ledger:
        if not isinstance(forecast, dict) or forecast.get("status") != "AUDITED":
            continue
        regime = str(forecast.get("regime", "") or "")
        session = str(forecast.get("session", "") or "")
        key = _group_key(regime, session)
        groups.setdefault(key, {"regime": regime, "session": session, "rows": []})
        groups[key]["rows"].append(forecast)
    return groups


def compute_calibration_weights() -> Dict[str, float]:
    """Computes and persists EMA-smoothed calibration multipliers by regime and session."""
    with _LOCK:
        ledger = _load_json(FORECAST_LEDGER_FILE, [])
        if not isinstance(ledger, list):
            raise ValueError("forecast_ledger.json must contain a JSON list")
        groups = _calibration_groups(ledger)
        audited_rows = [
            row for row in ledger
            if isinstance(row, dict) and row.get("status") == "AUDITED"
        ]
        if audited_rows:
            groups[GLOBAL_GROUP_KEY] = {
                "regime": "",
                "session": "",
                "rows": audited_rows,
            }
        previous_data = _load_json(CALIBRATION_WEIGHTS_FILE, {"weights": {}})
        if not isinstance(previous_data, dict) or not isinstance(previous_data.get("weights", {}), dict):
            raise ValueError("calibration_weights.json must contain a weights object")
        previous_weights = previous_data.get("weights", {})
        weights = {}
        group_details = {}
        for key, group in groups.items():
            rows = group["rows"]
            sample_count = len(rows)
            weight = 1.0
            real_wr = 0.0
            pred_wr = 0.0
            drift = 0.0
            if sample_count >= MIN_CALIBRATION_SAMPLES:
                real_wr = sum(1 for row in rows if row.get("won") is True) / sample_count
                pred_wr = sum(_normalize_probability(row["pred_win_prob"]) for row in rows) / sample_count
                drift = real_wr - pred_wr
                previous_weight = float(previous_weights.get(key, 1.0))
                if not math.isfinite(previous_weight):
                    raise ValueError(f"Existing calibration weight for {key} must be finite")
                weight = previous_weight + EMA_ALPHA * ((1.0 + drift) - previous_weight)
                weight = max(MIN_WEIGHT, min(MAX_WEIGHT, weight))
            weights[key] = weight
            group_details[key] = {
                "regime": group["regime"],
                "session": group["session"],
                "n": sample_count,
                "real_wr": real_wr,
                "pred_wr": pred_wr,
                "drift": drift,
                "weight": weight,
            }
        output = {
            "updated_at_utc": _utc_timestamp(),
            "alpha": EMA_ALPHA,
            "min_samples": MIN_CALIBRATION_SAMPLES,
            "weights": weights,
            "groups": group_details,
        }
        _write_json_atomic(CALIBRATION_WEIGHTS_FILE, output)
    return weights


def get_calibration_multiplier(regime: str = "", session: str = "") -> float:
    """Returns the stored exact-group multiplier, or the global/default multiplier."""
    key = GLOBAL_GROUP_KEY if not regime and not session else _group_key(regime, session)
    with _LOCK:
        data = _load_json(CALIBRATION_WEIGHTS_FILE, {"weights": {}})
    if not isinstance(data, dict) or not isinstance(data.get("weights", {}), dict):
        raise ValueError("calibration_weights.json must contain a weights object")
    value = float(data.get("weights", {}).get(key, 1.0))
    if not math.isfinite(value):
        raise ValueError(f"Calibration weight for {key} must be finite")
    return max(MIN_WEIGHT, min(MAX_WEIGHT, value))


