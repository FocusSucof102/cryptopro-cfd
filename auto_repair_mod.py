import os, re, json, shutil, subprocess, py_compile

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
    "rgm": "import risk_guard_mod as rgm", "tdm": "import time_decay_mod as tdm", "orch": "import orchestrator as orch"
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
        qa_history_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qa_health_history.json")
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

def run_self_healing_repair():
    """Autonomicznie leczy pliki JSON, blokady Git, wciecia, importy i cofa bledy krytyczne."""
    repairs = []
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
    for fn in sorted(os.listdir(".")):
        if fn.endswith(".py"):
            repairs.extend(heal_python_file(fn))
            try: py_compile.compile(fn, doraise=True)
            except Exception:
                if subprocess.run(["git", "checkout", "--", fn], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                    repairs.append(f"Git rollback: {fn}")
    return repairs
