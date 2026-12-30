import os, re, json, shutil, subprocess, py_compile, ast
import tempfile, threading
from datetime import datetime, timezone

ECOSYSTEM_DIR = os.path.join(os.path.expanduser("~"), ".ecosystem")
TECH_ISSUES_BUS_FILE = os.path.join(ECOSYSTEM_DIR, "tech_issues_bus.jsonl")
QA_HEALTH_HISTORY_FILE = os.path.join(os.getcwd(), "qa_health_history.json")
_TECH_ISSUES_LOCK = threading.RLock()
AUTOFIX_TARGETS = {"cryptopro": "crypto_pro.py"}

JSON_DEFAULTS = {
    "tuner_state.json": {"min_prob": 58, "scan_floor": 45, "sl_mult": 1.0, "active_tiers": ["PLATINUM", "GOLD"], "last_tune_ts": 0, "notes": "Auto-repaired"},
    "active_positions.json": [], "module_heartbeats.json": {}, "bitbase_blacklist.json": [],
    "market_shadow_lab.json": [], "wild_market_lab.json": [], "micro_market_lab.json": [],
    "qa_health_history.json": [], "evolution_champion.json": {}, "meta_brain_weights.json": {},
    "nzt_synapses.json": {}, "ai_decisions_log.json": [], "funnel_stats.json": {},
    "risk_config.json": {"capital_usdt": 200.0, "risk_pct": 1.0, "max_drawdown_pct": 6.0, "current_drawdown_pct": 0.0, "safe_lock_active": False},
    "time_decay_state.json": {"active": False, "cutoff_minutes": 360, "verdict": "KEPT_AS_RESEARCH"},
    "daily_guard.json": {"date": "", "base_capital": 200.0, "realized_pnl_usdt": 0.0, "consecutive_sl": 0, "locked": False, "lock_until_date": None, "lock_reason": "", "lock_notified": False, "closed_trades": []}
}

ALIAS_IMPORTS = {
    "apm": "import alpha_pro_mod as apm", "atm": "import auto_tuner_mod as atm", "wd": "import watchdog_mod as wd",
    "sam": "import session_analytics_mod as sam", "sdm": "import sniper_doctor_mod as sdm", "ssl": "import smart_sl_mod as ssl",
    "iom": "import inst_orderflow_mod as iom", "aqm": "import ai_quant_mod as aqm", "elm": "import evolution_lab_mod as elm",
    "fqm": "import future_quantum_mod as fqm", "qnm": "import quantum_nash_mod as qnm", "qep": "import quant_edge_pro_mod as qep",
    "mbm": "import meta_brain_mod as mbm", "nzt": "import nzt_cortex_mod as nzt", "r24": "import report_24h_mod as r24",
    "rgm": "import risk_guard_mod as rgm", "paid": "import paper_ai_distiller_mod as paid", "tdm": "import time_decay_mod as tdm", "orch": "import orchestrator as orch"
}

def heal_python_file(fn):
    """Wieloprzebiegowo naprawia wciecia, brakujace importy i skladnie pliku .py."""
    fixed = []
    for _ in range(8):
        try:
            py_compile.compile(fn, doraise=True)
            break
        except Exception as exc:
            lines = open(fn, encoding="utf-8").read().splitlines()
            ln = getattr(exc, "lineno", 0) or 0
            if 1 < ln <= len(lines):
                prev_ind = len(lines[ln - 2]) - len(lines[ln - 2].lstrip())
                if lines[ln - 2].rstrip().endswith(":"): prev_ind += 4
                lines[ln - 1] = (" " * prev_ind) + lines[ln - 1].lstrip()
                open(fn, "w", encoding="utf-8").write("\n".join(lines) + "\n")
                fixed.append(f"wciecie:{fn}:{ln}")
            else:
                break
    raw = open(fn, encoding="utf-8").read()
    for alias, imp_line in ALIAS_IMPORTS.items():
        if re.search(rf"\b{alias}\.", raw) and imp_line not in raw:
            raw = imp_line + "\n" + raw
            open(fn, "w", encoding="utf-8").write(raw)
            fixed.append(f"import:{alias}->{fn}")
    return fixed


def _acquire_tech_issues_lock(lock_path):
    """Acquires the shared technical issue bus lock used by the supervisor."""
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


def _release_tech_issues_lock(lock_file):
    """Releases the shared technical issue bus lock."""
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


def _atomic_write_tech_issue_bus(bus_path, issues):
    """Atomically rewrites the technical issue bus as newline-delimited JSON."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=os.path.dirname(os.path.abspath(bus_path)),
            prefix=".tech-issues-",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            for issue in issues:
                temporary_file.write(json.dumps(issue, ensure_ascii=False, separators=(",", ":")) + "\n")
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, bus_path)
    except (OSError, TypeError, ValueError):
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise


def _load_tech_issue_rows(bus_path):
    """Loads valid JSONL issue records and reports malformed lines without hiding them."""
    issues = []
    if not os.path.exists(bus_path):
        return issues
    with open(bus_path, "r", encoding="utf-8") as bus_file:
        for line_number, line in enumerate(bus_file, 1):
            if not line.strip():
                continue
            try:
                issue = json.loads(line)
            except json.JSONDecodeError as err:
                print(f"TECH_ISSUES_BUS_JSON_ERR line={line_number}: {err}", flush=True)
                continue
            if isinstance(issue, dict):
                issues.append(issue)
    return issues


def _atomic_write_source(source_path, source_text):
    """Atomically replaces a Python source file with validated UTF-8 text."""
    temporary_path = source_path + ".autofix.tmp"
    try:
        with open(temporary_path, "w", encoding="utf-8", newline="") as source_file:
            source_file.write(source_text)
            source_file.flush()
            os.fsync(source_file.fileno())
        os.replace(temporary_path, source_path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)


def _record_autofix_qa_incident(issue, details):
    """Persists a failed or unavailable autofix as an acknowledged QA incident."""
    history_path = QA_HEALTH_HISTORY_FILE
    if os.path.exists(history_path):
        with open(history_path, "r", encoding="utf-8") as history_file:
            history = json.load(history_file)
        if not isinstance(history, list):
            raise ValueError("qa_health_history.json must contain a JSON list")
    else:
        history = []
    issue_id = str(issue.get("id", ""))
    if any(
        isinstance(entry, dict)
        and str(entry.get("tech_issue_id", "")) == issue_id
        for entry in history
    ):
        return False
    history.append({
        "ts": datetime.now(timezone.utc).isoformat(),
        "status": "ACKNOWLEDGED",
        "location": f"{str(issue.get('target_service', 'unknown'))}.tmux_session",
        "error": str(issue.get("error_snippet", ""))[:1200],
        "check": "ECOSYSTEM_AUTOFIX",
        "source": "auto_repair_mod.poll_and_autofix_ecosystem_issues",
        "tech_issue_id": issue_id,
        "autofix_result": str(details or "")[:1200],
    })
    _atomic_write_qa_history(history_path, history)
    return True


def _set_tech_issue_status(issue_id, status, details=""):
    """Updates one claimed issue status under the shared supervisor file lock."""
    bus_path = TECH_ISSUES_BUS_FILE
    lock_path = bus_path + ".lock"
    with _TECH_ISSUES_LOCK:
        lock_file = _acquire_tech_issues_lock(lock_path)
        try:
            issues = _load_tech_issue_rows(bus_path)
            changed = False
            timestamp_key = "resolved_at_utc" if status == "RESOLVED" else "acknowledged_at_utc"
            for issue in issues:
                if str(issue.get("id", "")) == str(issue_id) and issue.get("status") == "PROCESSING":
                    issue["status"] = status
                    issue[timestamp_key] = datetime.now(timezone.utc).isoformat()
                    if details:
                        issue["resolution_details"] = str(details)[:1200]
                    changed = True
                    break
            if changed:
                _atomic_write_tech_issue_bus(bus_path, issues)
            return changed
        finally:
            _release_tech_issues_lock(lock_file)


def _apply_autofix_patch(issue, service_name):
    """Applies one narrowly scoped Gemini replacement and validates it with smart_verify."""
    target_name = AUTOFIX_TARGETS.get(service_name)
    if not target_name:
        raise ValueError(f"No safe autofix target is configured for {service_name}")
    target_path = os.path.join(os.getcwd(), target_name)
    if not os.path.isfile(target_path):
        raise FileNotFoundError(f"Autofix target does not exist: {target_name}")

    import ai_evolution_agent
    if not ai_evolution_agent.get_api_key():
        raise RuntimeError("Gemini API key is not configured")
    patch = ai_evolution_agent.propose_technical_patch(issue, target_name)
    if patch.get("target_file") != target_name:
        raise ValueError("Autofix proposal targeted a different source file")

    with open(target_path, "r", encoding="utf-8") as source_file:
        original_source = source_file.read()
    old_text = patch["old_text"]
    new_text = patch["new_text"]
    if original_source.count(old_text) != 1:
        raise ValueError("Autofix old_text must match exactly once in the target source")

    original_tree = ast.parse(original_source, filename=target_name)
    source_lines = original_source.splitlines(keepends=True)
    line_offsets = [0]
    for source_line in source_lines:
        line_offsets.append(line_offsets[-1] + len(source_line))
    replacement_start = original_source.index(old_text)
    replacement_end = replacement_start + len(old_text)
    inside_function_body = False
    for node in original_tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            body_start = line_offsets[node.body[0].lineno - 1]
            body_end = line_offsets[node.end_lineno] if node.end_lineno < len(line_offsets) else len(original_source)
            if body_start <= replacement_start and replacement_end <= body_end:
                inside_function_body = True
                break
    if not inside_function_body:
        raise ValueError("Autofix replacement must stay inside an existing function body")

    candidate_source = original_source.replace(old_text, new_text, 1)
    candidate_tree = ast.parse(candidate_source, filename=target_name)
    original_definitions = [
        (type(node).__name__, node.name)
        for node in original_tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    candidate_definitions = [
        (type(node).__name__, node.name)
        for node in candidate_tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    original_imports = [
        ast.dump(node)
        for node in original_tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    candidate_imports = [
        ast.dump(node)
        for node in candidate_tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    definition_names = [name for _, name in candidate_definitions]
    if (
        original_definitions != candidate_definitions
        or original_imports != candidate_imports
        or len(definition_names) != len(set(definition_names))
    ):
        raise ValueError("Autofix may not alter top-level definitions or imports")

    backup_dir = os.path.join(os.path.dirname(target_path), ".autofix_backups")
    os.makedirs(backup_dir, exist_ok=True)
    backup_name = (
        f"{target_name}.{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}."
        f"{str(issue.get('id', 'issue'))[:8]}.bak"
    )
    backup_path = os.path.join(backup_dir, backup_name)
    shutil.copy2(target_path, backup_path)
    _atomic_write_source(target_path, candidate_source)
    try:
        import smart_verify
        smart_verify.check_ast_and_scope(target_path)
        with open(target_path, "r", encoding="utf-8") as updated_file:
            if updated_file.read() != candidate_source:
                raise RuntimeError("smart_verify changed the candidate source unexpectedly")
    except (ImportError, OSError, RuntimeError, SyntaxError, TypeError, ValueError) as err:
        try:
            _atomic_write_source(target_path, original_source)
        except OSError as rollback_error:
            raise RuntimeError(
                f"Autofix validation failed ({err}); rollback failed ({rollback_error})"
            ) from rollback_error
        raise RuntimeError(f"Autofix validation failed and was rolled back: {err}") from err
    return {
        "target_file": target_name,
        "backup_file": backup_path,
        "model": patch.get("model", ""),
        "explanation": patch.get("explanation", ""),
    }


def _atomic_write_qa_history(history_path, history):
    """Atomically persists QA incidents queued from ecosystem technical issues."""
    temporary_path = history_path + ".tmp"
    try:
        with open(temporary_path, "w", encoding="utf-8") as history_file:
            json.dump(history, history_file, ensure_ascii=False, indent=2)
            history_file.write("\n")
            history_file.flush()
            os.fsync(history_file.fileno())
        os.replace(temporary_path, history_path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)


def poll_ecosystem_tech_issues(service_name="cryptopro"):
    """Queues OPEN ecosystem issues into QA history, then marks them ACKNOWLEDGED."""
    normalized_service = str(service_name or "").strip().casefold()
    if not normalized_service:
        raise ValueError("service_name must not be empty")
    bus_path = TECH_ISSUES_BUS_FILE
    if not os.path.exists(bus_path):
        return []

    os.makedirs(os.path.dirname(os.path.abspath(bus_path)), exist_ok=True)
    lock_path = bus_path + ".lock"
    with _TECH_ISSUES_LOCK:
        lock_file = _acquire_tech_issues_lock(lock_path)
        try:
            issues = []
            with open(bus_path, "r", encoding="utf-8") as bus_file:
                for line_number, line in enumerate(bus_file, 1):
                    if not line.strip():
                        continue
                    try:
                        issue = json.loads(line)
                    except json.JSONDecodeError as err:
                        print(f"TECH_ISSUES_BUS_JSON_ERR line={line_number}: {err}", flush=True)
                        continue
                    if isinstance(issue, dict):
                        issues.append(issue)

            pending = [
                issue for issue in issues
                if str(issue.get("target_service", "")).strip().casefold() == normalized_service
                and str(issue.get("status", "")).strip().upper() == "OPEN"
                and str(issue.get("id", "")).strip()
            ]
            if not pending:
                return []

            history_path = QA_HEALTH_HISTORY_FILE
            if os.path.exists(history_path):
                with open(history_path, "r", encoding="utf-8") as history_file:
                    history = json.load(history_file)
                if not isinstance(history, list):
                    raise ValueError("qa_health_history.json must contain a JSON list")
            else:
                history = []
            known_issue_ids = {
                str(entry.get("tech_issue_id", ""))
                for entry in history
                if isinstance(entry, dict)
            }
            added_incidents = []
            for issue in pending:
                issue_id = str(issue["id"])
                if issue_id in known_issue_ids:
                    continue
                incident = {
                    "ts": str(issue.get("timestamp_utc") or datetime.now(timezone.utc).isoformat()),
                    "status": "UNRESOLVED",
                    "location": f"{normalized_service}.tmux_session",
                    "error": str(issue.get("error_snippet", ""))[:1200],
                    "check": "ECOSYSTEM_TECH_ISSUE_BUS",
                    "source": "master_supervisor",
                    "target_service": normalized_service,
                    "tech_issue_id": issue_id,
                }
                history.append(incident)
                added_incidents.append(incident)
                known_issue_ids.add(issue_id)
            if added_incidents:
                _atomic_write_qa_history(history_path, history)

            acknowledged_at = datetime.now(timezone.utc).isoformat()
            pending_ids = {str(issue["id"]) for issue in pending}
            for issue in issues:
                if str(issue.get("id", "")) in pending_ids:
                    issue["status"] = "ACKNOWLEDGED"
                    issue["acknowledged_at_utc"] = acknowledged_at
            _atomic_write_tech_issue_bus(bus_path, issues)
            return pending
        finally:
            _release_tech_issues_lock(lock_file)


def poll_and_autofix_ecosystem_issues(service_name="cryptopro"):
    """Claims OPEN issues, tests a minimal AI patch, and resolves or queues each issue."""
    normalized_service = str(service_name or "").strip().casefold()
    if not normalized_service:
        raise ValueError("service_name must not be empty")
    bus_path = TECH_ISSUES_BUS_FILE
    if not os.path.exists(bus_path):
        return []

    os.makedirs(os.path.dirname(os.path.abspath(bus_path)), exist_ok=True)
    lock_path = bus_path + ".lock"
    now = datetime.now(timezone.utc)
    with _TECH_ISSUES_LOCK:
        lock_file = _acquire_tech_issues_lock(lock_path)
        try:
            issues = _load_tech_issue_rows(bus_path)
            changed = False
            for issue in issues:
                if str(issue.get("status", "")).upper() != "PROCESSING":
                    continue
                try:
                    processing_at = datetime.fromisoformat(
                        str(issue.get("processing_at_utc", "")).replace("Z", "+00:00")
                    )
                    if processing_at.tzinfo is None:
                        processing_at = processing_at.replace(tzinfo=timezone.utc)
                    stale = (now - processing_at).total_seconds() > 3600.0
                except (TypeError, ValueError, OverflowError):
                    stale = True
                if stale:
                    issue["status"] = "OPEN"
                    issue.pop("processing_at_utc", None)
                    changed = True

            pending = [
                issue for issue in issues
                if str(issue.get("target_service", "")).strip().casefold() == normalized_service
                and str(issue.get("status", "")).strip().upper() == "OPEN"
                and str(issue.get("id", "")).strip()
            ]
            for issue in pending:
                issue["status"] = "PROCESSING"
                issue["processing_at_utc"] = now.isoformat()
                changed = True
            if changed:
                _atomic_write_tech_issue_bus(bus_path, issues)
        finally:
            _release_tech_issues_lock(lock_file)

    results = []
    for issue in pending:
        issue_id = str(issue["id"])
        try:
            patch_result = _apply_autofix_patch(issue, normalized_service)
            final_status = "RESOLVED"
            details = (
                f"Validated {patch_result['target_file']} with ast.parse and "
                f"smart_verify.check_ast_and_scope; backup={patch_result['backup_file']}"
            )
            if patch_result.get("explanation"):
                details += f"; {patch_result['explanation']}"
        except (ImportError, OSError, RuntimeError, SyntaxError, TypeError, ValueError) as err:
            final_status = "ACKNOWLEDGED"
            details = f"{type(err).__name__}: {err}"
            try:
                _record_autofix_qa_incident(issue, details)
            except (OSError, TypeError, ValueError) as qa_err:
                print(
                    f"ECOSYSTEM_AUTOFIX_QA_ERR {issue_id}: "
                    f"{type(qa_err).__name__}: {qa_err}",
                    flush=True,
                )
                continue
        try:
            status_updated = _set_tech_issue_status(issue_id, final_status, details)
        except (OSError, TypeError, ValueError) as bus_err:
            print(
                f"ECOSYSTEM_AUTOFIX_STATUS_ERR {issue_id}: "
                f"{type(bus_err).__name__}: {bus_err}",
                flush=True,
            )
            continue
        if not status_updated:
            print(f"ECOSYSTEM_AUTOFIX_STATUS_MISSING: {issue_id}", flush=True)
            continue
        results.append({
            "id": issue_id,
            "status": final_status,
            "details": details[:1200],
        })
    return results


def run_synthetic_pipeline_canary():
    """Runs read-only synthetic checks across risk modules and records failures in QA history."""
    token = "SYNTH_CANARY_USDT"
    try:
        from datetime import datetime, timezone
        import cluster_liquidation_mod
        import quant_arsenal_mod
        import regime_predictor_mod
        import self_learning_loop_mod

        regime = regime_predictor_mod.compute_market_regime(60.0, 0.0001, 0.9, 0.4)
        if regime.get("regime") not in regime_predictor_mod.VALID_REGIMES:
            raise ValueError("Regime predictor returned an unsupported regime")

        vpin = quant_arsenal_mod.calc_vpin_toxicity([80.0, 70.0], [20.0, 30.0])
        if not 0.0 <= float(vpin["vpin"]) <= 1.0:
            raise ValueError("VPIN result is outside [0, 1]")

        slippage = quant_arsenal_mod.check_orderbook_slippage(50000.0, 250.0)
        if not slippage["allowed"] or not 0.05 <= float(slippage["est_slippage_pct"]) <= 0.15:
            raise ValueError("Order-book slippage canary did not pass its expected range")

        lead_lag = quant_arsenal_mod.detect_lead_lag_decoupling(
            [0.01, -0.02, 0.03],
            [0.012, -0.018, 0.028],
        )
        if not -1.0 <= float(lead_lag["corr"]) <= 1.0:
            raise ValueError("Lead-lag correlation is outside [-1, 1]")

        kelly = quant_arsenal_mod.calc_fractional_kelly(70.0, 2.5, fraction=0.25, fee_r=0.07)
        if not 0.5 <= float(kelly) <= 1.35:
            raise ValueError("Fractional Kelly multiplier is outside its safe range")

        cluster = cluster_liquidation_mod.check_cluster_risk_cap(
            token,
            [{"symbol": token, "risk": 0.0, "tracked_as": "OBSTAWIONE"}],
        )
        if not cluster["allowed"]:
            raise ValueError(f"Synthetic cluster-risk check failed: {cluster['reason']}")

        magnet = cluster_liquidation_mod.calc_liquidation_magnet(
            100.0, 105.0, 95.0, 0.0002, 1.0,
        )
        if magnet["magnet_side"] not in ("LONG_LIQ", "SHORT_LIQ", "NONE"):
            raise ValueError("Liquidation-magnet side is unsupported")

        calibration = self_learning_loop_mod.get_calibration_multiplier(regime["regime"], "CANARY")
        if not 0.95 <= float(calibration) <= 1.05:
            raise ValueError("Calibration multiplier is outside its safe range")

        details = (
            f"{token}: PASS; regime={regime['regime']}; vpin={vpin['vpin']}; "
            f"slippage={slippage['est_slippage_pct']}%; corr={lead_lag['corr']}; "
            f"kelly={kelly}; cluster={cluster['cluster']}; "
            f"magnet={magnet['magnet_side']}; calibration={calibration}"
        )
        return {"ok": True, "details": details}
    except Exception as err:
        details = f"{type(err).__name__}: {err}"
        qa_history_path = os.path.join(os.getcwd(), "qa_health_history.json")
        incident = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "status": "UNRESOLVED",
            "location": "auto_repair_mod.run_synthetic_pipeline_canary",
            "error": details,
            "check": "SYNTHETIC_PIPELINE_CANARY",
        }
        try:
            if os.path.exists(qa_history_path):
                with open(qa_history_path, "r", encoding="utf-8") as history_file:
                    qa_history = json.load(history_file)
                if not isinstance(qa_history, list):
                    raise ValueError("qa_health_history.json must contain a JSON list")
            else:
                qa_history = []
            qa_history.append(incident)
            temporary_path = qa_history_path + ".tmp"
            try:
                with open(temporary_path, "w", encoding="utf-8") as history_file:
                    json.dump(qa_history, history_file, ensure_ascii=False, indent=2)
                    history_file.write("\n")
                os.replace(temporary_path, qa_history_path)
            finally:
                if os.path.exists(temporary_path):
                    os.remove(temporary_path)
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as incident_err:
            details += f"; QA incident append failed: {type(incident_err).__name__}: {incident_err}"
        return {"ok": False, "details": details}


def enforce_singleton_bot():
    """Upewnia sie, ze dziala tylko jedna instancja crypto_pro.py (eliminacja bledu HTTP 409)."""
    try:
        out = subprocess.check_output(["pgrep", "-f", "crypto_pro.py"], text=True).strip().splitlines()
        pids = sorted(int(p) for p in out if p.strip().isdigit() and int(p) != os.getpid())
        if len(pids) > 1:
            for old_pid in pids[:-1]:
                os.kill(old_pid, 9)
            return f"SingletonGuard: usunieto {len(pids)-1} duplikat(y) crypto_pro.py"
    except Exception:
        pass
    return ""

def run_self_healing_repair():
    """Autonomicznie leczy pliki JSON, blokady Git, wciecia, importy i cofa bledy krytyczne."""
    repairs = []
    sg_msg = enforce_singleton_bot()
    if sg_msg:
        repairs.append(sg_msg)
    if os.path.exists(".git/index.lock"):
        try: os.remove(".git/index.lock"); repairs.append("Usunieto .git/index.lock")
        except Exception: pass
    for jf, def_v in JSON_DEFAULTS.items():
        if not os.path.exists(jf):
            json.dump(def_v, open(jf, "w", encoding="utf-8"), indent=2)
        else:
            try: json.load(open(jf, encoding="utf-8"))
            except Exception:
                shutil.copy2(jf, jf + ".corrupt.bak")
                json.dump(def_v, open(jf, "w", encoding="utf-8"), indent=2)
                repairs.append(f"Naprawiono JSON: {jf}")
    qa_history_file = "qa_health_history.json"
    if os.path.exists(qa_history_file):
        qa_history = json.load(open(qa_history_file, encoding="utf-8"))
        if isinstance(qa_history, list):
            last_pass = max(
                (index for index, entry in enumerate(qa_history)
                 if isinstance(entry, dict) and entry.get("status") == "PASS"),
                default=-1,
            )
            resolved_count = 0
            for index, entry in enumerate(qa_history):
                if index < last_pass and isinstance(entry, dict) and entry.get("status") == "UNRESOLVED":
                    entry["status"] = "RESOLVED"
                    resolved_count += 1
            if resolved_count:
                json.dump(qa_history, open(qa_history_file, "w", encoding="utf-8"), indent=2)
                repairs.append(f"Rozwiazano stare wpisy QA: {resolved_count}")
    if os.path.exists("crypto_pro.py"):
        _cp_raw = open("crypto_pro.py", encoding="utf-8").read()
        if "bar_t = int(kl1[\"t\"].__getitem__(i) / 1000)" in _cp_raw:
            _cp_raw = _cp_raw.replace("bar_t = int(kl1[\"t\"].__getitem__(i) / 1000)", "bar_t = int(kl1[\"t\"].__getitem__(i) / 1000) if \"t\" in kl1 else t0 + i * (60 if tf_aud == \"1m\" else 300)")
            open("crypto_pro.py", "w", encoding="utf-8").write(_cp_raw)
            repairs.append("Naprawiono brak klucza t w audit_cfd_history_1m")
    for fn in sorted(os.listdir(".")):
        if fn.endswith(".py"):
            repairs.extend(heal_python_file(fn))
            try: py_compile.compile(fn, doraise=True)
            except Exception:
                if subprocess.run(["git", "checkout", "--", fn], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                    repairs.append(f"Git rollback: {fn}")
    return repairs

def compile_source(fn):
    """Kompiluje plik zrodlowy Pythona i weryfikuje skladnie dla smart_verify."""
    py_compile.compile(fn, doraise=True)
    return True


