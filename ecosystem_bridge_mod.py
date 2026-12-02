"""Fail-open bridge for shared GENESIS directives and anonymized CFD outcomes."""

import json
import math
import os
import re
import tempfile
import threading
from datetime import datetime, timezone

ECOSYSTEM_DIR = os.path.join(os.path.expanduser("~"), ".ecosystem")
_FEEDBACK_LOCK = threading.RLock()


def _finite_number(value, name, minimum=None, maximum=None):
    """Validates and optionally bounds a finite numeric ecosystem value."""
    try:
        number = float(value)
    except (TypeError, ValueError) as err:
        raise ValueError(f"{name} must be numeric") from err
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    if minimum is not None:
        number = max(float(minimum), number)
    if maximum is not None:
        number = min(float(maximum), number)
    return number


def _feedback_lock(lock_path):
    """Acquires an OS-level exclusive lock for feedback read-modify-write cycles."""
    lock_file = open(lock_path, "a+b")
    try:
        try:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        except ImportError:
            import msvcrt
            lock_file.seek(0)
            if not lock_file.read(1):
                lock_file.write(b"\0")
                lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
    except OSError:
        lock_file.close()
        raise
    return lock_file


def _release_feedback_lock(lock_file):
    """Releases the OS-level feedback lock and closes its file handle."""
    try:
        try:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
        except ImportError:
            import msvcrt
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
    finally:
        lock_file.close()


def _atomic_write_json(path, value):
    """Atomically replaces a JSON file using a temporary file in its directory."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=os.path.dirname(path),
            prefix=".cfd-feedback-",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            json.dump(value, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
        os.replace(temporary_path, path)
    except (OSError, TypeError, ValueError):
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise


def get_genesis_macro_directive():
    """Reads the current GENESIS macro directive, defaulting to neutral when unavailable."""
    inactive = {
        "active": False,
        "action": "NONE",
        "risk_multiplier": 1.0,
        "min_prob_boost": 0,
        "macro_risk_index": 0.0,
        "reason": "No current ecosystem directive; using fail-open defaults.",
    }
    bridge_path = os.path.join(ECOSYSTEM_DIR, "market_signals_bridge.json")
    if not os.path.exists(bridge_path):
        return inactive
    try:
        with open(bridge_path, "r", encoding="utf-8") as bridge_file:
            bridge_data = json.load(bridge_file)
    except (OSError, json.JSONDecodeError) as err:
        inactive["reason"] = f"Directive unavailable; using fail-open defaults ({type(err).__name__})."
        return inactive
    if not isinstance(bridge_data, dict):
        inactive["reason"] = "Directive must be a JSON object; using fail-open defaults."
        return inactive

    expiry_text = str(bridge_data.get("valid_until_utc", "") or "").strip()
    try:
        expiry = datetime.fromisoformat(expiry_text.replace("Z", "+00:00"))
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
    except ValueError:
        inactive["reason"] = "Directive expiry is missing or invalid; using fail-open defaults."
        return inactive
    if expiry <= datetime.now(timezone.utc):
        inactive["reason"] = "Directive expired; using fail-open defaults."
        return inactive

    directive = bridge_data.get("trading_directive")
    if not isinstance(directive, dict):
        inactive["reason"] = "Trading directive is invalid; using fail-open defaults."
        return inactive
    try:
        risk_multiplier = _finite_number(
            directive.get("risk_multiplier", 1.0),
            "risk_multiplier",
            0.50,
            1.15,
        )
        min_prob_boost = int(_finite_number(
            directive.get("min_prob_boost", 0),
            "min_prob_boost",
            0,
            8,
        ))
        macro_risk_index = _finite_number(
            bridge_data.get("macro_risk_index", 0.0),
            "macro_risk_index",
            0.0,
            1.0,
        )
    except ValueError as err:
        inactive["reason"] = f"Directive values are invalid; using fail-open defaults ({err})."
        return inactive

    return {
        "active": True,
        "action": str(directive.get("action", "NONE") or "NONE").strip().upper()[:32],
        "risk_multiplier": risk_multiplier,
        "min_prob_boost": min_prob_boost,
        "macro_risk_index": macro_risk_index,
        "reason": str(directive.get("reason", "") or "")[:500],
    }


def push_cfd_feedback_event(cluster, direction, result_r, atr_ratio, macro_risk_at_entry):
    """Atomically appends one anonymized closed-trade outcome to the shared feedback ledger."""
    normalized_cluster = re.sub(r"[^A-Z0-9_-]", "", str(cluster or "UNKNOWN").upper())[:24] or "UNKNOWN"
    normalized_direction = str(direction or "NEUTRAL").upper()
    if normalized_direction not in ("LONG", "SHORT"):
        normalized_direction = "NEUTRAL"
    event = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "cluster": normalized_cluster,
        "direction": normalized_direction,
        "result_r": _finite_number(result_r, "result_r"),
        "atr_ratio": _finite_number(atr_ratio, "atr_ratio", 0.0),
        "macro_risk_at_entry": _finite_number(macro_risk_at_entry, "macro_risk_at_entry", 0.0, 1.0),
    }
    os.makedirs(ECOSYSTEM_DIR, exist_ok=True)
    feedback_path = os.path.join(ECOSYSTEM_DIR, "cfd_feedback_loop.json")
    lock_path = feedback_path + ".lock"
    with _FEEDBACK_LOCK:
        lock_file = _feedback_lock(lock_path)
        try:
            if os.path.exists(feedback_path):
                with open(feedback_path, "r", encoding="utf-8") as feedback_file:
                    events = json.load(feedback_file)
                if not isinstance(events, list):
                    raise ValueError("cfd_feedback_loop.json must contain a JSON array")
            else:
                events = []
            events.append(event)
            _atomic_write_json(feedback_path, events[-500:])
            return {"saved": True, "count": min(len(events), 500)}
        finally:
            _release_feedback_lock(lock_file)
