"""Fail-open bridge for shared GENESIS directives and anonymized CFD outcomes."""

import json
import math
import os
import re
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone

ECOSYSTEM_DIR = os.path.join(os.path.expanduser("~"), ".ecosystem")
_FEEDBACK_LOCK = threading.RLock()
_DIALOG_LOCK = threading.RLock()
DIALOG_BUS_FILE = os.path.join(ECOSYSTEM_DIR, "agent_dialog_bus.jsonl")
DIALOG_CURSOR_FILE = os.path.join(ECOSYSTEM_DIR, "cryptopro_dialog_cursor.json")
DIALOG_QUERY_INTERVAL_SEC = 900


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


def _acquire_file_lock(lock_path):
    """Acquires an OS-level exclusive lock for shared file read-modify-write cycles."""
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


def _release_file_lock(lock_file):
    """Releases an OS-level file lock and closes its file handle."""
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
            prefix=".ecosystem-",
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
        lock_file = _acquire_file_lock(lock_path)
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
            _release_file_lock(lock_file)


def send_dialog_message(to_agent, msg_type, payload, reply_to=None):
    """Appends a message to the shared AI dialog bus, rate-limiting queries to 15 minutes."""
    recipient = str(to_agent or "").strip().lower()
    message_type = str(msg_type or "").strip().lower()
    if not recipient or not message_type:
        raise ValueError("to_agent and msg_type must not be empty")
    json.dumps(payload, ensure_ascii=False)

    os.makedirs(ECOSYSTEM_DIR, exist_ok=True)
    bus_path = DIALOG_BUS_FILE
    cursor_path = DIALOG_CURSOR_FILE
    lock_path = bus_path + ".lock"
    is_query = message_type in {"query", "question", "request"}
    now_ts = time.time()
    with _DIALOG_LOCK:
        lock_file = _acquire_file_lock(lock_path)
        try:
            cursor = {"read_ids": [], "last_query_ts": 0.0}
            if os.path.exists(cursor_path):
                with open(cursor_path, "r", encoding="utf-8") as cursor_file:
                    saved_cursor = json.load(cursor_file)
                if not isinstance(saved_cursor, dict):
                    raise ValueError("cryptopro_dialog_cursor.json must contain a JSON object")
                cursor.update(saved_cursor)
            if is_query:
                try:
                    last_query_ts = float(cursor.get("last_query_ts", 0.0) or 0.0)
                except (TypeError, ValueError) as err:
                    raise ValueError("dialog cursor last_query_ts must be numeric") from err
                if not math.isfinite(last_query_ts) or last_query_ts < 0.0:
                    raise ValueError("dialog cursor last_query_ts must be finite and non-negative")
                retry_after = DIALOG_QUERY_INTERVAL_SEC - (now_ts - last_query_ts)
                if last_query_ts > 0.0 and retry_after > 0.0:
                    return {
                        "sent": False,
                        "reason": "rate_limited",
                        "retry_after_sec": int(retry_after + 0.999),
                    }

            message = {
                "id": uuid.uuid4().hex,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "from": "cryptopro", "from_agent": "cryptopro",
                "to": recipient, "to_agent": recipient,
                "type": message_type,
                "message": str(payload), "payload": payload,
                "reply_to": str(reply_to) if reply_to is not None else None,
            }
            with open(bus_path, "a", encoding="utf-8") as bus_file:
                bus_file.write(json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n")
                bus_file.flush()
                os.fsync(bus_file.fileno())
            if is_query:
                cursor["last_query_ts"] = now_ts
                if not isinstance(cursor.get("read_ids"), list):
                    cursor["read_ids"] = []
                _atomic_write_json(cursor_path, cursor)
            return {"sent": True, "message": message}
        finally:
            _release_file_lock(lock_file)


def poll_dialog_messages(agent_name="cryptopro"):
    """Returns unread bus messages addressed to an agent and persists their message IDs."""
    recipient = str(agent_name or "").strip().lower()
    if not recipient:
        raise ValueError("agent_name must not be empty")
    bus_path = DIALOG_BUS_FILE
    if not os.path.exists(bus_path):
        return []

    cursor_path = DIALOG_CURSOR_FILE
    lock_path = bus_path + ".lock"
    os.makedirs(ECOSYSTEM_DIR, exist_ok=True)
    with _DIALOG_LOCK:
        lock_file = _acquire_file_lock(lock_path)
        try:
            cursor = {"read_ids": [], "last_query_ts": 0.0}
            if os.path.exists(cursor_path):
                with open(cursor_path, "r", encoding="utf-8") as cursor_file:
                    saved_cursor = json.load(cursor_file)
                if not isinstance(saved_cursor, dict):
                    raise ValueError("cryptopro_dialog_cursor.json must contain a JSON object")
                cursor.update(saved_cursor)
            read_ids = cursor.get("read_ids", [])
            if not isinstance(read_ids, list):
                raise ValueError("cryptopro_dialog_cursor.json read_ids must be an array")
            seen_ids = {str(message_id) for message_id in read_ids}
            new_messages = []
            with open(bus_path, "r", encoding="utf-8") as bus_file:
                for line_number, line in enumerate(bus_file, 1):
                    if not line.strip():
                        continue
                    try:
                        message = json.loads(line)
                    except json.JSONDecodeError as err:
                        print(f"AGENT_DIALOG_JSON_ERR line={line_number}: {err}", flush=True)
                        continue
                    if not isinstance(message, dict):
                        continue
                    if str(message.get("to_agent", "")).strip().lower() != recipient:
                        continue
                    message_id = str(message.get("id", message.get("message_id", "")) or "").strip()
                    if not message_id:
                        print(f"AGENT_DIALOG_ID_MISSING line={line_number}", flush=True)
                        continue
                    if message_id not in seen_ids:
                        new_messages.append(message)
                        seen_ids.add(message_id)
            if new_messages:
                cursor["read_ids"] = sorted(seen_ids)
                _atomic_write_json(cursor_path, cursor)
            return new_messages
        finally:
            _release_file_lock(lock_file)


