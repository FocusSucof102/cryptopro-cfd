"""Singleton supervisor for enabled services registered in the shared ecosystem."""

import errno
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone

ECOSYSTEM_DIR = os.path.join(os.path.expanduser("~"), ".ecosystem")
REGISTRY_FILE = os.path.join(ECOSYSTEM_DIR, "services_registry.json")
STATUS_FILE = os.path.join(ECOSYSTEM_DIR, "ecosystem_status.json")
LOCK_FILE = os.path.join(ECOSYSTEM_DIR, "master_supervisor.lock")
TECH_ISSUES_BUS_FILE = os.path.join(ECOSYSTEM_DIR, "tech_issues_bus.jsonl")
POLL_INTERVAL_SEC = 180
GRACE_PERIOD_SEC = 300
RESTART_WINDOW_SEC = 1800
MAX_RESTARTS_PER_WINDOW = 3
TECH_ISSUE_DEDUPE_SEC = 6 * 60 * 60
TECH_ERROR_MARKERS = (
    "traceback",
    "[warn]",
    "nameerror",
    "syntaxerror",
    "is not defined",
    "expecting property name",
)
_TECH_BUS_LOCK = threading.RLock()


def _default_cryptopro_service():
    """Returns the required default Crypto Pro service registration."""
    return {
        "enabled": True,
        "path": "~/downloads",
        "working_dir": "~/downloads",
        "session": "bot",
        "command": "python crypto_pro.py",
        "send_keys": "2",
        "health_url": "http://127.0.0.1:5000",
        "heartbeat_file": "~/downloads/market_regime_state.json",
        "max_age_sec": 1080,
        "grace_period_sec": GRACE_PERIOD_SEC,
    }


def _extract_services(registry):
    """Returns a mutable service mapping from either supported registry layout."""
    if not isinstance(registry, dict):
        raise ValueError("services_registry.json must contain a JSON object")
    services = registry.get("services")
    if services is not None:
        if not isinstance(services, dict):
            raise ValueError("services_registry.json 'services' must be an object")
        return services
    return registry


def _atomic_write_json(path, value):
    """Atomically writes JSON beside the target so readers never see partial data."""
    directory = os.path.dirname(os.path.abspath(path))
    temporary_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=directory,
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


def ensure_services_registry(registry_path=REGISTRY_FILE):
    """Creates the registry if absent and adds Crypto Pro defaults without replacing services."""
    os.makedirs(os.path.dirname(os.path.abspath(registry_path)), exist_ok=True)
    if os.path.exists(registry_path):
        with open(registry_path, "r", encoding="utf-8") as registry_file:
            registry = json.load(registry_file)
        if not isinstance(registry, dict):
            raise ValueError("services_registry.json must contain a JSON object")
    else:
        registry = {"services": {}}

    services = _extract_services(registry)
    if "cryptopro" not in services:
        services["cryptopro"] = _default_cryptopro_service()
    else:
        existing_service = services["cryptopro"]
        if not isinstance(existing_service, dict):
            raise ValueError("services_registry.json cryptopro entry must be an object")
        for key, value in _default_cryptopro_service().items():
            existing_service.setdefault(key, value)
    _atomic_write_json(registry_path, registry)
    return services


def _load_status(status_path):
    """Loads persisted service state, returning an empty state only when absent."""
    if not os.path.exists(status_path):
        return {"services": {}}
    with open(status_path, "r", encoding="utf-8") as status_file:
        status = json.load(status_file)
    if not isinstance(status, dict) or not isinstance(status.get("services", {}), dict):
        raise ValueError("ecosystem_status.json has an invalid shape")
    return status


def _run_curl(url, timeout_sec=10, head_only=False):
    """Runs curl against a URL and returns its success, output, and diagnostic."""
    command = ["curl", "-sS"]
    if head_only:
        command.append("-I")
    else:
        command.extend(["-f", "-o", os.devnull])
    command.extend(["--max-time", str(timeout_sec), url])
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_sec + 2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        return False, "", f"{type(err).__name__}: {err}"
    diagnostic = result.stderr.strip()
    return result.returncode == 0, result.stdout, diagnostic


def _check_tmux_session(session_name):
    """Checks whether tmux currently has the configured service session."""
    if not session_name:
        return False, "tmux session name is missing"
    try:
        result = subprocess.run(
            ["tmux", "has-session", "-t", str(session_name)],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        return False, f"{type(err).__name__}: {err}"
    return result.returncode == 0, result.stderr.strip()


def _capture_tmux_tail(session_name):
    """Captures the newest 25 pane lines for one tmux session."""
    if not session_name:
        return [], "tmux session name is missing"
    try:
        result = subprocess.run(
            ["tmux", "capture-pane", "-pt", str(session_name)],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        return [], f"{type(err).__name__}: {err}"
    if result.returncode != 0:
        return [], result.stderr.strip() or f"tmux exited with {result.returncode}"
    return result.stdout.splitlines()[-25:], ""


def _acquire_tech_bus_lock(lock_path):
    """Acquires the cross-process lock guarding technical issue bus updates."""
    lock_file = open(lock_path, "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            lock_file.seek(0)
            if not lock_file.read(1):
                lock_file.write(b"\0")
                lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
    except OSError:
        lock_file.close()
        raise
    return lock_file


def _release_tech_bus_lock(lock_file):
    """Releases the cross-process technical issue bus lock."""
    try:
        if os.name == "nt":
            import msvcrt
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
    finally:
        lock_file.close()


def _normalize_tech_error(error_line):
    """Removes terminal styling and normalizes whitespace for duplicate detection."""
    plain_line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", str(error_line or ""))
    return " ".join(plain_line.split())[:1200]


def _record_tech_issues(service_name, error_lines, bus_path=None):
    """Atomically records distinct service errors, suppressing duplicates for six hours."""
    issue_path = bus_path or TECH_ISSUES_BUS_FILE
    normalized_service = str(service_name or "").strip()
    if not normalized_service:
        raise ValueError("service_name must not be empty")
    normalized_lines = []
    for error_line in error_lines:
        normalized_line = _normalize_tech_error(error_line)
        if normalized_line and any(
            marker.casefold() in normalized_line.casefold()
            for marker in TECH_ERROR_MARKERS
        ):
            normalized_lines.append(normalized_line)
    if not normalized_lines:
        return []

    os.makedirs(os.path.dirname(os.path.abspath(issue_path)), exist_ok=True)
    lock_path = issue_path + ".lock"
    now = datetime.now(timezone.utc)
    now_epoch = now.timestamp()
    with _TECH_BUS_LOCK:
        lock_file = _acquire_tech_bus_lock(lock_path)
        try:
            existing = []
            if os.path.exists(issue_path):
                with open(issue_path, "r", encoding="utf-8") as issue_file:
                    for line_number, line in enumerate(issue_file, 1):
                        if not line.strip():
                            continue
                        try:
                            issue = json.loads(line)
                        except json.JSONDecodeError as err:
                            print(f"TECH_ISSUES_BUS_JSON_ERR line={line_number}: {err}", flush=True)
                            continue
                        if isinstance(issue, dict):
                            existing.append(issue)

            recent_keys = set()
            for issue in existing:
                try:
                    timestamp = datetime.fromisoformat(
                        str(issue.get("timestamp_utc", "")).replace("Z", "+00:00")
                    )
                    if timestamp.tzinfo is None:
                        timestamp = timestamp.replace(tzinfo=timezone.utc)
                    recent = 0.0 <= now_epoch - timestamp.timestamp() <= TECH_ISSUE_DEDUPE_SEC
                except (TypeError, ValueError, OverflowError):
                    recent = False
                if recent:
                    recent_keys.add((
                        str(issue.get("target_service", "")),
                        _normalize_tech_error(issue.get("error_snippet", "")).casefold(),
                    ))

            added = []
            for snippet in normalized_lines:
                duplicate_key = (normalized_service, snippet.casefold())
                if duplicate_key in recent_keys:
                    continue
                issue = {
                    "id": uuid.uuid4().hex,
                    "timestamp_utc": now.isoformat(),
                    "target_service": normalized_service,
                    "error_snippet": snippet,
                    "status": "OPEN",
                }
                existing.append(issue)
                added.append(issue)
                recent_keys.add(duplicate_key)
            if added:
                temporary_path = None
                try:
                    with tempfile.NamedTemporaryFile(
                        mode="w",
                        encoding="utf-8",
                        dir=os.path.dirname(os.path.abspath(issue_path)),
                        prefix=".tech-issues-",
                        suffix=".tmp",
                        delete=False,
                    ) as temporary_file:
                        temporary_path = temporary_file.name
                        for issue in existing:
                            temporary_file.write(
                                json.dumps(issue, ensure_ascii=False, separators=(",", ":")) + "\n"
                            )
                        temporary_file.flush()
                        os.fsync(temporary_file.fileno())
                    os.replace(temporary_path, issue_path)
                except (OSError, TypeError, ValueError):
                    if temporary_path and os.path.exists(temporary_path):
                        os.unlink(temporary_path)
                    raise
            return added
        finally:
            _release_tech_bus_lock(lock_file)


def check_service_health(service_config, now_ts=None):
    """Checks the configured tmux session, HTTP health URL, and heartbeat freshness."""
    current_time = time.time() if now_ts is None else float(now_ts)
    session_ok, session_error = _check_tmux_session(service_config.get("session", ""))
    health_url = str(service_config.get("health_url", "") or "").strip()
    if health_url:
        health_ok, _, health_error = _run_curl(health_url)
    else:
        health_ok, health_error = False, "health_url is missing"

    heartbeat_path = os.path.expanduser(str(service_config.get("heartbeat_file", "") or ""))
    max_age = float(service_config.get("max_age_sec", 1080))
    heartbeat_age = None
    if heartbeat_path and os.path.isfile(heartbeat_path):
        try:
            heartbeat_age = max(0.0, current_time - os.path.getmtime(heartbeat_path))
            heartbeat_ok = heartbeat_age <= max_age
            heartbeat_error = "" if heartbeat_ok else f"heartbeat age {heartbeat_age:.0f}s exceeds {max_age:.0f}s"
        except OSError as err:
            heartbeat_ok, heartbeat_error = False, f"{type(err).__name__}: {err}"
    else:
        heartbeat_ok, heartbeat_error = False, f"heartbeat file missing: {heartbeat_path}"

    details = []
    if not session_ok:
        details.append(f"tmux: {session_error or 'session missing'}")
    if not health_ok:
        details.append(f"health: {health_error or 'HTTP check failed'}")
    if not heartbeat_ok:
        details.append(f"heartbeat: {heartbeat_error}")
    return {
        "healthy": session_ok and health_ok and heartbeat_ok,
        "session_present": session_ok,
        "health_url_ok": health_ok,
        "heartbeat_ok": heartbeat_ok,
        "heartbeat_age_sec": heartbeat_age,
        "details": "; ".join(details) if details else "all health checks passed",
    }


def _network_available():
    """Checks that the public network responds before any service restart."""
    network_ok, _, _ = _run_curl("https://1.1.1.1", timeout_sec=8, head_only=True)
    return network_ok


def _start_service(service_name, service_config):
    """Starts a registered command in a detached tmux session and sends its menu key."""
    session_name = str(service_config.get("session", "") or "").strip()
    working_dir = os.path.expanduser(str(
        service_config.get("working_dir") or service_config.get("path") or "~"
    ))
    command = str(service_config.get("command", "") or "").strip()
    if not session_name or not command:
        return False, "service session or command is missing"
    if not os.path.isdir(working_dir):
        return False, f"working directory does not exist: {working_dir}"
    try:
        result = subprocess.run(
            ["tmux", "new-session", "-d", "-s", session_name, "-c", working_dir, command],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        return False, f"{type(err).__name__}: {err}"
    if result.returncode != 0:
        return False, result.stderr.strip() or f"tmux exited with {result.returncode}"

    menu_key = str(service_config.get("send_keys", "") or "").strip()
    if menu_key:
        time.sleep(1)
        try:
            key_result = subprocess.run(
                ["tmux", "send-keys", "-t", session_name, menu_key, "Enter"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as err:
            return False, f"service started but menu key failed: {type(err).__name__}: {err}"
        if key_result.returncode != 0:
            return False, f"service started but menu key failed: {key_result.stderr.strip()}"
    return True, f"started {service_name} in tmux session {session_name}"


def _stop_service(service_config):
    """Stops a configured tmux session before a controlled restart."""
    session_name = str(service_config.get("session", "") or "").strip()
    if not session_name:
        return False, "tmux session name is missing"
    try:
        result = subprocess.run(
            ["tmux", "kill-session", "-t", session_name],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        return False, f"{type(err).__name__}: {err}"
    return result.returncode == 0, result.stderr.strip()


def _normalized_restart_history(values, now_ts):
    """Keeps only numeric restart timestamps within the rolling 30-minute window."""
    if not isinstance(values, list):
        return []
    history = []
    for value in values:
        try:
            timestamp = float(value)
        except (TypeError, ValueError):
            continue
        if 0 <= now_ts - timestamp <= RESTART_WINDOW_SEC:
            history.append(timestamp)
    return history


def supervise_service(service_name, service_config, previous_state=None, now_ts=None):
    """Checks one service and applies grace-period, network, and anti-bootloop controls."""
    current_time = time.time() if now_ts is None else float(now_ts)
    previous_state = previous_state if isinstance(previous_state, dict) else {}
    restart_history = _normalized_restart_history(
        previous_state.get("restart_timestamps", []),
        current_time,
    )
    started_at = previous_state.get("started_at")
    try:
        started_at = float(started_at) if started_at is not None else None
    except (TypeError, ValueError):
        started_at = None

    if not bool(service_config.get("enabled", True)):
        return {
            "state": "DISABLED",
            "healthy": None,
            "started_at": started_at,
            "restart_timestamps": restart_history,
            "restarts_30m": len(restart_history),
            "details": "service disabled in registry",
        }

    health = check_service_health(service_config, current_time)
    grace_period = max(0.0, float(service_config.get("grace_period_sec", GRACE_PERIOD_SEC)))
    if health["healthy"]:
        return {
            **health,
            "state": "HEALTHY",
            "started_at": started_at or current_time,
            "restart_timestamps": restart_history,
            "restarts_30m": len(restart_history),
        }

    if started_at is None:
        started_at = current_time
        if not health["session_present"]:
            started, start_details = _start_service(service_name, service_config)
            return {
                **health,
                "state": "STARTED" if started else "START_FAILED",
                "started_at": current_time,
                "restart_timestamps": restart_history,
                "restarts_30m": len(restart_history),
                "details": start_details,
            }
    if current_time - started_at < grace_period:
        return {
            **health,
            "state": "GRACE_PERIOD",
            "started_at": started_at,
            "restart_timestamps": restart_history,
            "restarts_30m": len(restart_history),
            "details": health["details"],
        }
    if len(restart_history) >= MAX_RESTARTS_PER_WINDOW:
        return {
            **health,
            "state": "ANTI_BOOTLOOP_BLOCKED",
            "started_at": started_at,
            "restart_timestamps": restart_history,
            "restarts_30m": len(restart_history),
            "details": f"restart limit {MAX_RESTARTS_PER_WINDOW}/{RESTART_WINDOW_SEC}s reached; {health['details']}",
        }
    if not _network_available():
        return {
            **health,
            "state": "NETWORK_UNAVAILABLE",
            "started_at": started_at,
            "restart_timestamps": restart_history,
            "restarts_30m": len(restart_history),
            "details": f"restart deferred because curl network check failed; {health['details']}",
        }

    _stop_service(service_config)
    started, start_details = _start_service(service_name, service_config)
    restart_history.append(current_time)
    return {
        **health,
        "state": "RESTARTED" if started else "RESTART_FAILED",
        "started_at": current_time,
        "restart_timestamps": restart_history,
        "restarts_30m": len(restart_history),
        "details": start_details,
    }


def _write_status(status_path, status):
    """Atomically persists the combined health view for every registered service."""
    _atomic_write_json(status_path, status)


def _quiet_hours_active(now=None):
    """Returns whether local time falls within the configured Telegram quiet hours."""
    current_hour = (now or datetime.now().astimezone()).hour
    return current_hour >= 23 or current_hour < 7


def _curl_config_value(value):
    """Quotes a value for curl's stdin-based config without putting secrets in argv."""
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\r", "\\r").replace("\n", "\\n") + '"'


def _telegram_credentials():
    """Loads Telegram credentials from environment or the deployed bot config file."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if token and chat_id:
        return token, chat_id
    config_path = os.path.expanduser(
        os.environ.get("TELEGRAM_CONFIG_FILE", "~/downloads/tg_config.json")
    )
    if not os.path.exists(config_path):
        return "", ""
    try:
        with open(config_path, "r", encoding="utf-8-sig") as config_file:
            config = json.load(config_file)
    except (OSError, json.JSONDecodeError) as err:
        print(f"SUPERVISOR_TELEGRAM_CONFIG_ERR: {type(err).__name__}: {err}", flush=True)
        return "", ""
    if not isinstance(config, dict):
        print("SUPERVISOR_TELEGRAM_CONFIG_ERR: config must be a JSON object", flush=True)
        return "", ""
    return str(config.get("token", "") or "").strip(), str(config.get("chat_id", "") or "").strip()


def send_telegram_alert(message):
    """Sends a supervisor alert through curl outside quiet hours without exposing credentials."""
    if _quiet_hours_active():
        return False
    token, chat_id = _telegram_credentials()
    if not token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": message}, ensure_ascii=False)
    curl_config = (
        f"url = {_curl_config_value(url)}\n"
        'request = "POST"\n'
        'header = "Content-Type: application/json"\n'
        f"data = {_curl_config_value(payload)}\n"
        "max-time = 15\n"
    )
    try:
        result = subprocess.run(
            ["curl", "-sS", "--config", "-"],
            input=curl_config,
            capture_output=True,
            text=True,
            timeout=17,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        print(f"SUPERVISOR_TELEGRAM_ERR: {type(err).__name__}: {err}", flush=True)
        return False
    if result.returncode != 0:
        print(f"SUPERVISOR_TELEGRAM_ERR: {result.stderr.strip()}", flush=True)
        return False
    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError as err:
        print(f"SUPERVISOR_TELEGRAM_RESPONSE_ERR: {err}", flush=True)
        return False
    return isinstance(response, dict) and response.get("ok") is True


def _acquire_singleton_lock(lock_path=LOCK_FILE):
    """Obtains a non-blocking platform lock so only one supervisor instance can run."""
    os.makedirs(os.path.dirname(os.path.abspath(lock_path)), exist_ok=True)
    lock_file = open(lock_path, "a+b")
    try:
        try:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except ImportError:
            import msvcrt
            lock_file.seek(0)
            if not lock_file.read(1):
                lock_file.write(b"\0")
                lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as err:
        lock_file.close()
        if err.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            return None
        raise
    return lock_file


def run_supervisor_cycle(registry_path=REGISTRY_FILE, status_path=STATUS_FILE, now_ts=None):
    """Runs one registry and service-health cycle and returns the persisted status object."""
    current_time = time.time() if now_ts is None else float(now_ts)
    services = ensure_services_registry(registry_path)
    previous_status = _load_status(status_path)
    previous_services = previous_status.get("services", {})
    current_services = {}
    alerts = []
    for service_name, service_config in services.items():
        if not isinstance(service_config, dict):
            raise ValueError(f"Service {service_name!r} configuration must be an object")
        session_name = str(service_config.get("session", "") or "").strip()
        if session_name:
            pane_lines, capture_error = _capture_tmux_tail(session_name)
            if capture_error:
                print(
                    f"TECH_ISSUES_CAPTURE_ERR {service_name}: {capture_error}",
                    flush=True,
                )
            else:
                try:
                    _record_tech_issues(service_name, pane_lines)
                except (OSError, TypeError, ValueError) as issue_err:
                    print(
                        f"TECH_ISSUES_WRITE_ERR {service_name}: "
                        f"{type(issue_err).__name__}: {issue_err}",
                        flush=True,
                    )
        service_state = supervise_service(
            service_name,
            service_config,
            previous_services.get(service_name),
            current_time,
        )
        current_services[service_name] = service_state
        previous_state = previous_services.get(service_name, {})
        if service_state.get("state") != previous_state.get("state") and service_state.get("state") in ("RESTART_FAILED", "ANTI_BOOTLOOP_BLOCKED"):
            alerts.append(f"{service_name}: {service_state.get('state')} — {service_state.get('details', '')}")

    status = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "supervisor": {"poll_interval_sec": POLL_INTERVAL_SEC, "grace_period_sec": GRACE_PERIOD_SEC},
        "services": current_services,
    }
    _write_status(status_path, status)
    try:
        import auto_repair_mod
        autofix_results = auto_repair_mod.poll_and_autofix_ecosystem_issues("cryptopro")
        for result in autofix_results:
            print(
                f"ECOSYSTEM_AUTOFIX {result['id']}: {result['status']}",
                flush=True,
            )
    except (ImportError, OSError, RuntimeError, TypeError, ValueError) as autofix_err:
        print(
            f"ECOSYSTEM_AUTOFIX_CYCLE_ERR: {type(autofix_err).__name__}: {autofix_err}",
            flush=True,
        )
    if alerts:
        send_telegram_alert("🛡️ Ecosystem Supervisor\n" + "\n".join(alerts))
    return status


def main():
    """Runs the singleton supervisor loop, polling the shared ecosystem every 180 seconds."""
    lock_file = _acquire_singleton_lock()
    if lock_file is None:
        print("MASTER_SUPERVISOR_ALREADY_RUNNING", flush=True)
        return
    try:
        while True:
            try:
                status = run_supervisor_cycle()
                print(
                    f"ECOSYSTEM_STATUS {status['updated_at_utc']} "
                    f"services={len(status['services'])}",
                    flush=True,
                )
            except (OSError, ValueError, TypeError, json.JSONDecodeError) as err:
                print(f"MASTER_SUPERVISOR_CYCLE_ERR: {type(err).__name__}: {err}", flush=True)
            time.sleep(POLL_INTERVAL_SEC)
    except KeyboardInterrupt:
        print("MASTER_SUPERVISOR_STOPPED", flush=True)
    finally:
        lock_file.close()


if __name__ == "__main__":
    main()
