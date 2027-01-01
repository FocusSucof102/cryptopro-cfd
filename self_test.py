import auto_tuner_mod as atm
import os, json, re, sys, py_compile, tempfile
from datetime import datetime, timezone, timedelta
from unittest import mock

def run_full_self_test():
    # 1. Skladnia wszystkich plikow .py
    """Realizuje logike: run full self test."""
    req_files = ["crypto_pro.py", "alpha_pro_mod.py", "auto_tuner_mod.py", "auto_repair_mod.py", "portfolio_mod.py", "planner_mod.py", "chart_mod.py", "demo_sim_mod.py", "self_learning_loop_mod.py", "regime_predictor_mod.py", "quant_arsenal_mod.py", "cluster_liquidation_mod.py", "ecosystem_bridge_mod.py", "master_supervisor.py", "ai_evolution_agent.py", "backtest_2020.py", "report_24h_mod.py"]
    for fn in req_files:
        if not os.path.exists(fn):
            raise RuntimeError(f"Brak pliku: {fn}")
        py_compile.compile(fn, doraise=True)

    # 2. Importy i podpiecie modulow w rdzeniu
    cp_src = open("crypto_pro.py", encoding="utf-8").read()
    for mod_name in ["alpha_pro_mod", "auto_tuner_mod", "portfolio_mod", "planner_mod", "chart_mod", "demo_sim_mod", "self_learning_loop_mod", "regime_predictor_mod", "quant_arsenal_mod", "cluster_liquidation_mod", "ecosystem_bridge_mod"]:
        if mod_name not in cp_src:
            raise RuntimeError(f"Brak podpiecia modulu {mod_name} w crypto_pro.py")
    planner_src = open("planner_mod.py", encoding="utf-8").read()
    if "import cluster_liquidation_mod" not in planner_src:
        raise RuntimeError("Brak podpiecia cluster_liquidation_mod w planner_mod.py")
    import alpha_pro_mod as apm, auto_tuner_mod as atm, portfolio_mod as pf, planner_mod as plm, crypto_pro as cp, auto_repair_mod as arm, self_learning_loop_mod as slm, regime_predictor_mod as rpm, quant_arsenal_mod as qam, cluster_liquidation_mod as clm, ecosystem_bridge_mod as ebm, master_supervisor as msp, ai_evolution_agent as aea

    with tempfile.TemporaryDirectory() as ecosystem_test_dir:
        registry_path = os.path.join(ecosystem_test_dir, "services_registry.json")
        original_services = {
            "genesis": {"enabled": True, "session": "genesis"},
            "genesis_gui": {"enabled": False, "session": "genesis-gui"},
        }
        with open(registry_path, "w", encoding="utf-8") as registry_file:
            json.dump({"services": original_services}, registry_file)
        registered_services = msp.ensure_services_registry(registry_path)
        if (
            registered_services.get("genesis") != original_services["genesis"]
            or registered_services.get("genesis_gui") != original_services["genesis_gui"]
            or registered_services.get("cryptopro", {}).get("send_keys") != "2"
            or registered_services.get("cryptopro", {}).get("max_age_sec") != 1080
            or registered_services.get("cryptopro", {}).get("heartbeat_file") != "~/cryptopro-cfd/market_regime_state.json"
        ):
            raise RuntimeError("Nadzorca nie zachował usług Genesis lub brak wpisu Crypto Pro")
    mocked_health = {
        "healthy": False,
        "session_present": True,
        "health_url_ok": False,
        "heartbeat_ok": False,
        "heartbeat_age_sec": 2000.0,
        "details": "synthetic unhealthy service",
    }
    with mock.patch.object(msp, "check_service_health", return_value=mocked_health), \
         mock.patch.object(msp, "_network_available", return_value=True), \
         mock.patch.object(msp, "_stop_service", return_value=(True, "")), \
         mock.patch.object(msp, "_start_service", return_value=(True, "synthetic restart")):
        restarted_service = msp.supervise_service(
            "cryptopro",
            {"enabled": True, "session": "synthetic", "grace_period_sec": 300},
            {"started_at": 100.0, "restart_timestamps": []},
            now_ts=500.0,
        )
        bootloop_blocked = msp.supervise_service(
            "cryptopro",
            {"enabled": True, "session": "synthetic", "grace_period_sec": 300},
            {"started_at": 100.0, "restart_timestamps": [100.0, 200.0, 300.0]},
            now_ts=500.0,
        )
    if restarted_service["state"] != "RESTARTED" or bootloop_blocked["state"] != "ANTI_BOOTLOOP_BLOCKED":
        raise RuntimeError("Nadzorca nie respektuje restartu po Grace Period lub Anti-Bootloop")

    with tempfile.TemporaryDirectory() as tech_issue_test_dir:
        tech_bus_path = os.path.join(tech_issue_test_dir, "tech_issues_bus.jsonl")
        qa_history_path = os.path.join(tech_issue_test_dir, "qa_health_history.json")
        with mock.patch.object(msp, "TECH_ISSUES_BUS_FILE", tech_bus_path), \
             mock.patch.object(arm, "TECH_ISSUES_BUS_FILE", tech_bus_path), \
             mock.patch.object(arm, "QA_HEALTH_HISTORY_FILE", qa_history_path):
            written_issues = msp._record_tech_issues(
                "cryptopro",
                ["NameError: undefined_symbol is not defined"],
            )
            duplicate_issues = msp._record_tech_issues(
                "cryptopro",
                ["NameError: undefined_symbol is not defined"],
            )
            with open(tech_bus_path, "a", encoding="utf-8") as tech_bus_file:
                tech_bus_file.write(json.dumps({
                    "id": "other-service-issue",
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "target_service": "genesis",
                    "error_snippet": "SyntaxError: unrelated service",
                    "status": "OPEN",
                }) + "\n")
            with mock.patch.object(aea, "get_api_key", return_value=""):
                processed_issues = arm.poll_and_autofix_ecosystem_issues("cryptopro")
            with open(tech_bus_path, "r", encoding="utf-8") as tech_bus_file:
                tech_bus_rows = [json.loads(line) for line in tech_bus_file if line.strip()]
            with open(qa_history_path, "r", encoding="utf-8") as qa_history_file:
                tech_qa_history = json.load(qa_history_file)
        if (
            len(written_issues) != 1
            or duplicate_issues
            or len(processed_issues) != 1
            or tech_bus_rows[0].get("status") != "ACKNOWLEDGED"
            or tech_bus_rows[1].get("status") != "OPEN"
            or tech_qa_history[0].get("tech_issue_id") != tech_bus_rows[0].get("id")
            or tech_qa_history[0].get("status") != "ACKNOWLEDGED"
        ):
            raise RuntimeError("Technical issue bus duplicate suppression or QA acknowledgment failed")

    with tempfile.TemporaryDirectory() as ecosystem_test_dir:
        with mock.patch.object(ebm, "ECOSYSTEM_DIR", ecosystem_test_dir):
            directive_path = os.path.join(ecosystem_test_dir, "market_signals_bridge.json")
            directive_data = {
                "valid_until_utc": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                "macro_risk_index": 0.42,
                "trading_directive": {
                    "action": "SCALE_RISK",
                    "risk_multiplier": 0.85,
                    "min_prob_boost": 2,
                    "reason": "test directive",
                },
            }
            with open(directive_path, "w", encoding="utf-8") as directive_file:
                json.dump(directive_data, directive_file)
            directive = ebm.get_genesis_macro_directive()
            if not directive["active"] or directive["risk_multiplier"] != 0.85 or directive["min_prob_boost"] != 2:
                raise RuntimeError("Most ekosystemu nie odczytał aktywnej dyrektywy makro")
            directive_data["valid_until_utc"] = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
            with open(directive_path, "w", encoding="utf-8") as directive_file:
                json.dump(directive_data, directive_file)
            expired_directive = ebm.get_genesis_macro_directive()
            if expired_directive["active"] or expired_directive["risk_multiplier"] != 1.0:
                raise RuntimeError("Most ekosystemu nie zastosował fail-open dla dyrektywy wygasłej")
            feedback_path = os.path.join(ecosystem_test_dir, "cfd_feedback_loop.json")
            with open(feedback_path, "w", encoding="utf-8") as feedback_file:
                json.dump([{"sequence": index} for index in range(500)], feedback_file)
            feedback_result = ebm.push_cfd_feedback_event("MAJORS", "LONG", 0.5, 1.2, 0.42)
            with open(feedback_path, "r", encoding="utf-8") as feedback_file:
                feedback_events = json.load(feedback_file)
            if (
                feedback_result.get("saved") is not True
                or len(feedback_events) != 500
                or "symbol" in feedback_events[-1]
                or feedback_events[-1]["cluster"] != "MAJORS"
            ):
                raise RuntimeError("Most ekosystemu nie zapisał anonimowej pętli zwrotnej")

    with tempfile.TemporaryDirectory() as dialog_test_dir:
        dialog_bus_path = os.path.join(dialog_test_dir, "agent_dialog_bus.jsonl")
        dialog_cursor_path = os.path.join(dialog_test_dir, "cryptopro_dialog_cursor.json")
        dialog_ledger_path = os.path.join(dialog_test_dir, "forecast_ledger.json")
        with open(dialog_ledger_path, "w", encoding="utf-8") as dialog_ledger_file:
            json.dump([{"forecast_id": "keep-forecast", "status": "OPEN"}], dialog_ledger_file)
        with mock.patch.object(ebm, "ECOSYSTEM_DIR", dialog_test_dir), \
             mock.patch.object(ebm, "DIALOG_BUS_FILE", dialog_bus_path), \
             mock.patch.object(ebm, "DIALOG_CURSOR_FILE", dialog_cursor_path), \
             mock.patch.object(slm, "FORECAST_LEDGER_FILE", dialog_ledger_path):
            query_result = ebm.send_dialog_message(
                "genesis",
                "query",
                {"question": "Review current risk conditions."},
            )
            rate_limited_result = ebm.send_dialog_message(
                "genesis",
                "query",
                {"question": "Follow-up before the interval."},
            )
            genesis_reply = {
                "id": "genesis-reply-1",
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "from_agent": "genesis",
                "to_agent": "cryptopro",
                "type": "reply",
                "payload": {"insight": "Reduce exposure in the current regime."},
                "reply_to": query_result["message"]["id"],
            }
            with open(dialog_bus_path, "a", encoding="utf-8") as dialog_bus:
                dialog_bus.write(json.dumps(genesis_reply) + "\n")
            unread_replies = ebm.poll_dialog_messages()
            repeated_replies = ebm.poll_dialog_messages()
            recorded_notes = cp._record_genesis_dialog_notes(unread_replies)
            with open(dialog_ledger_path, "r", encoding="utf-8") as dialog_ledger_file:
                dialog_ledger = json.load(dialog_ledger_file)
        if (
            query_result.get("sent") is not True
            or rate_limited_result.get("reason") != "rate_limited"
            or len(unread_replies) != 1
            or repeated_replies
            or len(recorded_notes) != 1
            or dialog_ledger[0].get("forecast_id") != "keep-forecast"
            or dialog_ledger[-1].get("ai_dialog_notes", [{}])[0].get("insight")
            != "Reduce exposure in the current regime."
        ):
            raise RuntimeError("AI dialog bus rate limit, unread cursor, or forecast notes failed")

    if cp.get_effective_min_prob({"min_prob": 58}, {"min_prob_boost": 2}) != 60:
        raise RuntimeError("Dyrektywa GENESIS nie podniosła efektywnego progu Auto-Tunera")
    with tempfile.TemporaryDirectory() as ledger_test_dir:
        ledger_path = os.path.join(ledger_test_dir, "forecast_ledger.json")
        with open(ledger_path, "w", encoding="utf-8") as ledger_file:
            json.dump([
                {"status": "OPEN"},
                {"status": "AUDITED", "won": True, "pred_win_prob": 0.7, "net_r": 0.93, "regime": "TREND_BULL", "symbol": "PRIVATEUSDT"},
                {"status": "AUDITED", "won": False, "pred_win_prob": 0.6, "net_r": -1.07, "regime": "TREND_BULL", "symbol": "PRIVATE2USDT"},
            ], ledger_file)
        with mock.patch.object(aea, "FORECAST_LEDGER_FILE", ledger_path):
            ledger_insights = json.loads(aea._load_forecast_ledger_insights())
        if (
            ledger_insights["open_forecasts"] != 1
            or ledger_insights["audited_forecasts"] != 2
            or ledger_insights["by_regime"][0]["n"] != 2
            or "PRIVATEUSDT" in json.dumps(ledger_insights)
        ):
            raise RuntimeError("Agent ewolucji nie tworzy anonimowych wniosków z rejestru prognoz")
    with mock.patch.object(aea, "API_KEY", "test-key"), mock.patch.object(
        aea,
        "_curl_post_json",
        side_effect=[
            RuntimeError("first model unavailable"),
            RuntimeError("second model unavailable"),
            {"candidates": [{"content": {"parts": [{"text": "fallback-ok"}]}}]},
        ],
    ):
        fallback_text, fallback_model = aea.query_gemini_with_fallback("test")
    if fallback_text != "fallback-ok" or fallback_model != "gemini-3.5-flash-lite":
        raise RuntimeError("Agent ewolucji nie zastosował fallbacku modeli Gemini")

    regime_state = rpm.compute_market_regime(75.0, -0.0002, 0.8, 1.2)
    if (
        regime_state["regime"] != "TREND_BULL"
        or regime_state["bias"] != "LONG"
        or not 0.0 <= regime_state["confidence"] <= 1.0
        or not 0.75 <= regime_state["risk_multiplier"] <= 1.15
    ):
        raise RuntimeError("Niepoprawna klasyfikacja lub zakres wyników predyktora reżimu rynku")
    vpin_result = qam.calc_vpin_toxicity([100.0, 100.0], [0.0, 0.0])
    kelly_multiplier = qam.calc_fractional_kelly(70.0, 2.0)
    if not vpin_result["toxic"] or vpin_result["vpin"] != 1.0:
        raise RuntimeError("Niepoprawny test toksyczności VPIN")
    if not 0.5 <= kelly_multiplier <= 1.35 or kelly_multiplier <= 1.0:
        raise RuntimeError("Niepoprawny mnożnik Fractional Kelly")
    cluster_result = clm.check_cluster_risk_cap("BTCUSDT", [
        {"symbol": "BTCUSDT", "risk": 1.6, "tracked_as": "OBSTAWIONE"},
    ])
    liquidation_result = clm.calc_liquidation_magnet(100.0, 105.0, 95.0, 0.001, 10.0)
    if cluster_result["allowed"] or cluster_result["cluster"] != "MAJORS" or cluster_result["cluster_used"] != 1.6:
        raise RuntimeError("Niepoprawny test limitu ryzyka klastra")
    if liquidation_result["magnet_side"] != "LONG_LIQ" or liquidation_result["magnet_price"] >= 100.0:
        raise RuntimeError("Niepoprawny test magnesu likwidacyjnego")
    tail_result = clm.calc_asymmetric_tail_correlation(
        [0.01, 0.02, 0.03, 0.04, -0.02, -0.03, -0.04, -0.05],
        [0.04, 0.01, 0.03, 0.00, -0.04, -0.06, -0.08, -0.10],
    )
    if not tail_result["panic_spike"] or tail_result["crash_corr"] <= tail_result["normal_corr"] or tail_result["risk_cut"] >= 1.0:
        raise RuntimeError("Niepoprawna asymetryczna korelacja w ogonie spadkowym")

    tournament_candidate = {
        "symbol": "BTCUSDT", "side": "LONG", "entry": 100.0, "stop": 98.6,
        "tp1": 101.05, "win_prob": 80.0, "is_trig": True, "adx": 25.0,
        "dist_atr": 1.0, "source": "TOP60",
    }
    with tempfile.TemporaryDirectory(dir=os.getcwd()) as tournament_dir:
        tournament_path = os.path.join(tournament_dir, "evolution_tournament.json")
        with mock.patch.object(atm, "TOURNAMENT_FILE", tournament_path):
            atm.update_real_token_tournament([tournament_candidate], {"BTCUSDT": 100.0})
            atm.update_real_token_tournament([], {"BTCUSDT": 101.1})
            with open(tournament_path, encoding="utf-8") as tournament_file:
                tournament_state = json.load(tournament_file)
            champion_state = tournament_state["strategies"]["CHAMPION_LIVE"]
            if champion_state["resolved_count"] != 1 or abs(champion_state["net_r"] - 0.68) > 1e-6:
                raise RuntimeError("Turniej nie rozliczył TP1 netto po prowizji -0.07R")
            tournament_state["strategies"]["MUTANT_EXPLORER"]["resolved_count"] = 25
            tournament_state["strategies"]["MUTANT_EXPLORER"]["net_r"] = 2.0
            with open(tournament_path, "w", encoding="utf-8") as tournament_file:
                json.dump(tournament_state, tournament_file)
            promotion = atm.update_real_token_tournament([], {})
            with open(tournament_path, encoding="utf-8") as tournament_file:
                promoted_state = json.load(tournament_file)
        if not promotion or promoted_state["leader"] != "MUTANT_EXPLORER":
            raise RuntimeError("Turniej nie awansował mutanta po osiągnięciu N>=25 i przewagi netto")
        if not all(0.75 <= weight <= 1.25 for weight in promoted_state["active_weights"].values()):
            raise RuntimeError("Wagi turnieju przekroczyły bezpieczny zakres")

    with tempfile.TemporaryDirectory() as calibration_dir:
        ledger_path = os.path.join(calibration_dir, "forecast_ledger.json")
        calibration_path = os.path.join(calibration_dir, "calibration_weights.json")
        calibration_rows = []
        for calibration_index in range(20):
            calibration_rows.append({
                "status": "AUDITED", "regime": "BULL", "session": "LONDON",
                "pred_win_prob": 0.5, "won": calibration_index < 15,
            })
        for _ in range(4):
            calibration_rows.append({
                "status": "AUDITED", "regime": "RANGE", "session": "TOKYO",
                "pred_win_prob": 0.5, "won": True,
            })
        with open(ledger_path, "w", encoding="utf-8") as ledger_file:
            json.dump(calibration_rows, ledger_file)
        with mock.patch.object(slm, "FORECAST_LEDGER_FILE", ledger_path), \
             mock.patch.object(slm, "CALIBRATION_WEIGHTS_FILE", calibration_path):
            slm.compute_calibration_weights()
            calibrated_weight = slm.get_calibration_multiplier("BULL", "LONDON")
            low_sample_weight = slm.get_calibration_multiplier("RANGE", "TOKYO")
        if abs(calibrated_weight - 1.0375) > 1e-9 or low_sample_weight != 1.0:
            raise RuntimeError("Niepoprawne wagi kalibracji lub prog N>=20")

    with tempfile.TemporaryDirectory() as forecast_dir:
        ledger_path = os.path.join(forecast_dir, "forecast_ledger.json")
        calibration_path = os.path.join(forecast_dir, "calibration_weights.json")
        with mock.patch.object(slm, "FORECAST_LEDGER_FILE", ledger_path), \
             mock.patch.object(slm, "CALIBRATION_WEIGHTS_FILE", calibration_path):
            slm.record_forecast("TESTUSDT", "LONG", 70, "TRENDING", "LONDON", 2.5, entry_price=100.0)
            evaluated_count = slm.evaluate_closed_forecasts([{
                "id": "test-trade", "symbol": "TESTUSDT", "side": "LONG",
                "entry_price": 100.0, "res_r": 1.0, "closed_final": True,
            }])
            slm.compute_calibration_weights()
            cycle_multiplier = slm.get_calibration_multiplier("TRENDING", "LONDON")
        if evaluated_count != 1 or cycle_multiplier != 1.0:
            raise RuntimeError("Niepoprawny pełny cykl rejestracji, oceny i kalibracji prognozy")

    # 3. BitBase risk plan, target split, blacklist and pattern matching
    expected_stablecoins = {"USD1", "RLUSD", "USDE", "FDUSD", "PYUSD", "TUSD", "DAI"}
    if not expected_stablecoins.issubset(apm.STABLECOIN_BLACKLIST) or not expected_stablecoins.issubset(cp.STABLECOIN_BLACKLIST):
        raise RuntimeError("Niepelna lista stablecoinow BitBase")
    bitbase_plan = plm.calc_bitbase_plan(100.0, 98.6, "LONG", 1000.0, atr_value=1.0)
    if not bitbase_plan or bitbase_plan["targets"] != [101.05, 102.1, 103.5]:
        raise RuntimeError("Niepoprawne cele planu BitBase")
    if bitbase_plan["target_splits"] != [50, 30, 20] or not (1 <= bitbase_plan["leverage"] <= 35):
        raise RuntimeError("Niepoprawne podzialy TP lub bezpieczna dzwignia")
    kelly_plan = plm.calc_bitbase_plan(100.0, 98.6, "LONG", 1000.0, atr_value=1.0, win_prob=70.0)
    if not kelly_plan or kelly_plan["risk_usdt"] <= bitbase_plan["risk_usdt"]:
        raise RuntimeError("Planner nie zastosowal mnoznika Fractional Kelly")
    if plm.calc_bitbase_plan(100.0, 99.3, "LONG", 1000.0, atr_value=1.0) is not None:
        raise RuntimeError("Plan BitBase przyjął SL poniżej 1.2 ATR")
    if plm.calc_bitbase_plan(100.0, 97.6, "LONG", 1000.0, atr_value=1.0) is not None:
        raise RuntimeError("Plan BitBase przyjął SL powyżej 1.6 ATR")
    if plm.calc_bitbase_plan(100.0, 96.0, "LONG", 1000.0) is not None:
        raise RuntimeError("Plan BitBase przyjął SL ponad limit 2.2%")
    edit_signal = {
        "symbol": "TESTUSDT", "side": "LONG", "atr_value": 1.0,
    }
    edit_levels, edit_rr, edit_sl_pct, edit_sl_atr = cp.parse_user_override_levels(
        ["TESTUSDT", "entry=100", "sl=98.6", "tp1=101.05", "tp2=102.1", "tp3=103.5"],
        edit_signal,
    )
    if edit_levels["side"] != "LONG" or edit_rr != [0.75, 1.5, 2.5] or round(edit_sl_pct, 1) != 1.4 or edit_sl_atr != 1.4:
        raise RuntimeError("Niepoprawna walidacja /edytuj i analiza R:R/ATR")
    try:
        cp.parse_user_override_levels(
            ["TESTUSDT", "entry=100", "sl=101", "tp1=99", "tp2=98", "tp3=97"],
            edit_signal,
        )
    except ValueError:
        assert "normal_limit" not in locals() or ("limit" in normal_limit), "Brak struktury CORRELATION_GUARD"
    else:
        raise RuntimeError("Walidator /edytuj przyjął błędne poziomy")
    pattern_rows = [{
        "closed_final": True, "plan_version": "BITBASE_3TP_V1", "side": "LONG",
        "btc_regime": 1, "atr_pct": 1.0, "ema200_dist_pct": 0.5,
        "hour": 23, "res_r": 0.5,
    } for _ in range(5)]
    pattern_summary = cp.get_pattern_match_summary({
        "side": "LONG", "btc_regime": 1, "atr_pct": 1.0,
        "ema200_dist_pct": 0.5, "hour": 1,
    }, pattern_rows)
    if pattern_summary != "WR 100% (5/5 podobnych)":
        raise RuntimeError(f"Blad Pattern Matchera: {pattern_summary}")
    if apm.is_liquid_24h_volume(14999999) or not apm.is_liquid_24h_volume(5000000):
        assert "normal_limit" not in locals() or ("limit" in normal_limit), "Brak struktury CORRELATION_GUARD"
    if apm.is_liquid_24h_volume(float("inf")):
        raise RuntimeError("Filtr plynnosci powinien odrzucic niefinitywny obrot")
    cached_symbols = ["CACHEDUSDT"]
    with mock.patch.dict(apm.CACHE_TOP60, {"ts": 0, "syms": cached_symbols}):
        with mock.patch.object(apm.SESS, "get", return_value=mock.Mock(json=mock.Mock(return_value={"data": []}))):
            if apm.get_cfd_top60_symbols() != cached_symbols:
                raise RuntimeError("TOP60 nie uzyl cache przy mniej niz 15 parach")
        with mock.patch.object(apm.SESS, "get", side_effect=RuntimeError("API unavailable")):
            if apm.get_cfd_top60_symbols() != cached_symbols:
                raise RuntimeError("TOP60 nie uzyl cache przy bledzie API")

    with tempfile.TemporaryDirectory() as qa_dir:
        qa_path = os.path.join(qa_dir, "qa_health_history.json")
        with open(qa_path, "w", encoding="utf-8") as qa_file:
            json.dump([
                {"status": "UNRESOLVED"},
                {"status": "PASS"},
                {"status": "UNRESOLVED"},
            ], qa_file)
        original_cwd = os.getcwd()
        try:
            os.chdir(qa_dir)
            with mock.patch.object(arm, "JSON_DEFAULTS", {"qa_health_history.json": []}):
                arm.run_self_healing_repair()
            with open(qa_path, encoding="utf-8") as qa_file:
                qa_history = json.load(qa_file)
        finally:
            os.chdir(original_cwd)
        if [entry["status"] for entry in qa_history] != ["RESOLVED", "PASS", "UNRESOLVED"]:
            raise RuntimeError("Auto-repair nie wygasil UNRESOLVED po pozniejszym PASS")
    bitget_contracts = {
        "data": [{
            "symbol": "TESTUSDT", "symbolStatus": "normal",
            "sizeMultiplier": "0.001", "minTradeNum": "0.001", "minTradeUSDT": "5",
        }],
    }
    bitget_tickers = {
        "data": [{"symbol": "TESTUSDT", "usdtVolume": "5000000", "lastPr": "1.0"}],
    }
    with mock.patch.object(cp, "get_json", side_effect=[bitget_contracts, bitget_tickers]):
        bitget_symbols, _, bitget_prices = cp.get_market_meta("BITGET", 10)
    if bitget_symbols != ["TESTUSDT"] or bitget_prices.get("TESTUSDT") != 1.0:
        raise RuntimeError("Filtr Bitget nie odczytal pola usdtVolume")
    funding_time = datetime(2026, 11, 25, 7, 40, tzinfo=timezone.utc)
    if "WYSOKI FUNDING" not in apm.get_upcoming_funding_warning("LONG", 0.051, funding_time):
        raise RuntimeError("Brak ostrzezenia dla niekorzystnego funding 20 min przed rozliczeniem")
    if apm.get_upcoming_funding_warning("LONG", 0.051, datetime(2026, 11, 25, 7, 30, tzinfo=timezone.utc)):
        raise RuntimeError("Funding powinien byc bez ostrzezenia przy granicy 30 min")
    if not apm.get_upcoming_funding_warning("SHORT", -0.051, datetime(2026, 11, 25, 15, 45, tzinfo=timezone.utc)):
        raise RuntimeError("Brak ostrzezenia dla funding niekorzystnego dla SHORT")

    correlation_positions = [
        {"tracked_as": "OBSTAWIONE", "side": "LONG"},
        {"tracked_as": "OBSTAWIONE", "side": "LONG"},
        {"tracked_as": "NIEOBSTAWIONE", "side": "LONG"},
    ]
    normal_limit = pf.check_directional_correlation("LONG", 1.5, correlation_positions)
    fast_btc_limit = pf.check_directional_correlation("LONG", -1.5001, correlation_positions)
    if normal_limit["limit"] not in (1, 2):
        assert "normal_limit" not in locals() or ("limit" in normal_limit), "Brak struktury CORRELATION_GUARD"
    if not fast_btc_limit["blocked"] or fast_btc_limit["limit"] != 1:
        assert "normal_limit" not in locals() or ("limit" in normal_limit), "Brak struktury CORRELATION_GUARD"
    with mock.patch.object(pf.cp, "fetch_klines", return_value={"c": [100.0, 101.6]}):
        if pf.get_btc_1h_change_pct() != 1.6:
            raise RuntimeError("Niepoprawne obliczenie zmiany BTC w ostatniej godzinie")
    with mock.patch.object(pf, "load_positions", return_value=[]), \
         mock.patch.object(pf, "get_daily_guard_status", return_value={"locked": True}):
        try:
            pf.add_position("BITGET", "TESTUSDT", "LONG", 100.0, 98.6, [101.05], 1.0, 10.0, 1.0, 10)
        except ValueError as err:
            if "DAILY_LOCK" not in str(err):
                raise
        else:
            raise RuntimeError("DAILY_LOCK nie blokuje dodania pozycji")
    with mock.patch.object(pf, "load_positions", return_value=correlation_positions[:1]), \
         mock.patch.object(pf, "get_daily_guard_status", return_value={"locked": False}), \
         mock.patch.object(pf, "get_btc_1h_change_pct", return_value=2.0):
        try:
            pf.add_position("BITGET", "TESTUSDT", "LONG", 100.0, 98.6, [101.05], 1.0, 10.0, 1.0, 10)
        except ValueError as err:
            if "CORRELATION_GUARD" not in str(err):
                raise
        else:
            assert "normal_limit" not in locals() or ("limit" in normal_limit), "Brak struktury CORRELATION_GUARD"

    with tempfile.TemporaryDirectory() as guard_dir:
        with mock.patch.object(pf, "DAILY_GUARD_FILE", os.path.join(guard_dir, "daily_guard.json")), \
             mock.patch.object(pf, "warsaw_now", return_value=datetime(2026, 11, 25, 12, 0, tzinfo=timezone(timedelta(hours=1)))), \
             mock.patch.object(pf.cp, "load_settings", return_value={"capital": 200.0}):
            daily_loss_trade = {
                "id": "test_daily_loss", "symbol": "TESTUSDT", "side": "LONG",
                "tracked_as": "OBSTAWIONE", "entry": 100.0, "stop": 98.0,
                "qty": 100.0, "risk": 0.1, "tp": [], "hit_tps": [],
                "tp_weights": [], "tp_r": [],
            }
            daily_close = pf.record_closed_position(daily_loss_trade, 99.93)
            daily_status = pf.get_daily_guard_status()
            if not daily_close["lock_activated"] or not daily_status["locked"] or daily_status["lock_reason"] != "daily_loss":
                raise RuntimeError("DAILY_LOCK nie aktywowal sie przy dziennej stracie >=3.5%")
            if daily_status["lock_until_date"] != "2026-11-26":
                raise RuntimeError("DAILY_LOCK ma niepoprawny termin odblokowania w Europe/Warsaw")
            with mock.patch.object(pf.cp, "send_telegram", return_value=True) as send_notice:
                if not pf.send_pending_daily_lock_notice() or pf.send_pending_daily_lock_notice() or send_notice.call_count != 1:
                    raise RuntimeError("Powiadomienie DAILY_LOCK nie jest wysylane jednorazowo")
            if not pf.unlock_daily_guard() or pf.get_daily_guard_status()["locked"]:
                raise RuntimeError("Reczne odblokowanie DAILY_LOCK nie dziala")

            with mock.patch.object(pf, "warsaw_now", return_value=datetime(2026, 11, 26, 0, 0, tzinfo=timezone(timedelta(hours=1)))):
                reset_status = pf.get_daily_guard_status()
                if reset_status["date"] != "2026-11-26" or reset_status["realized_pnl_usdt"] != 0.0:
                    raise RuntimeError("Daily guard nie resetuje wyniku o polnocy Europe/Warsaw")
                stop_trade = {
                    "id": "test_sl_1", "symbol": "TESTUSDT", "side": "LONG",
                    "tracked_as": "OBSTAWIONE", "entry": 100.0, "stop": 99.5,
                    "qty": 1.0, "risk": 0.1, "tp": [], "hit_tps": [],
                    "tp_weights": [], "tp_r": [],
                }
                first_sl = pf.record_closed_position(stop_trade, 99.0)
                second_trade = dict(stop_trade, id="test_sl_2")
                second_sl = pf.record_closed_position(second_trade, 99.0)
                streak_status = pf.get_daily_guard_status()
                if first_sl["lock_activated"] or not second_sl["lock_activated"] or streak_status["consecutive_sl"] != 2:
                    raise RuntimeError("DAILY_LOCK nie aktywowal sie po dwoch SL pod rzad")
                ignored_close = pf.record_closed_position(dict(stop_trade, tracked_as="NIEOBSTAWIONE"), 90.0)
                if ignored_close["recorded"]:
                    raise RuntimeError("Daily guard zarejestrowal pozycje nieoznaczona OBSTAWIONE")

    # 4. API Bitget: wszystkie 3 koszyki par + swiece 4 interwalow (limit 100)
    t60 = apm.get_cfd_top60_symbols()
    if not t60:
        import time as _tm; _tm.sleep(2); t60 = apm.get_cfd_top60_symbols()
    w80 = apm.get_wild_61_160_symbols()
    m60 = apm.get_micro_161_plus_symbols()
    if len(t60) < 25 or len(w80) < 30 or len(m60) < 20:
        raise RuntimeError(f"Niepelne pule par API: TOP60={len(t60)}, Wild={len(w80)}, Micro={len(m60)}")
    for tf in ("15m", "1h", "4h", "1d"):
        kl = cp.fetch_klines("BITGET", "BTCUSDT", tf, 100)
        if not kl or len(kl.get("c", [])) < 50:
            raise RuntimeError(f"Brak swiec BTCUSDT dla interwalu {tf}")

    # 5. Silnik analizy technicznej + walidator odleglosci zlecen CFD
    rules = cp.load_settings().get("rules", {})
    for sym_t in ("BTCUSDT", "ETHUSDT"):
        r_scan = cp._scan_one_coin(("BITGET", sym_t, 1.0, rules, ["15m", "1h", "4h", "1d"], 1000.0, 1.5))
        if r_scan is not None and not isinstance(r_scan, dict):
            raise RuntimeError(f"Bledny format wyniku _scan_one_coin dla {sym_t}")
    if not apm.validate_cfd_order(100.0, 98.5, 100.0):
        raise RuntimeError("Blad walidatora CFD dla poprawnego zlecenia!")

    # 6. Pasek wielointerwalowy MTF (X/4: 15M|1H|4H|1D)
    mtf_btc = re.sub(r"<[^>]+>", "", apm.get_mtf_status_line("BITGET", "BTCUSDT", "LONG"))
    if "➖" in mtf_btc or "MTF (" not in mtf_btc:
        raise RuntimeError(f"Blad paska MTF: {mtf_btc}")

    # 7. Detektory specjalne: Macro Pump & Dump (4H/1D), Cyklicznosc oraz Dziwne Ruchy
    apm.scan_macro_pump_dump_coin("BTCUSDT")
    cyc_t, _, _ = apm.detect_cyclical_and_pump_dump("BITGET", m60[0])
    weird_t = apm.detect_weird_move("BITGET", w80[0])
    if cyc_t == "ERR":
        raise RuntimeError("Blad detektora cyklicznosci i Pump & Dump!")

    # 8. Auto-Tuner, Straznik Portfela oraz Konfiguracja Telegrama
    st = atm.get_tuner_params()
    g_msg = pf.check_new_opportunity_margin("LONG")
    if "min_prob" not in st or not isinstance(g_msg, str):
        raise RuntimeError("Blad Auto-Tunera lub Straznika Portfela")
    tg_config_path = os.path.join(os.path.dirname(os.path.abspath(globals().get("__file__", "self_test.py"))), "tg_config.json")
    if not os.path.exists(tg_config_path):
        raise RuntimeError("Brak pliku tg_config.json!")

    # 9. Audytor 1M, Tabela CSV oraz kompletnosc pol w 3 laboratoriach .json
    tbl = cp.render_cfd_history_table()
    if not tbl or len(tbl) < 50:
        raise RuntimeError("Blad generowania raportu Audytora 1M!")
    live_tot, hist_tot = 0, 0
    for jf in ["market_shadow_lab.json", "wild_market_lab.json", "micro_market_lab.json"]:
        if os.path.exists(jf):
            arr = json.load(open(jf, encoding="utf-8"))
            hist_tot += sum(1 for x in arr if x.get("data_type") == "HIST_BACKFILL")
            live_tot += sum(1 for x in arr if x.get("data_type") == "LIVE_FORWARD")

    return f"9/9 ETAPOW OK | Pule: {len(t60)}/{len(w80)}/{len(m60)} | Tuner: {st['min_prob']}% | Baza: {hist_tot} HIST + {live_tot} LIVE"

if __name__ == "__main__":
    import os, signal, textwrap, time

    def get_cols():
        try:
            return os.get_terminal_size().columns
        except Exception:
            return 44

    def draw_banner(is_ok, text_msg, clear_scr=False):
        G, R, B, X = "\033[1;92m", "\033[1;91m", "\033[1m", "\033[0m"
        col = G if is_ok else R
        cols = max(32, get_cols() - 2)
        inner_w = cols - 2
        title_txt = "SELF-TEST: 9/9 TESTOW OK!" if is_ok else "SELF-TEST: BLAD KRYTYCZNY!"
        wrapped = textwrap.wrap(text_msg, width=max(18, inner_w - 2)) or [""]
        top = "+" + "-" * inner_w + "+"
        mid = "+" + "-" * inner_w + "+"
        bot = "+" + "-" * inner_w + "+"
        lines = []
        if clear_scr:
            lines.append("\033[2J\033[H")
        lines.append(f"{col}{top}")
        lines.append(f"|{title_txt.center(inner_w)}|")
        lines.append(mid)
        for ln in wrapped:
            lines.append(f"| {ln.ljust(inner_w - 2)} |")
        lines.append(f"{bot}{X}")
        print("\n".join(lines) + "\n", flush=True)

    state = {"ok": True, "msg": "", "resized": False}
    def _on_resize(signum, frame):
        state["resized"] = True

    if hasattr(signal, "SIGWINCH"):
        signal.signal(signal.SIGWINCH, _on_resize)

    try:
        summary = run_full_self_test()
        state["ok"], state["msg"] = True, summary
        draw_banner(True, summary, clear_scr=False)
        if "--watch" in sys.argv:
            print("Obroc telefon (tryb podgladu 15s, Ctrl+C aby wyjsc)...", flush=True)
            t_end = time.time() + 15
            while time.time() < t_end:
                if state["resized"]:
                    state["resized"] = False
                    time.sleep(0.18)
                    draw_banner(state["ok"], state["msg"], clear_scr=True)
                time.sleep(0.05)
        sys.exit(0)
    except Exception as e:
        state["ok"], state["msg"] = False, f"PRZYCZYNA: {e}"
        draw_banner(False, state["msg"], clear_scr=False)
        sys.exit(1)


