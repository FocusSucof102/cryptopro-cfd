import os, json, time, threading
from datetime import datetime
import math

HB_FILE = "module_heartbeats.json"
WORKERS = {}

LIMITS_SEC = {
    "cfd_live_scanner": (2100, "Skaner CFD TOP-60 (cykl 15m)"),
    "fast_guardian_60s": (300, "Radar Pozycji 60s (cykl 1m)"),
    "market_labs_30m": (3900, "Laboratoria Rynkowe 24/7 (cykl 30m)"),
    "macro_pump_dump_30m": (3900, "Radar Pump & Dump 7 Wzorcow (cykl 30m)"),
    "github_sync_5m": (900, "GitHub Auto-Sync & Paczka AI (cykl 5m)")
}

def register_worker(module_name, target_fn):
    """Rejestruje funkcje robocza modulu na potrzeby bezpiecznego restartu (Auto-Healing)."""
    WORKERS[module_name] = target_fn

def beat(module_name, note="OK"):
    """Zapisuje sygnal zycia (heartbeat) i zeruje licznik brakow wpisu."""
    try:
        data = json.load(open(HB_FILE, encoding="utf-8")) if os.path.exists(HB_FILE) else {}
        prev = data.get(module_name, {})
        data[module_name] = {
            "ts": time.time(),
            "time_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": str(note)[:120],
            "misses": 0,
            "restarts": int(prev.get("restarts", 0))
        }
        json.dump(data, open(HB_FILE, "w", encoding="utf-8"), indent=2)
    except Exception:
        pass

def check_and_heal_modules():
    """Sprawdza aktywnosc modulow; po 3 brakach restartuje watek bez utraty danych."""
    if not os.path.exists(HB_FILE): return [], []
    try: data = json.load(open(HB_FILE, encoding="utf-8"))
    except Exception: return [], []
    now_t, healed, critical = time.time(), [], []
    for mod_key, (max_sec, label) in LIMITS_SEC.items():
        info = data.get(mod_key)
        if not info: continue
        if int(now_t - float(info.get("ts", now_t))) > max_sec:
            misses = int(info.get("misses", 0)) + 1
            restarts = int(info.get("restarts", 0))
            info["misses"] = misses
            if misses >= 3 and mod_key in WORKERS and restarts < 3:
                threading.Thread(target=WORKERS[mod_key], daemon=True).start()
                info.update({"ts": now_t, "misses": 0, "restarts": restarts + 1, "note": f"Auto-restart #{restarts + 1}"})
                healed.append(f"🔄 <b>{label}</b> — zrestartowano po 3 brakach (restart #{restarts + 1}, dane zachowane)")
            elif restarts >= 3:
                critical.append(f"🚨 <b>{label}</b> — nie odpowiada mimo 3 restartow!")
    json.dump(data, open(HB_FILE, "w", encoding="utf-8"), indent=2)
    return healed, critical

def check_stalled_modules():
    """Zwraca liste krytycznie zawieszonych modulow dla audytora QA 5.0."""
    _, crit = check_and_heal_modules()
    return crit

def check_scheduled_tasks_sla(cp_mod):
    """Runs overdue canary and 24-hour report checks and returns user-facing alerts."""
    sla_seconds = 88200
    now_ts = time.time()
    alerts = []

    canary_path = "canary_state.json"
    canary_state = {}
    canary_read_error = ""
    try:
        if os.path.exists(canary_path):
            with open(canary_path, "r", encoding="utf-8") as state_file:
                canary_state = json.load(state_file)
            if not isinstance(canary_state, dict):
                raise ValueError("canary state must be a JSON object")
    except (OSError, json.JSONDecodeError, UnicodeError, ValueError) as err:
        canary_state = {}
        canary_read_error = f"{type(err).__name__}: {err}"

    try:
        canary_ts = float(canary_state.get("last_run_ts", 0.0))
    except (TypeError, ValueError):
        canary_ts = 0.0
    if not math.isfinite(canary_ts) or canary_ts <= 0.0 or now_ts - canary_ts > sla_seconds:
        import auto_repair_mod

        try:
            result = auto_repair_mod.run_synthetic_pipeline_canary()
            if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
                result = {"ok": False, "details": "Canary zwrócił nieprawidłowy wynik"}
        except Exception as err:
            result = {"ok": False, "details": f"{type(err).__name__}: {err}"}

        canary_state = {
            "last_run_ts": time.time(),
            "ok": result["ok"],
            "details": str(result.get("details", ""))[:1200],
        }
        try:
            temporary_path = canary_path + ".tmp"
            with open(temporary_path, "w", encoding="utf-8") as state_file:
                json.dump(canary_state, state_file, ensure_ascii=False, indent=2)
                state_file.write("\n")
            os.replace(temporary_path, canary_path)
        except (OSError, TypeError, ValueError) as err:
            alerts.append(f"⚠️ Nie zapisano canary_state.json: {type(err).__name__}")

        details = canary_state["details"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if result["ok"]:
            alerts.append(f"🧪 <b>Canary Test SLA:</b> test zakończony PASS. <code>{details}</code>")
        else:
            alerts.append(f"🚨 <b>Canary Test SLA:</b> test nie przeszedł. <code>{details}</code>")
        if canary_read_error:
            safe_read_error = canary_read_error.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            alerts.append(f"⚠️ Poprzedni stan Canary był nieczytelny: {safe_read_error}")

    report_path = "sprint_24h_state.json"
    report_state = None
    try:
        if os.path.exists(report_path):
            with open(report_path, "r", encoding="utf-8") as state_file:
                report_state = json.load(state_file)
            if not isinstance(report_state, dict):
                raise ValueError("report state must be a JSON object")
    except (OSError, json.JSONDecodeError, UnicodeError, ValueError) as err:
        alerts.append(f"⚠️ Nie można odczytać sprint_24h_state.json: {type(err).__name__}")

    if isinstance(report_state, dict) and not report_state.get("reported"):
        try:
            report_start_ts = float(report_state.get("start_ts", 0.0))
        except (TypeError, ValueError):
            report_start_ts = 0.0
        if math.isfinite(report_start_ts) and report_start_ts > 0.0 and now_ts - report_start_ts > sla_seconds:
            import report_24h_mod as r24

            try:
                report_sent = r24.check_and_build_24h_report(cp_mod, force=True)
                if not report_sent:
                    alerts.append("🚨 <b>Raport 24H SLA:</b> wymuszenie nie potwierdziło utworzenia raportu.")
                else:
                    try:
                        with open(report_path, "r", encoding="utf-8") as state_file:
                            sent_state = json.load(state_file)
                        if not isinstance(sent_state, dict):
                            raise ValueError("report state must be a JSON object")
                        next_state = {
                            "start_ts": time.time(),
                            "start_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "reported": False,
                            "telegram_attachment_sent": bool(sent_state.get("telegram_attachment_sent", False)),
                        }
                        temporary_path = report_path + ".tmp"
                        with open(temporary_path, "w", encoding="utf-8") as state_file:
                            json.dump(next_state, state_file, ensure_ascii=False, indent=2)
                            state_file.write("\n")
                        os.replace(temporary_path, report_path)
                    except (OSError, json.JSONDecodeError, UnicodeError, TypeError, ValueError) as err:
                        alerts.append(f"⚠️ Raport 24H wysłany, ale nie zresetowano zegara: {type(err).__name__}")
                    alerts.append("🚨 <b>Raport 24H SLA:</b> przekroczono 24,5 h; wymuszono raport i rozpoczęto nowy cykl.")
            except Exception as err:
                alerts.append(f"🚨 <b>Raport 24H SLA:</b> wymuszenie nie powiodło się: {type(err).__name__}")

    return alerts


