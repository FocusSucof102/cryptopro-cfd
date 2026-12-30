import os, json, time, subprocess
from datetime import datetime, timezone

STATE_24H = "sprint_24h_state.json"
DECISIONS_LOG = "ai_decisions_log.json"
TG_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tg_config.json")

def _read_report_json(file_name):
    """Reads one local JSON snapshot and returns its data with a visible status."""
    if not os.path.exists(file_name):
        return None, "brak pliku"
    try:
        with open(file_name, "r", encoding="utf-8") as state_file:
            return json.load(state_file), ""
    except (OSError, json.JSONDecodeError, UnicodeError) as err:
        return None, f"błąd {type(err).__name__}"


def _build_human_summary_block(snapshots, session_stats):
    """Builds five plain-language lines from health, market, tournament, learning, and session data."""
    canary, canary_error = snapshots["canary_state.json"]
    qa_history, qa_error = snapshots["qa_health_history.json"]
    regime, regime_error = snapshots["market_regime_state.json"]
    tournament, tournament_error = snapshots["evolution_tournament.json"]
    forecasts, forecast_error = snapshots["forecast_ledger.json"]

    canary_time = None
    if isinstance(canary, dict):
        try:
            canary_timestamp = float(canary.get("last_run_ts", 0.0))
            if canary_timestamp > 0.0:
                canary_time = datetime.fromtimestamp(
                    canary_timestamp, tz=timezone.utc
                )
        except (OverflowError, OSError, TypeError, ValueError):
            canary_time = None

    qa_rows = qa_history if isinstance(qa_history, list) else []
    unresolved_qa = [
        row for row in qa_rows
        if isinstance(row, dict) and str(row.get("status", "")).upper() == "UNRESOLVED"
    ]
    latest_qa = next(
        (row for row in reversed(qa_rows) if isinstance(row, dict)),
        None,
    )
    latest_qa_status = str(latest_qa.get("status", "brak wpisu")).upper() if latest_qa else "brak wpisu"
    latest_qa_time = None
    if latest_qa and latest_qa.get("ts"):
        try:
            latest_qa_time = datetime.fromisoformat(
                str(latest_qa["ts"]).replace("Z", "+00:00")
            )
            if latest_qa_time.tzinfo is None:
                latest_qa_time = latest_qa_time.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            latest_qa_time = None

    canary_label = canary_time.strftime("%H:%M UTC") if canary_time else canary_error
    if canary_time is None and not canary_error:
        canary_label = "czas nieczytelny"
    if unresolved_qa or (isinstance(canary, dict) and canary.get("ok") is False):
        health_status = "NIE — wykryto nierozwiązany problem"
    elif (
        isinstance(canary, dict)
        and canary.get("ok") is True
        and not unresolved_qa
    ):
        health_status = "TAK — Canary Test przeszedł"
    elif (
        canary_time
        and latest_qa_status == "PASS"
        and latest_qa_time
        and latest_qa_time >= canary_time
    ):
        health_status = "TAK — ostatni QA PASS po Canary"
    elif canary_error or qa_error:
        health_status = f"NIEPOTWIERDZONY — Canary Test: {canary_error or 'OK'}, QA: {qa_error or latest_qa_status}"
    else:
        health_status = "NIEPOTWIERDZONY — brak potwierdzonego wyniku Canary/QA"
    qa_label = f"{latest_qa_status}, nierozwiązane: {len(unresolved_qa)}"
    technical_line = (
        f"Stan techniczny — 100% sprawny? {health_status}; "
        f"Canary Test: {canary_label}; QA: {qa_label}."
    )

    regime_names = {
        "CHOP_RANGE": "rynek boczny/konsolidacja",
        "TREND_BULL": "hossa",
        "TREND_BEAR": "bessa",
        "SQUEEZE_BREAKOUT": "ściśnięcie przed wybiciem",
        "EXTREME_VOL": "ekstremalna zmienność",
    }
    if isinstance(regime, dict):
        regime_name = str(regime.get("regime", "nieznany"))
        try:
            risk_multiplier = float(regime.get("risk_multiplier"))
            multiplier_text = f"{risk_multiplier:.2f}x"
        except (TypeError, ValueError):
            multiplier_text = "brak mnożnika"
        market_line = (
            f"Pogoda na rynku: {regime_names.get(regime_name, regime_name)} "
            f"({regime_name}); mnożnik stawki {multiplier_text}."
        )
    else:
        market_line = f"Pogoda na rynku: brak danych ({regime_error})."

    if isinstance(tournament, dict):
        leader = str(tournament.get("leader", "brak lidera"))
        strategy_rows = tournament.get("strategies", {})
        if not isinstance(strategy_rows, dict):
            strategy_rows = {}
        leader_state = strategy_rows.get(leader, {})
        if not isinstance(leader_state, dict):
            leader_state = {}
        try:
            leader_count = int(leader_state.get("resolved_count", 0))
        except (TypeError, ValueError):
            leader_count = 0
        mutant_state = strategy_rows.get("MUTANT_EXPLORER", {})
        if not isinstance(mutant_state, dict):
            mutant_state = {}
        try:
            mutant_count = int(mutant_state.get("resolved_count", 0))
        except (TypeError, ValueError):
            mutant_count = 0
        tournament_line = (
            f"Turniej: prowadzi {leader} ({leader_count} rozlicz.); "
            f"mutant {mutant_count}/25 transakcji do awansu."
        )
    else:
        tournament_line = f"Turniej: brak danych ({tournament_error}); mutant 0/25 do awansu."

    if isinstance(forecasts, list):
        open_count = sum(
            1 for row in forecasts
            if isinstance(row, dict) and str(row.get("status", "")).upper() == "OPEN"
        )
        audited_count = sum(
            1 for row in forecasts
            if isinstance(row, dict) and str(row.get("status", "")).upper() == "AUDITED"
        )
        learning_line = (
            f"Samouczenie: {open_count} prognoz czeka (OPEN); "
            f"{audited_count} ma już wynik (AUDITED)."
        )
    else:
        learning_line = f"Samouczenie: brak danych ({forecast_error})."

    ranked_sessions = []
    if isinstance(session_stats, dict):
        for session_name, stats in session_stats.items():
            if not isinstance(stats, dict):
                continue
            try:
                sample_count = int(stats.get("count", 0))
                net_r = float(stats.get("net_r", 0.0))
            except (TypeError, ValueError):
                continue
            if sample_count > 0:
                ranked_sessions.append((str(session_name), net_r, sample_count))
    if ranked_sessions:
        best_session = max(ranked_sessions, key=lambda row: row[1])
        worst_session = min(ranked_sessions, key=lambda row: row[1])
        sessions_line = (
            f"Sesje: najlepsza {best_session[0]} ({best_session[1]:+.2f}R); "
            f"najsłabsza {worst_session[0]} ({worst_session[1]:+.2f}R)."
        )
    else:
        sessions_line = "Sesje: brak rozliczonych próbek do rankingu."

    return "\n".join((
        "=== PODSUMOWANIE PO LUDZKU (DLA CIEBIE) ===",
        technical_line,
        market_line,
        tournament_line,
        learning_line,
        sessions_line,
    ))


def log_ai_decision(module_name, action, reason, details=""):
    """Zapisuje kazda autonomiczna decyzje AI (co zmienil i dlaczego) do dziennika 24H."""
    try:
        arr = json.load(open(DECISIONS_LOG, encoding="utf-8")) if os.path.exists(DECISIONS_LOG) else []
        arr.append({"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "module": module_name, "action": action, "reason": reason, "details": str(details)[:200]})
        json.dump(arr[-250:], open(DECISIONS_LOG, "w", encoding="utf-8"), indent=2)
    except Exception: pass

def check_and_build_24h_report(cp_mod, force=False):
    """Sprawdza czy minelo 24h; po 24h tworzy pelna czarna skrzynke raport_24h_dla_ai.txt i wysyla alert TG."""
    now_t = time.time()
    st = json.load(open(STATE_24H, encoding="utf-8")) if os.path.exists(STATE_24H) else {}
    if not st.get("start_ts"):
        st = {"start_ts": now_t, "start_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "reported": False}
        json.dump(st, open(STATE_24H, "w", encoding="utf-8"), indent=2)
        return False
    if not force and (st.get("reported") or (now_t - float(st["start_ts"])) < 86400):
        return False
    st.update({"reported": True, "end_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    json.dump(st, open(STATE_24H, "w", encoding="utf-8"), indent=2)
    cp_mod.build_ai_context_bundle()

    import session_analytics_mod as sam
    files = ["funnel_stats.json", "ai_decisions_log.json", "meta_brain_weights.json", "nzt_synapses.json", "evolution_champion.json", "evolution_tournament.json", "market_regime_state.json", "forecast_ledger.json", "canary_state.json", "tuner_state.json", "cfd_live_history.json", "market_shadow_lab.json", "wild_market_lab.json", "micro_market_lab.json", "module_heartbeats.json", "qa_health_history.json", "bitbase_blacklist.json", "scanner_settings.json"]
    session_stats = sam.compute_session_edge()
    summary_snapshots = {
        file_name: _read_report_json(file_name)
        for file_name in (
            "canary_state.json",
            "qa_health_history.json",
            "market_regime_state.json",
            "evolution_tournament.json",
            "forecast_ledger.json",
        )
    }
    blocks = [
        _build_human_summary_block(summary_snapshots, session_stats),
        f"# 🧠 PEŁNA CZARNA SKRZYNKA 24H DO DOGŁĘBNEJ ANALIZY AI\nOkres: {st['start_str']} -> {st['end_str']}",
        f"=== ANALITYKA SESJI DOBOWYCH ===\n{json.dumps(session_stats, indent=2, ensure_ascii=False)}",
    ]
    live_cnt = 0
    for fn in files:
        if os.path.exists(fn):
            raw = open(fn, encoding="utf-8", errors="ignore").read()
            live_cnt += raw.count('"LIVE_FORWARD"')
            blocks.append(f"=== {fn} ===\n{raw}")
    rep_txt = "\n\n".join(blocks)
    for out_p in ("raport_24h_dla_ai.txt", "/storage/emulated/0/Download/raport_24h_dla_ai.txt"):
        try: open(out_p, "w", encoding="utf-8").write(rep_txt)
        except Exception: pass
    subprocess.run(["termux-media-scan", "/storage/emulated/0/Download/raport_24h_dla_ai.txt"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report_attached = False
    try:
        tc = json.load(open(TG_CONFIG_FILE, encoding="utf-8-sig"))
        tok, cid = tc.get("token", "").strip(), tc.get("chat_id", "").strip()
        if tok and cid and os.path.exists("raport_24h_dla_ai.txt"):
            import requests
            with open("raport_24h_dla_ai.txt", "rb") as report_file:
                response = requests.post(
                    cp_mod.tg_url(tok, "sendDocument"),
                    data={"chat_id": cid, "caption": "📁 Pełna czarna skrzynka 24H gotowa do analizy AI!"},
                    files={"document": report_file},
                    timeout=20,
                )
            response_data = response.json()
            report_attached = response.status_code == 200 and response_data.get("ok") is True
    except Exception as report_send_err:
        print(f"24H_REPORT_TELEGRAM_ERR: {type(report_send_err).__name__}", flush=True)
    report_delivery = (
        "📎 Pełny plik <code>raport_24h_dla_ai.txt</code> został załączony bezpośrednio nad tą wiadomością w Telegramie."
        if report_attached
        else "⚠️ Załącznik Telegram nie został potwierdzony; pełny raport jest zapisany lokalnie jako <code>raport_24h_dla_ai.txt</code>."
    )
    cp_mod.send_telegram(f"🔄 <b>System pracuje w trybie ciągłym 24/7.</b>\n📊 Zebrano <b>{live_cnt}</b> nowych próbek <code>LIVE_FORWARD</code> i pełny dziennik decyzji AI.\n{report_delivery}")
    if not force:
        st = {
            "start_ts": now_t,
            "start_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "reported": False,
            "telegram_attachment_sent": report_attached,
        }
    else:
        st["telegram_attachment_sent"] = report_attached
    with open(STATE_24H, "w", encoding="utf-8") as state_file:
        json.dump(st, state_file, indent=2)
    return True

def get_24h_countdown_line():
    """Zwraca czytelny pasek postepu odliczania 24H i ostrzega jesli zegar ulegl opozniemu."""
    if not os.path.exists(STATE_24H):
        return "⏳ <b>Monitoring 24/7:</b> Oczekiwanie na inicjalizację zegara raportowego..."
    try:
        st = json.load(open(STATE_24H, encoding="utf-8"))
        el_h = (time.time() - float(st.get("start_ts", time.time()))) / 3600.0
        rem_h = max(0.0, 24.0 - el_h)
        pct = min(100, int((el_h / 24.0) * 100))
        bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
        if el_h > 24.5 and not st.get("reported"):
            return f"🚨 <b>ALARM ZEGARA 24H:</b> Minęło {el_h:.1f}h bez raportu — sprawdź Watchdog!"
        if st.get("reported"):
            end_s = st.get("end_str", "ostatnim cyklu")
            return f"✅ <b>System pracuje w trybie ciągłym 24/7.</b> Ostatni raport 24H wygenerowano ({end_s}) -> <code>raport_24h_dla_ai.txt</code>."
        return f"⏳ <b>Monitoring 24/7:</b> <code>[{bar}] {pct}%</code> (kolejny raport za <b>{rem_h:.1f}h</b>)"
    except Exception:
        return "⚠️ Błąd odczytu zegara 24H"

FUNNEL_FILE = "funnel_stats.json"

def record_funnel_drop(reason_key):
    """Zlicza ile razy dany modul zablokowal sygnal lub napotkal brak danych w ciagu 24H."""
    try:
        d = json.load(open(FUNNEL_FILE, encoding="utf-8")) if os.path.exists(FUNNEL_FILE) else {}
        d[reason_key] = int(d.get(reason_key, 0)) + 1
        json.dump(d, open(FUNNEL_FILE, "w", encoding="utf-8"), indent=2)
    except Exception: pass


def get_72h_test_countdown_line():
    """Zwraca pasek postepu 72-godzinnego testu badawczego i wysyla jednorazowy alert po zakonczeniu."""
    st_f = "test_72h_freeze.json"
    start_ts = 1797262560.0
    if os.path.exists(st_f):
        try: d = json.load(open(st_f, encoding="utf-8")); start_ts = float(d.get("start_ts", start_ts))
        except Exception: d = {}
    else:
        d = {"start_ts": start_ts, "notified_done": False}
    el_h = max(0.0, (time.time() - start_ts) / 3600.0)
    rem_h = max(0.0, 72.0 - el_h)
    pct = min(100, int((el_h / 72.0) * 100))
    bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
    end_dt = datetime.fromtimestamp(start_ts + 72 * 3600).strftime("%d.%m %H:%M")
    if rem_h <= 0 and not d.get("notified_done"):
        d["notified_done"] = True
        try:
            json.dump(d, open(st_f, "w", encoding="utf-8"), indent=2)
            tc = json.load(open(TG_CONFIG_FILE, encoding="utf-8-sig"))
            if tc.get("token") and tc.get("chat_id"):
                import requests
                requests.post("https://" + "api.telegram.org/bot" + tc["token"].strip() + "/sendMessage", json={"chat_id": tc["chat_id"].strip(), "text": "🏁 <b>ZAKOŃCZONO 72-GODZINNY TEST ZBIERANIA DANYCH!</b>\nKliknij teraz <b>🧠 Pełny Pakiet AI (1 Plik)</b> oraz <b>🌌 Pakiet GENESIS (1 Plik)</b> i wyślij pliki do analizy!", "parse_mode": "HTML"}, timeout=10)
        except Exception: pass
    elif not os.path.exists(st_f):
        try: json.dump(d, open(st_f, "w", encoding="utf-8"), indent=2)
        except Exception: pass
    if rem_h <= 0:
        return f"🏁 <b>Test 72H ZAKOŃCZONY ({end_dt})!</b> Pobierz oba pakiety AI."
    return f"🧪 <b>Test 72H:</b> <code>[{bar}] {pct}%</code> (zostało <b>{rem_h:.1f}h</b> | koniec: <b>{end_dt}</b>)"


def build_72h_targets_recap(hours=72):
    """Buduje zestawienie wszystkich sygnalow z ostatnich 72h wraz z poziomami Entry/SL/TP i wynikiem audytu 1m."""
    cutoff = time.time() - hours * 3600
    rows = []
    if os.path.exists("cfd_live_history.json"):
        try:
            for r in json.load(open("cfd_live_history.json", encoding="utf-8")):
                if float(r.get("ts_epoch", 0) or 0) >= cutoff:
                    rows.append(r)
        except Exception: pass
    if not rows and os.path.exists("forecast_ledger.json"):
        try:
            for r in json.load(open("forecast_ledger.json", encoding="utf-8")):
                if isinstance(r, dict) and r.get("symbol") and float(r.get("pred_win_prob", 0)) >= 0.58:
                    rows.append({"ts": str(r.get("timestamp_utc",""))[:16], "sym": r.get("symbol"), "side": r.get("direction"), "prob": int(float(r.get("pred_win_prob",0))*100), "en_f": r.get("entry_price"), "sl_f": r.get("stop_loss"), "tp1_f": r.get("take_profit"), "status": r.get("status"), "res_r": r.get("net_r", 0)})
        except Exception: pass
    lines = [f"=== ZESTAWIENIE WSZYSTKICH TARGETOW ({hours}H) | LICZBA: {len(rows)} ==="]
    for r in rows[-40:]:
        lines.append(f"• {r.get('ts','')} | {r.get('sym')} {r.get('side')} ({r.get('prob')}%) | Entry: {r.get('en_f')} | SL: {r.get('sl_f')} | TP1: {r.get('tp1_f')} | Wynik: {r.get('status')} ({float(r.get('res_r',0)):+.2f}R)")
    txt = "\n".join(lines)
    open("podsumowanie_targetow_72h.txt", "w", encoding="utf-8").write(txt)
    try: open("/storage/emulated/0/Download/podsumowanie_targetow_72h.txt", "w", encoding="utf-8").write(txt)
    except Exception: pass
    return txt, rows[-10:]


