import commander_briefing_mod as cbm
import bitbase_1click_mod as b1c
import trade_card_mod as tcm
import hook_bus_mod as hbus
import paper_ai_distiller_mod as paid
import report_24h_mod as r24
import nzt_cortex_mod as nzt
import meta_brain_mod as mbm
import quant_edge_pro_mod as qep
import quantum_nash_mod as qnm
import future_quantum_mod as fqm
import evolution_lab_mod as elm
import ai_quant_mod as aqm
import inst_orderflow_mod as iom
import sniper_doctor_mod as sdm
import session_analytics_mod as sam
import auto_tuner_mod as atm
import alpha_pro_mod as apm
"""Odizolowany modul obslugi interfejsu Telegrama (klawiatury, komendy i petla listenera)."""
import os, json, time, math, threading, requests
from datetime import datetime, timezone

TG_CONFIG_FILE = None
pf = None
refresh_genesis_macro_directive = None
load_settings = None
tg_menu = None
tg_url = None
pm = None
get_bitbase_plan = None
LATEST = None
send_telegram = None
fetch_klines = None
# b1c = None
cm = None
PROG = None
# cbm = None
bt20 = None
build_chart_inline_kb = None
sdm = None
save_settings = None
save_user_override = None
sam = None
parse_user_override_levels = None
fmt_p = None
cam = None
apm = None
acm = None
ThreadPoolExecutor = None
CFD_HIST_FILE = None
atm = None
tsm = None
get_dynamic_top_tiers = None
sys = None
r24 = None
render_cfd_history_table = None
CSV_FILE = None
get_market_meta = None
get_live_btc_regime = None
tgui = None
get_effective_min_prob = None
apply_market_regime_to_hits = None
build_tg_sector_summary_table = None
log_cfd_hits_to_file = None
run_full_scan = None
# tcm = None
_scan_one_coin = None
as_completed = None
apply_correlation_guard = None
format_tg_card = None
ds24 = None
iom = None
aqm = None
elm = None
fqm = None
qnm = None
qep = None
nzt = None
fill_demo = None
get_exchange_url = None
mbm = None
def build_opportunity_keyboard(sym):
    """Zwraca ujednolicony komplet przyciskow dla kazdej karty okazji (LIVE, SKAN, DEMO)."""
    return {"inline_keyboard": [
        [{"text": f"✅ Obstawiłem {sym}", "callback_data": f"addp_{sym}"}, {"text": "⏳ Trigger", "callback_data": f"trigp_{sym}"}, {"text": "📋 1-Klik", "callback_data": f"b1c_{sym}"}, {"text": "🧪 Test", "callback_data": f"obstest_{sym}"}],
        [{"text": "🧮 Plan", "callback_data": f"plan_{sym}"}, {"text": "📈 Wykres", "callback_data": f"ch_{sym}"}, {"text": "📋 Kryteria", "callback_data": f"crit_{sym}"}, {"text": "🛡️ Audyt", "callback_data": f"aud_{sym}"}]
    ]}

def run_tg_listener_isolated(cp_mod):
    """Izolowana petla nasluchu polecen i przyciskow Telegrama."""
    hbus.reload_plugins()
    """Uruchamia odizolowana petle obslugi Telegrama z pelnym dostepem do zasobow crypto_pro."""
    import os
    for k in dir(cp_mod):
        if not k.startswith("__") and k != "tg_listener":
            globals()[k] = getattr(cp_mod, k)
    if not globals().get("TG_CONFIG_FILE"):
        globals()["TG_CONFIG_FILE"] = os.path.join(os.getcwd(), "tg_config.json")
    tg_listener()

def tg_listener():
    """Realizuje logike: tg listener."""
    global CFD_LIVE_ACTIVE, LIVE_ACTIVE, CFD_SNOOZE_UNTIL
    print(f"TG_LISTENER_START: script={os.path.abspath("crypto_pro.py")} config={TG_CONFIG_FILE}", flush=True)
    if not os.path.exists(TG_CONFIG_FILE):
        print(f"TG_LISTENER_CONFIG_ERR: missing file: {TG_CONFIG_FILE}", flush=True)
        return
    try:
        with open(TG_CONFIG_FILE, encoding="utf-8-sig") as config_file:
            cfg = json.load(config_file)
    except Exception as err:
        print(f"TG_LISTENER_CONFIG_ERR: {type(err).__name__}", flush=True)
        return
    if not isinstance(cfg, dict) or not isinstance(cfg.get("token"), str) or not isinstance(cfg.get("chat_id"), str):
        print("TG_LISTENER_CONFIG_ERR: token and chat_id must be strings", flush=True)
        return
    tok, cid = cfg["token"].strip(), cfg["chat_id"].strip()
    if not tok or not cid:
        print("TG_LISTENER_CONFIG_ERR: token or chat_id is empty", flush=True)
        return
    print("TG_LISTENER_CONFIG_OK: token and chat_id loaded; polling Telegram", flush=True)
    pf.send_pending_daily_lock_notice()

    def log_listener_error(context, error):
        """Prints listener errors with the Telegram bot token redacted."""
        detail = str(error).replace(tok, "[REDACTED]")
        print(f"{context}: {detail}", flush=True)
        return detail

    def send_command_reply(message, text, reply_markup=None, parse_mode=None):
        """Sends a checked command response to its originating Telegram chat."""
        message_chat = message.get("chat") or {}
        message_chat_id = message_chat.get("id")
        if message_chat_id is None:
            raise ValueError("Incoming message has no chat id")
        payload = {"chat_id": message_chat_id, "text": text}
        message_id = message.get("message_id")
        if message_id is not None:
            payload["reply_to_message_id"] = message_id
        thread_id = message.get("message_thread_id")
        if thread_id is not None:
            payload["message_thread_id"] = thread_id
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        if parse_mode:
            payload["parse_mode"] = parse_mode
        response = requests.post(tg_url(tok, "sendMessage"), json=payload, timeout=15)
        result = response.json()
        if not response.ok or not isinstance(result, dict) or not result.get("ok"):
            error_code = result.get("error_code", response.status_code) if isinstance(result, dict) else response.status_code
            description = result.get("description", "No description") if isinstance(result, dict) else "Invalid Telegram response"
            raise RuntimeError(
                f"sendMessage failed (HTTP {response.status_code}, Telegram {error_code}): {description}"
            )

    def add_signal_to_portfolio(symbol):
        """Adds a signal to the local tracker without placing an exchange order."""
        macro_directive = refresh_genesis_macro_directive()
        cfg_a = load_settings()
        cap_a = max(0.0, float(cfg_a.get("capital", 200.0)))
        planner_cap = max(1000.0, cap_a)
        rpct_a = float(cfg_a.get("risk_pct", 1.5)) * macro_directive["risk_multiplier"]
        hit = next((x for x in LATEST.get("hits", []) if isinstance(x, dict) and x.get("symbol") == symbol), None)
        plan = pm.calc_plan(
            "BITGET",
            symbol,
            planner_cap,
            rpct_a,
            20,
            hit["entry"] if hit else None,
            hit["stop"] if hit else None,
            hit["side"] if hit else None,
        )
        if not plan and hit:
            distance = abs(hit["entry"] - hit["stop"]) or (hit["entry"] * 0.01)
            risk_usdt = round(cap_a * (rpct_a / 100.0), 2)
            qty = round(risk_usdt / distance, 4)
            plan = {
                "side": hit["side"],
                "entry": hit["entry"],
                "stop": hit["stop"],
                "tp": hit.get(
                    "tp",
                    [hit["entry"] + (1 if hit["side"] == "LONG" else -1) * distance * multiple
                     for multiple in (0.75, 1.5, 2.5)],
                ),
                "qty": qty,
                "rec_margin": round((qty * hit["entry"]) / 10.0, 2),
                "risk_usdt": risk_usdt,
                "rec_lev": 10,
            }
        if hit:
            bitbase_plan = get_bitbase_plan(hit, cap_a)
            if bitbase_plan:
                plan = {
                    "side": bitbase_plan["side"],
                    "entry": bitbase_plan["entry"],
                    "stop": bitbase_plan["stop"],
                    "tp": bitbase_plan["targets"],
                    "qty": bitbase_plan["qty"],
                    "rec_margin": bitbase_plan["margin"],
                    "risk_usdt": bitbase_plan["risk_usdt"],
                    "rec_lev": bitbase_plan["leverage"],
                }
        if not plan:
            return None
        pf.add_position(
            "BITGET",
            symbol,
            plan["side"],
            plan["entry"],
            plan["stop"],
            plan["tp"],
            plan["qty"],
            plan["rec_margin"],
            plan["risk_usdt"],
            plan["rec_lev"],
            tracked_as="OBSTAWIONE",
            atr_ratio=hit.get("atr_ratio", 1.0) if hit else 1.0,
            macro_risk_at_entry=macro_directive["macro_risk_index"],
        )
        summary = pf.get_portfolio_summary()
        message_text = (
            f"✅ Dodano <b>{symbol}</b> ({plan['side']}) do Portfela CFD!\n"
            f"🔒 Margin: <b>{plan['rec_margin']}$</b> | "
            f"⚠️ Ryzyko: <b>{plan['risk_usdt']}$</b> | "
            f"🟢 Wolny limit: <b>{summary['free_margin']}$</b>"
        )
        keyboard = {"inline_keyboard": [
            [{"text": "🛡️ SL i TP ustawione", "callback_data": f"pos_confirm_{symbol}"}],
            [{"text": "✏️ Wpisz własne SL/TP", "callback_data": f"pos_edit_{symbol}"}],
        ]}
        return message_text, keyboard

    try:
        tg_menu(cid, tok, "🤖 <b>System Gotowy!</b>\nMercurius: <code>http://localhost:5000/demo24</code> | NEXUS: <code>http://localhost:5555</code>")
    except Exception as err:
        log_listener_error("TG_LISTENER_START_ERR", err)
    off = 0
    while True:
        try:
            response = requests.get(tg_url(tok, "getUpdates"), params={"offset": off, "timeout": 15}, timeout=20)
            r = response.json()
            if not response.ok or not r.get("ok"):
                error_code = r.get("error_code", response.status_code)
                description = r.get("description", "No description")
                log_listener_error(
                    "TG_LISTENER_API_ERR",
                    f"getUpdates failed (HTTP {response.status_code}, Telegram {error_code}): {description}",
                )
                if str(error_code) in ("401", "403"):
                    return
                time.sleep(3); continue
                time.sleep(2)
                continue
            for u in r.get("result", []):
                off = u["update_id"] + 1
                if "message" in u:
                    message = u["message"]
                    incoming_chat_id = str((message.get("chat") or {}).get("id", "")).strip()
                    if incoming_chat_id != cid:
                        log_listener_error("TG_LISTENER_IGNORED_CHAT", "Incoming message does not match configured chat_id")
                        continue
                    message_text = message.get("text")
                    parts = message_text.strip().split() if isinstance(message_text, str) else []
                    command = parts[0].split("@", 1)[0].lower() if parts else ""
                    args = parts[1:]
                    if any(hbus.emit("on_tg_command", command, args, incoming_chat_id, tok)):
                        continue
                    if command in ("/test_przyciski", "/przyciski"):
                        import plugins.button_doctor_plugin as _bdp
                        send_command_reply(message, _bdp.run_button_audit(), parse_mode="HTML")
                        continue
                    if command == "/status":
                        print("TG_LISTENER_STATUS: command received", flush=True)
                        scan_state = f"w toku ({PROG.get('pct', 0)}%)" if PROG.get("running") else "bezczynny"
                        last_scan = LATEST.get("ts") or LATEST.get("time", "Brak skanu")
                        daily_guard = pf.get_daily_guard_status()
                        status_text = (
                            "📊 STATUS CRYPTO PRO\n"
                            f"Live CFD: {'ON' if CFD_LIVE_ACTIVE else 'OFF'}\n"
                            f"Tryb Live: {'ON' if LIVE_ACTIVE else 'OFF'}\n"
                            f"Skan: {scan_state}\n"
                            f"Ostatni skan: {last_scan}\n"
                            f"Trafienia: {len(LATEST.get('hits', []))}\n"
                            f"{daily_guard['status_text']}\n"
                            f"Wynik dziś: {daily_guard['realized_pnl_usdt']:+.2f}$ "
                            f"({daily_guard['loss_pct']:.2f}% straty od ${daily_guard['base_capital']:.2f})\n"
                            f"SL pod rząd: {daily_guard['consecutive_sl']}"
                        )
                        send_command_reply(message, status_text)
                        print("TG_LISTENER_STATUS: reply delivered", flush=True)
                    elif command == "/unlock":
                        daily_guard = pf.get_daily_guard_status()
                        if not daily_guard["locked"]:
                            send_command_reply(message, "DAILY_LOCK nie jest aktywny.")
                        else:
                            unlock_keyboard = {"inline_keyboard": [[
                                {"text": "✅ Potwierdź ręczne odblokowanie", "callback_data": "unlock_confirm"},
                                {"text": "Anuluj", "callback_data": "unlock_cancel"},
                            ]]}
                            send_command_reply(
                                message,
                                "⚠️ Potwierdź ręczne zdjęcie DAILY_LOCK. To wznowi alerty i pozwoli dodawać pozycje.",
                                unlock_keyboard,
                            )
                    elif command == "/pause":
                        LIVE_ACTIVE = False
                        CFD_LIVE_ACTIVE = False
                        pause_keyboard = {
                            "inline_keyboard": [
                                [
                                    {"text": "▶ Tryb Live", "callback_data": "tgl_live"},
                                    {"text": "⚡ Live CFD", "callback_data": "tgl_cfd_live"},
                                ],
                                [{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}],
                            ]
                        }
                        send_command_reply(
                            message,
                            "⏸️ Wstrzymano Tryb Live i automatyczny Live CFD. "
                            "Skan ręczny pozostaje dostępny z menu.",
                            pause_keyboard,
                        )
                    elif command == "/obstaw":
                        signals = [
                            hit for hit in LATEST.get("hits", [])
                            if isinstance(hit, dict) and isinstance(hit.get("symbol"), str)
                        ]
                        if len(args) > 1:
                            send_command_reply(message, "Użycie: /obstaw [SYMBOL]")
                        elif args:
                            requested_symbol = args[0].upper()
                            signal = next(
                                (hit for hit in signals if hit["symbol"].upper() == requested_symbol),
                                None,
                            )
                            if signal is None:
                                send_command_reply(
                                    message,
                                    "Brak aktywnego sygnału dla podanego symbolu. "
                                    "Wyślij /obstaw bez argumentu, aby zobaczyć dostępne sygnały.",
                                )
                            else:
                                try:
                                    position_result = add_signal_to_portfolio(signal["symbol"])
                                    if position_result is None:
                                        send_command_reply(message, "Nie udało się wyliczyć planu dla tego sygnału.")
                                    else:
                                        position_text, position_keyboard = position_result
                                        send_command_reply(
                                            message,
                                            position_text,
                                            position_keyboard,
                                            parse_mode="HTML",
                                        )
                                except Exception as err:
                                    error_text = log_listener_error("TG_LISTENER_POSITION_ERR", err)
                                    send_command_reply(message, f"Blad dodawania do portfela: {error_text}")
                        elif not signals:
                            send_command_reply(
                                message,
                                "Brak aktywnych sygnałów. Uruchom skan z menu i spróbuj ponownie.",
                                {"inline_keyboard": [[{"text": "⚡ Skanuj CFD", "callback_data": "scan_cfd10"}]]},
                            )
                        else:
                            signal_keyboard = {
                                "inline_keyboard": [[
                                    {
                                        "text": f"✅ Obstawiłem {hit['symbol']}",
                                        "callback_data": f"addp_{hit['symbol']}",
                                    }
                                ] for hit in signals[:8]]
                            }
                            send_command_reply(
                                message,
                                "Wybierz sygnał, aby dodać go do lokalnego trackera portfela. "
                                "To nie wysyła zlecenia na giełdę.",
                                signal_keyboard,
                            )
                    elif command == "/edytuj":
                        settings = load_settings()
                        if len(args) == 2 and args[0].lower() == "top_n":
                            try:
                                top_n = int(args[1])
                            except ValueError:
                                send_command_reply(message, "Użycie: /edytuj top_n <1-100>")
                            else:
                                if not 1 <= top_n <= 100:
                                    send_command_reply(message, "top_n musi być liczbą od 1 do 100.")
                                else:
                                    settings["top_n"] = top_n
                                    save_settings(settings)
                                    send_command_reply(message, f"Zmieniono top_n na {top_n}.")
                        elif len(args) == 2 and args[0].lower() == "liq_only":
                            value = args[1].lower()
                            if value in ("on", "true", "1", "tak"):
                                settings["liq_only"] = True
                            elif value in ("off", "false", "0", "nie"):
                                settings["liq_only"] = False
                            else:
                                send_command_reply(message, "Użycie: /edytuj liq_only on|off")
                                continue
                            save_settings(settings)
                            send_command_reply(
                                message,
                                f"Zmieniono filtrowanie płynności na {'ON' if settings['liq_only'] else 'OFF'}.",
                            )
                        elif len(args) == 6:
                            symbol = args[0].upper()
                            signal = next(
                                (hit for hit in LATEST.get("hits", []) if isinstance(hit, dict) and hit.get("symbol", "").upper() == symbol),
                                None,
                            )
                            if signal is None:
                                send_command_reply(message, f"Brak aktywnego sygnału dla {symbol}.")
                                continue
                            try:
                                edited, rr, stop_pct, stop_atr = parse_user_override_levels(args, signal)
                            except ValueError as err:
                                send_command_reply(
                                    message,
                                    f"Niepoprawne poziomy ({err}). Użycie: /edytuj SYMBOL entry=... sl=... tp1=... tp2=... tp3=...",
                                )
                                continue
                            side = str(signal.get("side", "")).upper()
                            source = {
                                "side": side,
                                "entry": signal["entry"],
                                "sl": signal["stop"],
                                "tp": (get_bitbase_plan(signal) or {}).get("targets", signal.get("tp", [])[:3]),
                            }
                            source_ts = signal.get("ts_epoch")
                            save_user_override(symbol, source, edited, source_ts)
                            atr_text = f"{stop_atr:.2f} ATR" if stop_atr is not None else "ATR niedostępne"
                            range_warning = " — SL poza zakresem 1.2–1.6 ATR lub limitem 2.2%" if (
                                stop_atr is None or not 1.2 <= stop_atr <= 1.6 or stop_pct > 2.2
                            ) else ""
                            send_command_reply(
                                message,
                                f"Zapisano edycję {symbol} wyłącznie w user_overrides.json.\n"
                                f"R:R TP1/TP2/TP3: {rr[0]} / {rr[1]} / {rr[2]}\n"
                                f"SL: {stop_pct:.2f}% ceny, {atr_text}{range_warning}.\n"
                                "Historia bazowego sygnału i edycji będzie śledzona oddzielnie.",
                            )
                        else:
                            send_command_reply(
                                message,
                                "Edytowalne ustawienia:\n"
                                f"top_n: {settings.get('top_n', 30)}\n"
                                f"liq_only: {'on' if settings.get('liq_only', True) else 'off'}\n\n"
                                "Użycie:\n/edytuj top_n <1-100>\n/edytuj liq_only on|off",
                            )
                    elif command in ("/start", "/menu"):
                        tg_menu(incoming_chat_id, tok, "⚡ <b>PANEL CFD PRO — Gotowy!</b>")
                    elif command.startswith("/"):
                        send_command_reply(
                            message,
                            "Nieznana komenda. Dostępne: /status, /pause, /obstaw, /edytuj, /unlock, /start, /menu.",
                        )
                    else:
                        tg_menu(incoming_chat_id, tok)
                if "callback_query" in u:
                    callback = u["callback_query"]
                    callback_message = callback.get("message") or {}
                    callback_chat_id = str((callback_message.get("chat") or {}).get("id", "")).strip()
                    if callback_chat_id != cid:
                        log_listener_error("TG_LISTENER_IGNORED_CALLBACK", "Callback does not match configured chat_id")
                        continue
                    cb = callback.get("data", "")
                    requests.post(tg_url(tok, "answerCallbackQuery"), json={"callback_query_id": u["callback_query"]["id"]}, timeout=5)
                    if cb == "run_hell_1000":
                        import subprocess; subprocess.Popen(["python3", os.path.expanduser("~/hell_stress_1000.py")]); continue
                    if cb == "test_buttons_now":
                        import plugins.button_doctor_plugin as _bdp
                        _bdp.handle_callback_safe(callback, locals().get('tok', ''))
                        continue
                    if any(hbus.emit("on_tg_button", cb, cid, tok)):
                        continue
                    ex = load_settings()["exchange"]
                    if cb == "unlock_request":
                        if pf.get_daily_guard_status()["locked"]:
                            unlock_keyboard = {"inline_keyboard": [[
                                {"text": "✅ Potwierdź ręczne odblokowanie", "callback_data": "unlock_confirm"},
                                {"text": "Anuluj", "callback_data": "unlock_cancel"},
                            ]]}
                            send_telegram("⚠️ Potwierdź ręczne zdjęcie DAILY_LOCK.", unlock_keyboard)
                        else:
                            send_telegram("DAILY_LOCK nie jest aktywny.")
                    elif cb == "unlock_confirm":
                        if pf.unlock_daily_guard():
                            send_telegram("✅ DAILY_LOCK zdjęty ręcznie. Alerty wejścia zostały wznowione.")
                        else:
                            send_telegram("DAILY_LOCK nie jest już aktywny.")
                    elif cb == "unlock_cancel":
                        send_telegram("Ręczne odblokowanie anulowane; DAILY_LOCK pozostaje aktywny.")
                    elif cb.startswith("plan_"):
                        psym = cb.replace("plan_", "").strip()
                        try:
                            cfg_p = load_settings()
                            cap_p = max(0.0, float(cfg_p.get("capital", 200.0)))
                            planner_cap_p = max(1000.0, cap_p)
                            rpct_p = float(cfg_p.get("risk_pct", 1.5))
                            _cc_p = json.load(open("cards_cache.json", encoding="utf-8")) if os.path.exists("cards_cache.json") else {}
                            hit = _cc_p.get(psym) or next((x for x in LATEST.get("hits", []) if isinstance(x, dict) and x.get("symbol") == psym), None)
                            if hit:
                                bitbase_plan = get_bitbase_plan(hit, cap_p)
                                if bitbase_plan:
                                    target_text = "\n".join(
                                        f"TP{index} ({multiple}R, {weight}%): <code>{fmt_p(value).strip()}</code>"
                                        for index, (multiple, weight, value) in enumerate(
                                            zip((0.75, 1.5, 2.5), (50, 30, 20), bitbase_plan["targets"]),
                                            start=1,
                                        )
                                    )
                                    sl_atr_text = f"{bitbase_plan['sl_atr']} ATR" if bitbase_plan["sl_atr"] is not None else "n/a"
                                    plan_text = (
                                        f"🧮 <b>BITBASE PLAN | {psym}</b>\n"
                                        f"Kierunek: <b>{bitbase_plan['side']}</b> | Ryzyko: <b>{bitbase_plan['risk_pct']}% = ${bitbase_plan['risk_usdt']:.2f}</b>\n"
                                        f"Wejście: <code>{fmt_p(bitbase_plan['entry']).strip()}</code> | SL: <code>{fmt_p(bitbase_plan['stop']).strip()}</code> "
                                        f"({bitbase_plan['sl_pct']}%, {sl_atr_text})\n"
                                        f"{target_text}\n"
                                        f"LEV: <b>{bitbase_plan['leverage']}x</b> | MARG: <b>${bitbase_plan['margin']:.2f}</b>"
                                    )
                                    send_telegram(
                                        plan_text,
                                        {"inline_keyboard": [[{"text": f"✅ Obstawiłem {psym}", "callback_data": f"addp_{psym}"}]]},
                                    )
                                    continue
                                p_fb = tcm.calc_bitbase_3usd_plan(psym, hit.get("side", "LONG"), float(hit["entry"]), float(hit["stop"]))
                                send_telegram(
                                    f"🧮 <b>BITBASE PLAN | {psym} ({p_fb['side']})</b>\n"
                                    f"Wejście: <code>{p_fb['entry']}</code> | SL: <code>{p_fb['sl']}</code>\n"
                                    f"TP1 (50%): <code>{p_fb['tp1']}</code> | TP2 (30%): <code>{p_fb['tp2']}</code> | TP3 (20%): <code>{p_fb['tp3']}</code>\n"
                                    f"Sztuki: <code>{p_fb['qty']}</code> | LEV: <b>{p_fb['lev']}x</b> | MARG: <b>${p_fb['marg']}</b> | Ryzyko: <b>${p_fb['risk_usd']:.2f}</b>",
                                    {"inline_keyboard": [[{"text": f"✅ Obstawiłem {psym}", "callback_data": f"addp_{psym}"}, {"text": "📋 1-Klik", "callback_data": f"b1c_{psym}"}]]}
                                )
                                continue
                            p = pm.calc_plan("BITGET", psym, planner_cap_p, rpct_p, 20, None, None, None)
                            if not p and hit:
                                sd = abs(hit["entry"] - hit["stop"]) or (hit["entry"] * 0.01)
                                risk_u = round(cap_p * (rpct_p / 100.0), 2)
                                qty_u = round(risk_u / sd, 4)
                                notional_u = round(qty_u * hit["entry"], 2)
                                td_p = 1 if hit["side"] == "LONG" else -1
                                p = {
                                    "side": hit["side"], "entry": hit["entry"], "stop": hit["stop"],
                                    "tp": hit.get("tp", [round(hit["entry"] + td_p * sd * m, 4) for m in (1.0, 1.5, 2.5, 3.5, 5.0)]),
                                    "qty": qty_u, "rec_lev": 10, "notional": notional_u, "rec_margin": round(notional_u / 10.0, 2),
                                    "liq_price": round(hit["entry"] * (1.0 - td_p * 0.09), 4),
                                    "passed": True, "min_cap": 50.0, "checks": [(True, "Symulacja / Demo CFD aktywna")]
                                }
                            if not p:
                                send_telegram(f"⚠️ Brak danych swiec dla <b>{psym}</b> (BITGET).")
                            else:
                                tp1, tp2, tp3, tp4, tp5 = p["tp"]
                                e_s, sl_s = fmt_p(p["entry"]).strip(), fmt_p(p["stop"]).strip()
                                t1_s, t2_s, t3_s, t4_s, t5_s = [fmt_p(x).strip() for x in (tp1, tp2, tp3, tp4, tp5)]
                                st_icon = "✅ PASS" if p["passed"] else f"❌ FAIL (Min. kap: {p['min_cap']}$)"
                                chks = "\n".join(f"{'✅' if ok else '❌'} {txt}" for ok, txt in p["checks"])
                                msg_p = (
                                    f"🧮 <b>PLANNER | {psym} (BITGET CFD)</b>\n"
                                    f"Kierunek: <b>{p['side']}</b> | Kapital: <b>{cap_p}$</b> ({rpct_p}%)\n"
                                    f"📦 Ilosc: <code>{p['qty']}</code> | 💡 Dzwignia: <b>{p['rec_lev']}x</b>\n"
                                    f"💵 Wartosc: <b>{p['notional']}$</b> | 🔒 Margin: <b>{p['rec_margin']}$</b> | 💀 Liq: <code>{fmt_p(p['liq_price']).strip()}</code>\n\n"
                                    f"🎯 Wej: <code>{e_s}</code> | 🛑 SL: <code>{sl_s}</code>\n"
                                    f"✅ TP1 (1.0R): <code>{t1_s}</code>\n"
                                    f"💰 TP2 (1.5R): <code>{t2_s}</code>\n"
                                    f"🚀 TP3 (2.5R): <code>{t3_s}</code>\n"
                                    f"🔥 TP4 (3.5R): <code>{t4_s}</code>\n"
                                    f"🏆 TP5 (5.0R): <code>{t5_s}</code>\n"
                                    f"<i>(Dotknij dowolna liczbe lub przycisk ponizej, aby skopiowac)</i>\n\n"
                                    f"<b>{st_icon}</b>\n{chks}"
                                )
                                kb_plan = {"inline_keyboard": [
                                    [{"text": f"📋 Wej: {e_s}", "callback_data": f"cpv_{e_s}"}, {"text": f"📋 SL: {sl_s}", "callback_data": f"cpv_{sl_s}"}],
                                    [{"text": f"📋 TP1: {t1_s}", "callback_data": f"cpv_{t1_s}"}, {"text": f"📋 TP2: {t2_s}", "callback_data": f"cpv_{t2_s}"}],
                                    [{"text": f"📋 TP3: {t3_s}", "callback_data": f"cpv_{t3_s}"}, {"text": f"📋 TP4: {t4_s}", "callback_data": f"cpv_{t4_s}"}, {"text": f"📋 TP5: {t5_s}", "callback_data": f"cpv_{t5_s}"}],
                                    [{"text": f"✅ Obstawiłem {psym}", "callback_data": f"addp_{psym}"}, {"text": f"📈 Wykres ({psym})", "callback_data": f"ch_{psym}"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]
                                ]}
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": msg_p, "parse_mode": "HTML", "reply_markup": kb_plan}, timeout=15)
                        except Exception as err:
                            error_text = log_listener_error("TG_LISTENER_PLAN_ERR", err)
                            requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"⚠️ Blad Plannera: <code>{error_text}</code>", "parse_mode": "HTML"}, timeout=15)
                    elif cb.startswith("cpv_"):
                        val_cp = cb.replace("cpv_", "").strip()
                        os.system(f'termux-clipboard-set "{val_cp}" >/dev/null 2>&1')
                        send_telegram(f"📋 Skopiowano do schowka: <code>{val_cp}</code>")
                    elif cb == "tg_plan_menu":
                        cands = [x["symbol"] for x in LATEST.get("hits", []) if isinstance(x, dict)] + [x for x in apm.get_cfd_top60_symbols() if acm.classify_symbol(x)[0]]
                        kb = {"inline_keyboard": [[{"text": f"🧮 Plan CFD: {sym}", "callback_data": f"plan_{sym}"}] for sym in list(dict.fromkeys(cands)).__getitem__(slice(0, 7))] + [[{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "🧮 <b>Wybierz monete do obliczenia planu:</b>", "parse_mode": "HTML", "reply_markup": kb}, timeout=6)
                    elif cb in ("tg_pf", "show_portfolio"):
                        pf.check_positions_guardian()
                        sm = pf.get_portfolio_summary()
                        txt_pf = f"💼 <b>PORTFEL I MARGIN</b>\n💰 Kapital: <b>{sm['capital']}$</b> | 🔒 Margin: <b>{sm['used_margin']}$</b> ({sm['margin_pct']}%)\n🟢 Wolny limit: <b>{sm['free_margin']}$</b> | ⚠️ Ryzyko: <b>{sm['active_risk']}$</b>\n<b>{sm['status']}</b>"
                        kb_rows = []
                        for p in sm["positions"]:
                            tps_str = "".join("✅" if x else "⬜" for x in p["hit_tps"])
                            txt_pf += f"\n\n📌 <b>{p['symbol']}</b> ({p['side']} {p['lev']}x) | Margin: {p['margin']}$ | {tps_str}"
                            _s_lbl = str(p["symbol"]).replace("TEST_", "🧪").replace("USDT", "")[:6]
                            row = [{"text": f"TP{i+1}{'✅' if p['hit_tps'].__getitem__(i) else ''}", "callback_data": f"tp_{p['id']}_{i}"} for i in range(len(p["hit_tps"]))] + [{"text": f"❌ {_s_lbl}", "callback_data": f"rmp_{p['id']}"}]
                            kb_rows.append(row)
                        kb_rows.append([{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}])
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": txt_pf, "parse_mode": "HTML", "reply_markup": {"inline_keyboard": kb_rows}}, timeout=6)
                    elif cb.startswith("pos_confirm_"):
                        psym = cb.replace("pos_confirm_", "").strip()
                        send_telegram(f"🛡️ <b>{psym}</b>: pozycja jest oznaczona jako OBSTAWIONE i będzie monitorowana.")
                    elif cb.startswith("pos_edit_"):
                        psym = cb.replace("pos_edit_", "").strip()
                        send_telegram(
                            f"✏️ Edytuj poziomy dla <b>{psym}</b>:\n"
                            f"<code>/edytuj {psym} entry=... sl=... tp1=... tp2=... tp3=...</code>"
                        )
                    elif cb.startswith("trigp_"):
                        tsym = cb.replace("trigp_", "").strip()
                        try:
                            res_t = pf.add_pending_trigger(tsym)
                            send_telegram(res_t)
                        except Exception as err:
                            send_telegram(f"⚠️ Błąd dodawania Triggera: <code>{err}</code>")
                    elif cb.startswith("addp_"):
                        asym = cb.replace("addp_", "").strip()
                        try:
                            position_result = add_signal_to_portfolio(asym)
                            if position_result is None:
                                send_telegram(f"⚠️ Nie udalo sie pobrac danych dla <b>{asym}</b>.")
                            else:
                                position_text, position_keyboard = position_result
                                send_telegram(position_text, position_keyboard)
                        except Exception as err:
                            error_text = log_listener_error("TG_LISTENER_POSITION_ERR", err)
                            send_telegram(f"⚠️ Blad dodawania do portfela: <code>{error_text}</code>")
                    elif cb.startswith("tp_"):
                        _, pid, tidx = cb.split("_"); pf.toggle_tp_hit(pid, int(tidx))
                        send_telegram(f"🎯 TP{int(tidx)+1} zaktualizowany! Kapital: <b>{pf.get_portfolio_summary()['capital']}$</b>")
                    elif cb == "mute_menu":
                        is_m = time.time() < CFD_SNOOZE_UNTIL
                        st_m = f"🔕 Obecnie wyciszone do <b>{datetime.fromtimestamp(CFD_SNOOZE_UNTIL).strftime('%H:%M')}</b>." if is_m else "🔔 Powiadomienia są obecnie <b>AKTYWNE</b>."
                        kb_m = {"inline_keyboard": [
                            [{"text": "🔕 1h", "callback_data": "snooze_60"}, {"text": "🔕 2h", "callback_data": "snooze_120"}],
                            [{"text": "🔕 4h", "callback_data": "snooze_240"}, {"text": "🌙 8h (Cała noc)", "callback_data": "snooze_480"}],
                            [{"text": "🔔 Włącz alerty teraz", "callback_data": "snooze_0"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]
                        ]}
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"{st_m}\nWybierz czas wyciszenia wiadomości (skaner i nauka w tle pracują nadal 24/7):", "parse_mode": "HTML", "reply_markup": kb_m}, timeout=15)
                    elif cb.startswith("snooze_"):
                        mins = int(cb.replace("snooze_", ""))
                        if mins <= 0:
                            CFD_SNOOZE_UNTIL = 0
                            tg_menu(cid, tok, "🔔 <b>Alerty Telegram ponownie WŁĄCZONE!</b>")
                        else:
                            CFD_SNOOZE_UNTIL = time.time() + mins * 60
                            until_str = datetime.fromtimestamp(CFD_SNOOZE_UNTIL).strftime("%H:%M")
                            hrs_lbl = f"{mins // 60}h" if mins >= 60 else f"{mins} min"
                            tg_menu(cid, tok, f"🔕 <b>Wyciszono alerty na {hrs_lbl}</b> (do godz. <b>{until_str}</b>).\n🧠 <i>Skanowanie, audyt 1m i samouczenie działają dalej w tle.</i>")
                    elif cb == "snooze_off":
                        send_telegram("🔔 <b>Alerty CFD pozostaja aktywne.</b> Pilnuj niskiego ryzyka!")
                    elif cb.startswith("rmp_"):
                        pid_c = cb.replace("rmp_", "")
                        sm_before = pf.get_portfolio_summary()
                        pos_c = next((x for x in sm_before.get("positions", []) if str(x.get("id")) == pid_c), None)
                        c_inf = pf.close_position(pid_c) or {}
                        pnl_v = c_inf.get("pnl_usdt")
                        sym_c = pos_c.get("symbol", "POZYCJA") if pos_c else "POZYCJA"
                        if pnl_v is not None:
                            ic_c = "🟢" if float(pnl_v) >= 0 else "🔴"
                            send_telegram(f"{ic_c} <b>Zamknięto {sym_c}</b> | Wynik netto: <b>{float(pnl_v):+.2f}$</b> ({c_inf.get('close_reason', 'MANUAL')}) | Nowy kapitał: <b>{pf.get_portfolio_summary()['capital']}$</b>")
                        else:
                            send_telegram(f"🗑️ Zamknięto <b>{sym_c}</b> | Nowy kapitał: <b>{pf.get_portfolio_summary()['capital']}$</b>")
                        if pos_c:
                            cur_c = fetch_klines("BITGET", pos_c["symbol"], "15m", 5)
                            if cur_c:
                                cp_now = cur_c["c"].__getitem__(-1)
                                td_c = 1 if pos_c["side"] == "LONG" else -1
                                pnl_est = (cp_now - pos_c["entry"]) * td_c * pos_c.get("qty", 0)
                                l_pct, l_usd = pf.record_closed_trade_pnl(pnl_est)
                                if l_pct >= 8.0:
                                    kb_snz = {"inline_keyboard": [
                                        [{"text": "🔕 15 min", "callback_data": "snooze_15"}, {"text": "🔕 30 min", "callback_data": "snooze_30"}, {"text": "🔕 60 min", "callback_data": "snooze_60"}],
                                        [{"text": "🔔 Zostaw aktywne", "callback_data": "snooze_off"}]
                                    ]}
                                    requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"🛑 <b>ALARM STRAZNIKA PORTFELA!</b>\nDzisiejsza strata wyniosla <b>-{l_usd}$ (-{l_pct}% konta)</b>.\n\nAby uniknac emocjonalnego odrabiania strat (revenge trading), czy wyciszyc powiadomienia CFD?", "parse_mode": "HTML", "reply_markup": kb_snz}, timeout=15)
                    elif cb.startswith("ex_"):
                        c = load_settings(); c["exchange"] = cb.replace("ex_", ""); get_dynamic_top_tiers(c["exchange"]); save_settings(c)
                        tg_menu(cid, tok, f"✅ Wybrana gielda: <b>{c['exchange']}</b>")
                    elif cb.startswith("liq_"):
                        c = load_settings(); c["liq_only"] = (cb == "liq_1"); _, mx_new = get_dynamic_top_tiers(c["exchange"]); c["top_n"] = mx_new; save_settings(c)
                        tg_menu(cid, tok, f"✅ Grupa: <b>{'Plynne' if c['liq_only'] else 'Wszystkie'}</b> ({mx_new})")
                    elif cb.startswith("top_"):
                        nv = int(cb.replace("top_", "")); c = load_settings(); c["top_n"] = nv; save_settings(c)
                        tg_menu(cid, tok, f"✅ Ustawiono: <b>TOP {nv}</b>")
                    elif cb == "tgl_cfd_live":
                        CFD_LIVE_ACTIVE = not CFD_LIVE_ACTIVE
                        tg_menu(cid, tok, f"⚡ <b>Live CFD Auto-Skan (co 15 min): {'WLACZONY 🟢' if CFD_LIVE_ACTIVE else 'WYLACZONY ⚪'}</b>")
                    elif cb == "tgl_live":
                        LIVE_ACTIVE = not LIVE_ACTIVE
                        tg_menu(cid, tok, f"🔄 Tryb Live: <b>{'WLACZONY' if LIVE_ACTIVE else 'WYLACZONY'}</b>")
                    elif cb in ("chart_layers", "show_layers", "back_menu") or cb.startswith("tgl_"):
                        if cb == "back_menu": tg_menu(cid, tok)
                        else:
                            opts = cm.toggle_chart_opt(cb.replace("tgl_", "")) if cb.startswith("tgl_") else cm.get_chart_opts()
                            names = [("all","⚡ WSZYSTKIE"),("ema","EMA 5/13"),("smc","BOS/CHoCH/POC"),("levels","TP/BUY/SL"),("vol","Wolumen"),("hurst","Hurst"),("rsi","RSI 14"),("macd","MACD"),("chop","CHOP 14")]
                            kb = {"inline_keyboard": [[{"text": f"{'✅' if (all(opts.values()) if k=='all' else opts.get(k)) else '❌'} {lbl}", "callback_data": f"tgl_{k}"}] for k, lbl in names] + [[{"text": "⬅ Powrot", "callback_data": "back_menu"}]]}
                            fn = "editMessageReplyMarkup" if cb.startswith("tgl_") else "sendMessage"
                            payload = {"chat_id": cid, "reply_markup": kb}
                            if fn == "editMessageReplyMarkup": payload["message_id"] = u["callback_query"]["message"]["message_id"]
                            else: payload["text"] = "⚙️ <b>Panele wykresu:</b>"; payload["parse_mode"] = "HTML"
                            requests.post(tg_url(tok, fn), json=payload, timeout=6)
                    elif cb in ("prop_charts", "menu_charts"):
                        cands = ([x["symbol"] for x in LATEST["hits"]] + [x["symbol"] for x in LATEST["near"]]) or ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
                        kb = {"inline_keyboard": [[{"text": f"📈 {sym}", "callback_data": f"ch_{sym}"}] for sym in cands.__getitem__(slice(0, 8))] + [[{"text": "⬅ Powrot", "callback_data": "back_menu"}]]}
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "📊 <b>Wybierz monete:</b>", "parse_mode": "HTML", "reply_markup": kb}, timeout=6)
                    elif cb == "scan_stop":
                        global SCAN_STOP
                        SCAN_STOP = True
                        send_telegram("🛑 <b>Zatrzymano i zresetowano biezacy skan!</b>")
                    elif cb == "demo_preview":
                        btc_d, btc_lbl = get_live_btc_regime() if "get_live_btc_regime" in globals() else (-1, "🔴 BESSA BTC — Priorytet SHORT + Silne LONG")
                        side_d = "LONG" if btc_d == 1 else "SHORT"
                        td_d = 1 if side_d == "LONG" else -1
                        demo_hits = []
                        _, _, demo_market_prices = get_market_meta("BITGET", 100)
                        for sym_d, tag_d, prob_d in [("DOTUSDT", "💥 SQUEEZE CFD | 💪 RS +3.2% | FR -0.008%", 86), ("LINKUSDT", "🧲 Sweep & Reclaim | FR +0.004%", 82), ("INJUSDT", "💪 RS +2.6% | FR -0.012%", 79)]:
                            pr_d = demo_market_prices.get(sym_d)
                            if not pr_d:
                                kl_d = fetch_klines("BITGET", sym_d, "15m", 80)
                                pr_d = kl_d["c"].__getitem__(-1) if kl_d and kl_d.get("c") else None
                            try:
                                pr_d = float(pr_d)
                            except (TypeError, ValueError):
                                pr_d = 0.0
                            if not math.isfinite(pr_d) or pr_d <= 0.0:
                                print(f"DEMO_PRICE_UNAVAILABLE: {sym_d}", flush=True)
                                continue
                            en_d = round(pr_d * (1.002 if td_d == 1 else 0.998), 4)
                            sl_d = round(en_d * (1.0 - 0.018 * td_d), 4)
                            tp_d = [round(en_d + td_d * abs(en_d - sl_d) * m, 4) for m in (1.0, 1.5, 2.5, 3.5, 5.0)]
                            demo_hits.append({
                                "symbol": sym_d, "side": side_d, "win_prob": prob_d, "alpha_tag": tag_d,
                                "price": pr_d, "entry": en_d, "stop": sl_d, "tp": tp_d, "is_trig": True, "req_cap": 15.0
                            })
                        LATEST["hits"] = demo_hits
                        LATEST["ts"] = datetime.now().strftime("%H:%M:%S (DEMO)")
                        btc_c = str(btc_lbl).replace("<", "&lt;").replace(">", "&gt;")
                        send_telegram(f"🎭 <b>TRYB DEMO — PODGLAD OKAZJI CFD</b>\n{btc_c}\n<i>Pulpit w Chrome (127.0.0.1:5000) zostal rowniez wypelniony tymi 3 okazjami!</i>")
                        for h in demo_hits:
                            tp1, tp2, tp3 = h["tp"].__getitem__(0), h["tp"].__getitem__(1), h["tp"].__getitem__(2)
                            card_t = (
                                f"⚡ <b>{h['symbol']}</b> — <b>{h['side']}</b> (DEMO)\n"
                                f"🎯 Szansa kontynuacji: <b>{h['win_prob']}%</b> | 🧬 <i>{h['alpha_tag']}</i>\n"
                                f"💵 Cena: <code>{h['price']}</code> | 🎯 Wejscie: <code>{h['entry']}</code>\n"
                                f"🛑 SL: <code>{h['stop']}</code> | ✅ TP1 (1R): <code>{tp1}</code> | 💰 TP2 (1.5R): <code>{tp2}</code>\n{apm.get_mtf_status_line('BITGET', h['symbol'], h['side'])}\n{pf.check_new_opportunity_margin(h['side'])}{tcm.format_pro_card_extras(h['symbol'], h['side'], float(h['entry']), float(h['stop']), hour=datetime.now().hour)}"
                            )
                            kb_c = tgui.build_opportunity_keyboard(h['symbol'])
                            requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": card_t, "parse_mode": "HTML", "reply_markup": kb_c}, timeout=15)
                    elif cb == "scan_cfd10":
                        kb_stop = {"inline_keyboard": [[{"text": "🛑 STOP / Reset Skanu", "callback_data": "scan_stop"}]]}
                        m = requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "⚡ <b>Skan CFD TOP-100 (Long/Short)...</b>\n<code>[░░░░░░░░░░] 0%</code>", "parse_mode": "HTML", "reply_markup": kb_stop}, timeout=6).json()
                        mid = m.get("result", {}).get("message_id")
                        def bg_cfd10():
                            global SCAN_STOP
                            SCAN_STOP = False
                            try:
                                top_cfd, rules_map, prices_map = get_market_meta("BITGET", 100)
                                scan_settings = load_settings()
                                enabled_filters = scan_settings.get("enabled", ["15m", "1h", "4h", "1d"])
                                btc_d, btc_lbl = get_live_btc_regime() if "get_live_btc_regime" in globals() else (0, "NEUTRALNY")
                                hits = []
                                raw_hits = []
                                raw_hits_lock = threading.Lock()
                                tot_c = len(top_cfd)
                                tp_cfg = atm.get_tuner_params()
                                macro_directive = refresh_genesis_macro_directive()
                                min_p_dyn = get_effective_min_prob(tp_cfg, macro_directive)
                                if 8 <= datetime.now().hour < 13:
                                    min_p_dyn = min(100, min_p_dyn + int(tp_cfg.get("london_prob_boost", 10)))
                                sl_m_dyn = tp_cfg.get("sl_mult", 1.0)
                                LATEST["macro_directive"]["effective_min_prob"] = min_p_dyn
                                def _worker_cfd(sym_w):
                                    if SCAN_STOP: return None
                                    scan_result = _scan_one_coin((
                                        "BITGET",
                                        sym_w,
                                        prices_map.get(sym_w, 0.0),
                                        rules_map.get(sym_w, {}),
                                        enabled_filters,
                                        1000.0,
                                        1.5 * macro_directive["risk_multiplier"],
                                    ))
                                    if scan_result and scan_result[0] == "hit" and isinstance(scan_result[1], dict):
                                        h = scan_result[1]
                                        with raw_hits_lock:
                                            raw_hits.append(dict(h))
                                        if sl_m_dyn != 1.0:
                                            td_w = 1 if h["side"] == "LONG" else -1
                                            h["stop"] = round(h["entry"] - td_w * abs(h["entry"] - h["stop"]) * sl_m_dyn, 6)
                                        ok_ob, ob_b, ob_tag = iom.get_orderflow_and_walls(h["symbol"], h["side"], h["entry"], h["tp"].__getitem__(0))
                                        sl_k = (abs(h["entry"] - h["stop"]) / max(1e-9, h["entry"])) * 100.0
                                        ok_k, kb, kt = aqm.evaluate_knn_pattern(h["side"], h.get("win_prob", 55), 25, sl_k, datetime.now().hour)
                                        ld, lt = aqm.get_lead_lag_impulse(sys.modules[__name__], h["symbol"])
                                        lb = 5 if ((h["side"] == "LONG" and ld == 1) or (h["side"] == "SHORT" and ld == -1)) else 0
                                        kl_q = fetch_klines("BITGET", h["symbol"], "15m", 35)
                                        reg_k, reg_b, reg_tag = elm.detect_volatility_regime(kl_q)
                                        ent_v, ok_ent, ent_tag = fqm.calc_shannon_entropy(kl_q)
                                        ent_b = 4 if ent_v < 0.68 else (-5 if not ok_ent else 0)
                                        ok_rt, rt_b, rt_tag = fqm.detect_whale_iceberg_and_redteam(h["side"], kl_q)
                                        qw_b, qw_tag = qnm.quantum_wave_interference(h["side"], h["entry"], h["tp"].__getitem__(0), h["stop"], kl_q)
                                        ok_nash, nash_b, nash_tag = qnm.detect_nash_predator_trap(h["side"], kl_q)
                                        bn_b, bn_tag = qep.check_binance_futures_lead(h["symbol"], h["side"], h["price"])
                                        sl_fp, fp_b, fp_tag = qep.profile_coin_fingerprint(kl_q)
                                        ok_tail, soc_b, tail_tag = qep.check_extreme_tail_and_social(h["symbol"], kl_q, [])
                                        if sl_fp != 1.0: h["stop"] = round(h["entry"] - (h["entry"] - h["stop"]) * sl_fp, 6)
                                        ai_pts = mbm.apply_brain_weights(ob_b, kb, lb, reg_b, rt_b, qw_b) + nash_b + bn_b + fp_b + soc_b + ent_b
                                        _doc_st = json.load(open("doctor_state.json", encoding="utf-8")) if os.path.exists("doctor_state.json") else {}
                                        _dir_pen = int(_doc_st.get("short_prob_penalty", 0)) if h["side"] == "SHORT" else int(_doc_st.get("long_prob_penalty", 0))
                                        h["win_prob"] = max(45, min(96, int(h.get("win_prob", 55)) + ai_pts - _dir_pen))
                                        extra_tags = [x for x in (ob_tag, kt, lt if lb else "", reg_tag, ent_tag, rt_tag, qw_tag, nash_tag, fp_tag, bn_tag if bn_b else "") if x]
                                        h["alpha_tag"] = " | ".join(([h["alpha_tag"]] if h.get("alpha_tag") else []) + extra_tags)
                                        knn_veto_on = float(mbm.load_brain().get("KNN", {}).get("w", 1.0)) > 0.30
                                        ok_k_eff = ok_k or (not knn_veto_on)
                                        if not (ok_ob and ok_k_eff and ok_rt and ok_nash):
                                            why_rej = "+".join([nm for flg, nm in ((ok_ob, "OB_WALL"), (ok_k, "KNN"), (reg_k != "CHOP", "CHOP_SHIELD"), (ok_rt, "RED_TEAM"), (ok_nash, "NASH_TRAP"), (ok_tail, "TAIL_LOCK")) if not flg]) or "SNIPER_FILTER"
                                            nzt.record_rejected_hypothesis(h["symbol"], h["side"], h["entry"], h["stop"], why_rej)
                                            for flg, nm in ((ok_ob, "OB_WALL"), (ok_k, "KNN"), (reg_k != "CHOP", "CHOP_SHIELD"), (ok_rt, "RED_TEAM"), (ok_nash, "NASH_TRAP")):
                                                if not flg: r24.record_funnel_drop(nm)
                                        if ok_tail and h["symbol"] not in sam.get_bitbase_blacklist() and sdm.check_sniper_quality(h["side"], btc_d, fetch_klines("BITGET", h["symbol"], "15m", 5))[0] and apm.validate_cfd_order(h["entry"], h["stop"], h["price"]) and h.get("win_prob", 0) >= 45:
                                            return h
                                    return None
                                done_c = 0
                                with ThreadPoolExecutor(max_workers=6) as ex_pool:
                                    futs = {ex_pool.submit(_worker_cfd, sym): sym for sym in top_cfd}
                                    for fut in as_completed(futs):
                                        if SCAN_STOP: break
                                        done_c += 1
                                        if mid and (done_c % 6 == 0 or done_c == tot_c):
                                            pct = int((done_c / tot_c) * 100)
                                            bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
                                            try: requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid, "text": f"⚡ <b>Skan CFD TOP-100 (12x Turbo):</b> ({done_c}/{tot_c})\n<code>[{bar}] {pct}%</code>", "parse_mode": "HTML", "reply_markup": kb_stop}, timeout=4)
                                            except Exception as err: log_listener_error("TG_LISTENER_SCAN_PROGRESS_ERR", err)
                                        res_h = fut.result()
                                        if res_h: hits.append(res_h)
                                if SCAN_STOP:
                                    if mid:
                                        try: requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid, "text": "🛑 <b>Skanowanie przerwane i zresetowane!</b>", "parse_mode": "HTML"}, timeout=4)
                                        except Exception as err: log_listener_error("TG_LISTENER_SCAN_STOP_ERR", err)
                                    return
                                apply_market_regime_to_hits(hits)
                                hits = [
                                    hit for hit in hits
                                    if hit.get("win_prob", 0) >= 45
                                ]
                                hits.sort(key=lambda hit: -hit.get("win_prob", 0))
                                eligible_hits, blocked_hits = apply_correlation_guard(hits) if hits else ([], [])
                                summary_hits = eligible_hits + blocked_hits
                                alert_hits = [
                                    hit for hit in eligible_hits
                                    if hit.get("win_prob", 0) >= min_p_dyn
                                ]
                                for hit in eligible_hits:
                                    hit["macro_threshold_blocked"] = hit.get("win_prob", 0) < min_p_dyn
                                LATEST["hits"] = raw_hits
                                raw_counts = {
                                    "A": sum(1 for hit in raw_hits if hit.get("win_prob", 0) >= 75),
                                    "B": sum(1 for hit in raw_hits if 60 <= hit.get("win_prob", 0) < 75),
                                    "C": sum(1 for hit in raw_hits if 45 <= hit.get("win_prob", 0) < 60),
                                }
                                summary_table = build_tg_sector_summary_table(summary_hits, tot_c, raw_counts)
                                log_cfd_hits_to_file(summary_hits, "SKAN")
                                if mid:
                                    try:
                                        requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid, "text": "✅ <b>Skan CFD TOP-100 zakonczony!</b>\n<code>[██████████] 100%</code>", "parse_mode": "HTML"}, timeout=15)
                                    except Exception as err:
                                        log_listener_error("TG_LISTENER_SCAN_COMPLETE_ERR", err)
                                btc_cm = str(btc_lbl).replace("<", "&lt;").replace(">", "&gt;")
                                daily_locked = pf.get_daily_guard_status()["locked"] if alert_hits else False
                                if alert_hits and not daily_locked:
                                    status_text = (
                                        f"✅ <b>SKAN CFD TOP-100 — AKTYWNE OKAZJE</b> ({btc_cm})\n"
                                        f"{len(alert_hits)} sygnałów spełnia próg alertu {min_p_dyn}%."
                                    )
                                elif daily_locked:
                                    status_text = "🔴 <b>DAILY DRAWDOWN LOCK</b> — sygnały zapisano, otwarcia wstrzymane."
                                else:
                                    _h_now = datetime.now().hour
                                    _sess_why = (
                                        "🛡️ <b>Aktywna Tarcza Sesji Londyn/NY (08–19)</b> — historycznie nieopłacalna (-58.6R), wymagany próg ≥78% + EMA200 1H."
                                        if 8 <= _h_now < 20 else
                                        ("🌙 <b>Okno Noc US (20–23)</b> — rynek w konsolidacji CHOP_RANGE (brak czystego odbicia)." if 20 <= _h_now <= 23 else "🌏 <b>Sesja Nocna / Azja (00–07)</b> — niska zmienność, brak czystych setupów.")
                                    )
                                    status_text = (
                                        f"⛔ <b>BRAK PEŁNYCH ALERTÓW</b> (próg: {min_p_dyn}%).\n{_sess_why}"
                                    )
                                if blocked_hits:
                                    status_text += f"\n🟡 CORRELATION_GUARD: blokada {len(blocked_hits)} sygnałów."
                                reply_markup = None
                                if not alert_hits:
                                    reply_markup = {"inline_keyboard": [[
                                        {"text": "🔄 Skanuj ponownie", "callback_data": "scan_cfd10"},
                                        {"text": "⬅ Menu", "callback_data": "back_menu"},
                                    ]]}
                                summary_payload = {
                                    "chat_id": cid,
                                    "text": status_text + "\n" + summary_table,
                                    "parse_mode": "HTML",
                                }
                                if reply_markup is not None:
                                    summary_payload["reply_markup"] = reply_markup
                                requests.post(
                                    tg_url(tok, "sendMessage"),
                                    json=summary_payload,
                                    timeout=15,
                                )
                                if alert_hits and not daily_locked:
                                    for h in sorted(alert_hits, key=lambda hit: -hit.get("win_prob", 0))[:2]:
                                        card_m = format_tg_card(h, "BITBASE")
                                        kb_m = {"inline_keyboard": [
                                            [{"text": f"✅ Obstawiłem {h['symbol']}", "callback_data": f"addp_{h['symbol']}"}, {"text": "⏳ Trigger", "callback_data": f"trigp_{h['symbol']}"}, {"text": "📋 1-Klik", "callback_data": f"b1c_{h['symbol']}"}, {"text": "🧪 Test", "callback_data": f"obstest_{h['symbol']}"}],
                                            [{"text": f"🧮 Plan ({h['symbol']})", "callback_data": f"plan_{h['symbol']}"}, {"text": "📈 Wykres", "callback_data": f"ch_{h['symbol']}"}, {"text": "📋 Kryteria", "callback_data": f"crit_{h['symbol']}"}, {"text": "🛡️ Audyt", "callback_data": f"aud_{h['symbol']}"}],
                                        ]}
                                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": card_m, "parse_mode": "HTML", "reply_markup": kb_m}, timeout=15)
                            except Exception as err:
                                error_text = log_listener_error("TG_LISTENER_SCAN_ERR", err)
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"⚠️ Blad skanu CFD: <code>{error_text}</code>", "parse_mode": "HTML"}, timeout=15)
                        threading.Thread(target=bg_cfd10, daemon=True).start()
                    elif cb == "scan_now":
                        m = requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"⏳ <b>Skanuje {ex}...</b>", "parse_mode": "HTML"}, timeout=6).json()
                        mid = m.get("result", {}).get("message_id")
                        def bg():
                            run_full_scan(show_term=False, tg_mid=mid)
                            hits_sorted = sorted(LATEST["hits"], key=lambda x: (-x.get("win_prob", 0), x["req_cap"]))
                            entry_hits = [
                                hit for hit in hits_sorted
                                if hit.get("correlation_guard") != "CORRELATION_GUARD"
                            ]
                            requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid, "text": f"✅ <b>Gotowe ({ex})!</b> Znaleziono: <b>{len(hits_sorted)}</b> (od najpewniejszej od gory) | W poblizu: <b>{len(LATEST['near'])}</b>", "parse_mode": "HTML"}, timeout=6)
                            if pf.get_daily_guard_status()["locked"]:
                                send_telegram("🔴 DAILY DRAWDOWN LOCK AKTYWNY — skan zapisany, alerty wejścia są wstrzymane.")
                                entry_hits = []
                            for idx, h in enumerate(entry_hits, 1):
                                kb_h = {"inline_keyboard": [[{"text": f"✅ Obstawiłem {h['symbol']}", "callback_data": f"addp_{h['symbol']}"}, {"text": "⏳ Trigger", "callback_data": f"trigp_{h['symbol']}"}, {"text": "📈 Wykres", "callback_data": f"ch_{h['symbol']}"}, {"text": "📋 Kryteria", "callback_data": f"crit_{h['symbol']}"}, {"text": "🧮 Planner", "callback_data": f"plan_{h['symbol']}"}], [{"text": f"🌐 Otworz {ex} ({h['symbol']})", "url": get_exchange_url(ex, h['symbol'])}]]}
                                send_telegram(format_tg_card(h, ex, f" #{idx}"), kb_h)
                                time.sleep(0.35)
                            if hits_sorted and not entry_hits:
                                blocked_count = sum(1 for hit in hits_sorted if hit.get("correlation_guard") == "CORRELATION_GUARD")
                                if blocked_count:
                                    send_telegram(f"🟡 CORRELATION_GUARD: {blocked_count} sygnałów przekroczyło limit kierunkowy; alerty wejścia pominięto.")
                            if LATEST["near"]:
                                rows = [f"{n['symbol'].replace('USDT',''):<6} {n['side']:<5} {n['dist_pct']}% ({n['eta_str']})" for n in LATEST["near"].__getitem__(slice(0, 12))]
                                send_telegram("👀 <b>Obserwowane (blisko wybicia):</b>\n<pre>" + "\n".join(rows) + "</pre>")
                            tg_menu(cid, tok)
                        threading.Thread(target=bg, daemon=True).start()
                    if cb == "export_paper_ai":
                        res_d = paid.distill_paper_knowledge()
                        r_obj = res_d.get("rules", res_d)
                        send_telegram(
                            f"🧠 <b>BAZA WIEDZY PAPER-AI</b>\n"
                            f"• Przeanalizowane zamknięcia: <b>{r_obj.get('analyzed_trades', 0)}</b>\n"
                            f"• Zalecany SL: <b>{r_obj.get('recommended_sl_mult', 1.35)}x</b> | TP1: <b>{r_obj.get('recommended_tp1_r', 0.75)}R</b>\n"
                            f"• Czarna Lista 72H: <b>{r_obj.get('blacklist_72h_count', 0)}</b> par"
                        )
                        if os.path.exists("paper_trading_learning_log.txt") and os.path.getsize("paper_trading_learning_log.txt") > 0:
                            with open("paper_trading_learning_log.txt", "rb") as _doc_f:
                                requests.post(tg_url(tok, "sendDocument"), data={"chat_id": cid, "caption": "📚 Pełny dziennik nauki Paper-Tradingu 24/7"}, files={"document": _doc_f}, timeout=20)
                        else:
                            send_telegram("ℹ️ Dziennik <code>paper_trading_learning_log.txt</code> zbiera teraz otwarte pozycje (14 slotów) — plik pojawi się po pierwszym zamknięciu.")
                        continue
                    if cb == "paper_learn_rep":
                        send_telegram(ds24.get_full_paper_learning_report())
                        continue
                    elif cb == "demo_pro":
                        try:
                            rep = ds24.get_demo_pro_report()
                            kb_p = {"inline_keyboard": [[{"text": "🚀 Start / Reset Symulacji PRO", "callback_data": "demo_pro_new"}, {"text": "🔄 Odswiez PRO", "callback_data": "demo_pro"}], [{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}
                            if not rep:
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "🏆 <b>SYMULACJA PRO #2 (1000$ | Plynne + Rezim BTC + Partial TP 1.5R)</b>\nKliknij przycisk ponizej, aby wystartowac ulepszona symulacje rownolegle do obecnej!", "parse_mode": "HTML", "reply_markup": kb_p}, timeout=6)
                            else:
                                t_pct = min(10, max(0, int(((24.0 - rep["rem_h"]) / 24.0) * 100)))
                                t_bar = "█"*(t_pct//10) + "░"*(10 - t_pct//10)
                                pos_idx = min(10, max(0, int(((rep["total_pnl"] + 50.0) / 150.0) * 10)))
                                pnl_gauge = "📉 " + "".join("●" if k == pos_idx else "═" for k in range(11)) + " 📈"
                                rows_p = [f"• <b>{p['symbol']}</b> ({p['side']} | {p['win_prob']}%) — {p['close_reason'] if p['closed'] else ('🟢 Aktywna' if p['entered'] else '⏳ Czeka')} | <b>{p['realized_pnl']:+.2f}$</b>" for p in rep["positions"]]
                                msg_p = (
                                    f"🏆 <b>SYMULACJA PRO #2 ({rep['exchange']} | Plynne + BTC + 1.5R BE)</b>\n"
                                    f"⏳ Odliczanie: <code>[{t_bar}] {t_pct}%</code> (zostalo <b>{rep['rem_h']}h</b>)\n"
                                    f"{pnl_gauge}\n"
                                    f"💰 Kapital: <b>1000.00$</b> → Saldo: <b>{rep['equity']:.2f}$</b> (<b>{rep['total_pnl']:+.2f}$</b> / {rep['pnl_pct']:+.2f}%)\n"
                                    f"🎯 Skutecznosc: <b>{rep['win_rate']}%</b> (✅ {rep['wins']} / ❌ {rep['losses']})\n\n"
                                    + "\n".join(rows_p)
                                )
                                try:
                                    cb_img = ds24.build_demo_chart_png(rep)
                                    if cb_img:
                                        requests.post(tg_url(tok, "sendPhoto"), data={"chat_id": cid, "caption": "📈 Wykres Symulacji PRO #2"}, files={"photo": ("pro.png", cb_img, "image/png")}, timeout=12)
                                except Exception as err:
                                    log_listener_error("TG_LISTENER_DEMO_PRO_CHART_ERR", err)
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": msg_p, "parse_mode": "HTML", "reply_markup": kb_p}, timeout=6)
                        except Exception as err:
                            error_text = log_listener_error("TG_LISTENER_DEMO_PRO_ERR", err)
                            send_telegram(f"⚠️ Blad Symulacji PRO: <code>{error_text}</code>")
                    elif cb == "demo_pro_new":
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "⏳ <b>Skanuje plynne pary (BYBIT) z filtrem rezimu BTC dla Symulacji PRO #2...</b>", "parse_mode": "HTML"}, timeout=6)
                        def bg_pro():
                            sim = ds24.start_demo_pro_24h()
                            if not sim:
                                send_telegram("⚠️ Brak sygnalow zgodnych z rezimem BTC w tym momencie. Sprobuj za kilka minut.")
                            else:
                                send_telegram(f"✅ <b>Wystartowano Symulacje PRO #2 (1000$) na {sim['exchange']}!</b>\nOtwarto <b>{len(sim['positions'])}</b> plynnych pozycji. Kliknij <b>🏆 Symulacja PRO #2</b>, aby sledzic wynik.")
                        threading.Thread(target=bg_pro, daemon=True).start()
                    elif cb == "demo_24h":
                        try:
                            rep = ds24.get_demo_report()
                            kb_d = {"inline_keyboard": [[{"text": "🚀 Nowa Symulacja 24H", "callback_data": "demo_24h_new"}, {"text": "🔄 Odswiez Podglad", "callback_data": "demo_24h"}], [{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}
                            if not rep:
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "📊 <b>PODGLAD SYMULACJI 24H (1000$)</b>\nBrak aktywnej symulacji. Kliknij <b>🚀 Nowa Symulacja 24H</b>!", "parse_mode": "HTML", "reply_markup": kb_d}, timeout=6)
                            else:
                                t_pct = min(10, max(0, int(((24.0 - rep["rem_h"]) / 24.0) * 100)))
                                t_bar = "█"*(t_pct//10) + "░"*(10 - t_pct//10)
                                pos_idx = min(10, max(0, int(((rep["total_pnl"] + 50.0) / 150.0) * 10)))
                                pnl_gauge = "📉 " + "".join("●" if k == pos_idx else "═" for k in range(11)) + " 📈"
                                rows_d = []
                                for p in rep["positions"]:
                                    tps_s = "".join("✅" if x else "⬜" for x in p["hit_tps"])
                                    st_p = p["close_reason"] if p["closed"] else ("🟢 Aktywna" if p["entered"] else "⏳ Czeka")
                                    rows_d.append(f"• <b>{p['symbol']}</b> ({p['side']}) — {st_p} | TP:{tps_s} | <b>{p['realized_pnl']:+.2f}$</b>")
                                msg_d = (
                                    f"📊 <b>PODGLAD SYMULACJI 24H ({rep['exchange']})</b>\n"
                                    f"⏳ Odliczanie: <code>[{t_bar}] {t_pct}%</code> (zostalo <b>{rep['rem_h']}h</b>)\n"
                                    f"{pnl_gauge}\n"
                                    f"💰 Kapital: <b>1000.00$</b> → Saldo: <b>{rep['equity']:.2f}$</b> (<b>{rep['total_pnl']:+.2f}$</b> / {rep['pnl_pct']:+.2f}%)\n"
                                    f"🎯 Skutecznosc: <b>{rep['win_rate']}%</b> (✅ {rep['wins']} / ❌ {rep['losses']})\n\n"
                                    + "\n".join(rows_d)
                                )
                                try:
                                    chart_b = ds24.build_demo_chart_png(rep)
                                    if chart_b:
                                        requests.post(tg_url(tok, "sendPhoto"), data={"chat_id": cid, "caption": f"📈 Wykres Symulacji 24H ({rep['exchange']})"}, files={"photo": ("sim.png", chart_b, "image/png")}, timeout=12)
                                except Exception as err:
                                    log_listener_error("TG_LISTENER_DEMO_CHART_ERR", err)
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": msg_d, "parse_mode": "HTML", "reply_markup": kb_d}, timeout=6)
                        except Exception as err:
                            error_text = log_listener_error("TG_LISTENER_DEMO_24H_ERR", err)
                            send_telegram(f"⚠️ Blad podgladu symulacji: <code>{error_text}</code>")
                    elif cb == "demo_24h_new":
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "⏳ <b>Tworze Symulacje 24H (1000$) z dopasowanych monet...</b>", "parse_mode": "HTML"}, timeout=6)
                        def bg_d24():
                            sim = ds24.start_demo_24h()
                            if not sim:
                                send_telegram("⚠️ Brak sygnalow w tym cyklu. Kliknij Skanuj lub zmien gielde.")
                            else:
                                send_telegram(f"✅ <b>Rozpoczeto Symulacje 24H (1000$) na {sim['exchange']}!</b>\nOtwarto <b>{len(sim['positions'])}</b> pozycji. Kliknij <b>📊 Podglad Symulacji</b>, aby zobaczyc wykres.")
                        threading.Thread(target=bg_d24, daemon=True).start()
                    elif cb == "demo_tg":
                        fill_demo()
                        for d in LATEST["hits"]: send_telegram(format_tg_card(d, ex, " [DEMO]"), {"inline_keyboard": [[{"text": f"✅ Obstawiłem {d['symbol']}", "callback_data": f"addp_{d['symbol']}"}, {"text": "📈 Wykres", "callback_data": f"ch_{d['symbol']}"}, {"text": "🧮 Planner", "callback_data": f"plan_{d['symbol']}"}]]})
                        tg_menu(cid, tok)
                    if cb.startswith("obstest_"):
                        tsym = cb.replace("obstest_", "")
                        xray = json.load(open("last_scan_full_xray.json", encoding="utf-8")) if os.path.exists("last_scan_full_xray.json") else {}
                        _cc_t = json.load(open("cards_cache.json", encoding="utf-8")) if os.path.exists("cards_cache.json") else {}
                        hit_t = _cc_t.get(tsym) or next((x for x in xray.get("hits_full", []) if x.get("symbol") == tsym), None)
                        if not hit_t:
                            kl_fb = fetch_klines("BITGET", tsym, "15m", 60)
                            pr_fb = float(kl_fb["c"][-1]) if kl_fb and kl_fb.get("c") else 1.0
                            hit_t = {"symbol": tsym, "side": "LONG", "entry": pr_fb, "stop": round(pr_fb * 0.985, 6), "tp": [round(pr_fb * m, 6) for m in (1.015, 1.03, 1.045)]}
                        ap_l = pf.load_positions()
                        en_t, sl_t = float(hit_t.get("entry", 1.0)), float(hit_t.get("stop", 0.98))
                        sd_t = abs(en_t - sl_t) or (en_t * 0.01)
                        td_t = 1 if hit_t.get("side") == "LONG" else -1
                        tps_t = hit_t.get("tp") or [round(en_t + td_t * sd_t * m, 6) for m in (0.75, 1.5, 2.5)]
                        ap_l.append({"id": f"TEST_{tsym}_{int(time.time())}", "exchange": "BITGET", "symbol": f"TEST_{tsym}", "side": hit_t.get("side", "LONG"), "entry": en_t, "stop": sl_t, "tp": tps_t[:3], "tp_r": [0.75, 1.5, 2.5], "tp_weights": [0.5, 0.3, 0.2], "tracked_as": "OBSTAWIONE", "is_test": True, "qty": round(3.0 / sd_t, 4), "margin": 15.0, "risk": 3.0, "lev": 10, "hit_tps": [False, False, False], "opened_ts": time.time()})
                        pf.save_positions(ap_l)
                        send_telegram(f"🧪 <b>[TRYB TEST] Dodano {tsym}</b> — sprawdzam reakcję Strażnika...")
                        pf.check_positions_guardian()
                    if cb == "clear_test_pos":
                        pf.save_positions([p for p in pf.load_positions() if not p.get("is_test") and not str(p.get("symbol", "")).startswith("TEST_")])
                        send_telegram("🧹 <b>Wyczyszczono pozycje testowe [TEST]!</b>")
                    if cb.startswith("b1c_"):
                        bsym = cb.replace("b1c_", "")
                        _cc_b = json.load(open("cards_cache.json", encoding="utf-8")) if os.path.exists("cards_cache.json") else {}
                        bhit = _cc_b.get(bsym) or next((x for x in LATEST.get("hits", []) if isinstance(x, dict) and x.get("symbol") == bsym), None)
                        if not bhit:
                            xray = json.load(open("last_scan_full_xray.json", encoding="utf-8")) if os.path.exists("last_scan_full_xray.json") else {}
                            bhit = next((x for x in xray.get("hits_full", []) if x.get("symbol") == bsym), None)
                        if not bhit:
                            msg_txt = str(callback_message.get("text", ""))
                            side_fb = "SHORT" if "SHORT" in msg_txt else "LONG"
                            td_fb = 1 if side_fb == "LONG" else -1
                            kl_b = fetch_klines("BITGET", bsym, "15m", 60)
                            pr_b = float(kl_b["c"][-1]) if kl_b and kl_b.get("c") else 1.0
                            sd_fb = pr_b * 0.018
                            bhit = {"side": side_fb, "entry": pr_b, "stop": round(pr_b - td_fb * sd_fb, 6), "tp": [round(pr_b + td_fb * sd_fb * m, 6) for m in (0.75, 1.5, 2.5)]}
                        for b_msg in b1c.build_bitbase_1click_messages(bsym, bhit.get("side", "LONG"), bhit.get("entry", 1.0), bhit.get("stop", 0.98), bhit.get("tp")):
                            send_telegram(b_msg)
                    if cb == "briefing_now":
                        send_telegram(cbm.build_commander_briefing("EVENING_US" if datetime.now().hour >= 18 else "MORNING"))
                    if cb.startswith("crit_"):
                        csym = cb.replace("crit_", "")
                        cfile = os.path.join(os.getcwd(), "criteria_cache.json")
                        cdata = json.load(open(cfile, encoding="utf-8")) if os.path.exists(cfile) else {}
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": cdata.get(csym, f"📋 Brak danych kryteriów dla {csym}."), "parse_mode": "HTML"}, timeout=10)
                    if cb.startswith("chtgl_"):
                        _, tsym, tkey = cb.split("_", 2)
                        cm.toggle_chart_opt(tkey)
                        requests.post(tg_url(tok, "editMessageReplyMarkup"), json={"chat_id": cid, "message_id": callback_message.get("message_id"), "reply_markup": build_chart_inline_kb(tsym)}, timeout=10)
                    if cb.startswith("leg_"):
                        lkey = cb.replace("leg_", "")
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": sdm.get_legend_text(lkey), "parse_mode": "HTML", "reply_markup": {"inline_keyboard": [[{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}}, timeout=10)
                    if cb.startswith("ch_"):
                        sym = cb.replace("ch_", ""); buf, ta_info = cm.build_chart_buf(ex, sym)
                        if buf and ta_info:
                            requests.post(tg_url(tok, "sendPhoto"), data={"chat_id": cid, "caption": f"📈 <b>{sym} ({ex})</b>\n{ta_info['summary']}", "parse_mode": "HTML", "reply_markup": json.dumps(build_chart_inline_kb(sym))}, files={"photo": ("c.png", buf, "image/png")}, timeout=15)
                    elif cb == "bt_menu":
                        kb_bt = {"inline_keyboard": [
                            [{"text": "📜 BTCUSDT (historia)", "callback_data": "bt_BTCUSDT"}, {"text": "📜 ETHUSDT (historia)", "callback_data": "bt_ETHUSDT"}],
                            [{"text": "📜 SOLUSDT (historia)", "callback_data": "bt_SOLUSDT"}, {"text": "📜 BNBUSDT (historia)", "callback_data": "bt_BNBUSDT"}],[{"text": "🌐 Portfel TOP 10", "callback_data": "bt_M10"}],[{"text": "🌐 Portfel TOP 20", "callback_data": "bt_M20"}],
                            [{"text": "🚀 Rotacja TOP-3 Liderow", "callback_data": "bt_ROT3"}],
                            [{"text": "⚡ CFD Turbo (Squeeze + Piramida)", "callback_data": "bt_CFD"}],
                            [{"text": "🛑 STOP / Reset Backtestu", "callback_data": "bt_stop"}], [{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]
                        ]}
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "📜 <b>BACKTEST HISTORYCZNY</b>\nWybierz monetę (symulacja 1000 USDT, ryzyko 1%; główne pary od 2017-08-17, jeśli historia jest dostępna; koniec: bieżący dzień UTC):", "parse_mode": "HTML", "reply_markup": kb_bt}, timeout=6)
                    elif cb == "bt_stop":
                        bt20.BT_STOP = True
                        send_telegram("🛑 <b>Zatrzymano i zresetowano Backtest!</b> Mozesz uruchomic nowy test.")
                    elif cb.startswith("bt_"):
                        bt20.BT_STOP = False
                        bsym = cb.replace("bt_", "").strip()
                        m = requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"⏳ <b>Start {bsym}...</b> [0%]", "parse_mode": "HTML"}, timeout=6).json()
                        mid = m.get("result", {}).get("message_id")
                        def bg_bt():
                            st = {"t": 0.0}
                            def ub(p, info):
                                if mid and time.time() - st["t"] >= 1.5:
                                    st["t"] = time.time(); bar = "█"*(p//10) + "░"*(10 - p//10)
                                    try: requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid, "text": f"⏳ <b>{info}</b>\n<code>[{bar}] {p}%</code>", "parse_mode": "HTML", "reply_markup": {"inline_keyboard": [[{"text": "🛑 STOP / Reset", "callback_data": "bt_stop"}]]}}, timeout=5)
                                    except Exception as err: log_listener_error("TG_LISTENER_BACKTEST_PROGRESS_ERR", err)
                            t20 = ["BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","ADAUSDT","DOGEUSDT","AVAXUSDT","LINKUSDT","DOTUSDT","TRXUSDT","LTCUSDT","BCHUSDT","ATOMUSDT","UNIUSDT","NEARUSDT","APTUSDT","FILUSDT","INJUSDT","OPUSDT"]
                            res = bt20.run_multi_backtest_2020(t20.__getitem__(slice(0, 10)), 2020, 1000.0, ub) if bsym=="M10" else (bt20.run_cfd_turbo_2020([x for x in apm.get_cfd_top60_symbols() if acm.classify_symbol(x)[0]], 2020, 1000.0) if bsym=="CFD" else (bt20.run_rotation_top3_2020(["BTCUSDT","DOTUSDT","LINKUSDT","TRXUSDT","ADAUSDT","DOGEUSDT","INJUSDT","BCHUSDT"], 2020, 1000.0) if bsym=="ROT3" else (bt20.run_multi_backtest_2020(t20, 2020, 1000.0, ub) if bsym=="M20" else bt20.run_backtest_2020(bsym, 2020, 1000.0, 1.0, ub))))
                            if mid:
                                try: requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid, "text": f"✅ <b>Zakonczono analizę {bsym}!</b>\n<code>[██████████] 100%</code>", "parse_mode": "HTML"}, timeout=5)
                                except Exception as err: log_listener_error("TG_LISTENER_BACKTEST_COMPLETE_ERR", err)
                            if not res: send_telegram(f"⚠️ Brak danych dla {bsym}"); return
                            yr_l = "\n".join(f"• <b>{y}:</b> {v:+.2f}$" for y, v in sorted(res["yearly"].items()))
                            mo_l = "\n".join(f"• {k}: <b>{v:+.2f}$</b>" for k, v in sorted(res["monthly"].items()).__getitem__(slice(-12, None)))
                            cs_l = ("\n\n<b>🏆 MONETY:</b>\n" + "\n".join(f"• <b>{c}:</b> {v:+.2f}$ (WR {w}%)" for c, v, w in res["coin_stats"].__getitem__(slice(0, 10)))) if "coin_stats" in res else ""
                            cb_img = bt20.build_bt_chart_png(res)
                            if cb_img: requests.post(tg_url(tok, "sendPhoto"), data={"chat_id": cid, "caption": f"📈 {res['symbol']} ({res['date_from']} -> {res['date_to']})"}, files={"photo": ("bt.png", cb_img, "image/png")}, timeout=15)
                            send_telegram(f"📜 <b>{res['symbol']}</b> ({res['date_from']} → {res['date_to']})\n💰 1000$ → <b>{res['final_cap']:.2f}$</b> (<b>{res['net_pct']:+.1f}%</b>) | WR: <b>{res['win_rate']}%</b>\n\n<b>📊 LATA:</b>\n{yr_l}\n\n<b>🗓️ OSTATNIE 12 MIES.:</b>\n{mo_l}{cs_l}\n\n<b>Co to oznacza w praktyce:</b> wynik pokazuje zachowanie strategii na dostępnej historii.\nNie jest prognozą ani gwarancją; uwzględnij prowizje, poślizg i ryzyko.")
                        threading.Thread(target=bg_bt, daemon=True).start()
                    elif cb == "chart_layers":
                        st_l = load_settings()
                        cur_l = st_l.get("layers", {"ema": True, "smc": True, "sr": True, "fvg": True})
                        txt_l = "⚙️ <b>WARSTWY WYKRESU SMC / EMA</b>\nKliknij warstwe, aby wlaczyc/wylaczyc na wykresach:"
                        kb_l = {"inline_keyboard": [
                            [{"text": f"{'✅' if cur_l.get('ema', True) else '❌'} EMA 21/50/200", "callback_data": "tgl_l_ema"},
                             {"text": f"{'✅' if cur_l.get('smc', True) else '❌'} SMC / OrderBlocks", "callback_data": "tgl_l_smc"}],
                            [{"text": f"{'✅' if cur_l.get('sr', True) else '❌'} Wsparcia/Opory", "callback_data": "tgl_l_sr"},
                             {"text": f"{'✅' if cur_l.get('fvg', True) else '❌'} FVG / Imbalance", "callback_data": "tgl_l_fvg"}],
                            [{"text": "🧹 Wyczyść [TEST]", "callback_data": "clear_test_pos"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]
                        ]}
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": txt_l, "parse_mode": "HTML", "reply_markup": kb_l}, timeout=15)
                    elif cb.startswith("tgl_l_"):
                        lk = cb.replace("tgl_l_", "")
                        st_l = load_settings()
                        cur_l = st_l.setdefault("layers", {"ema": True, "smc": True, "sr": True, "fvg": True})
                        cur_l[lk] = not cur_l.get(lk, True)
                        save_settings(st_l)
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": f"✅ Przelaczono warstwe <b>{lk.upper()}</b> -> <b>{'WLACZONA' if cur_l[lk] else 'WYLACZONA'}</b>", "parse_mode": "HTML"}, timeout=15)
                    elif cb.startswith("bbl_"):
                        bs = sam.add_to_bitbase_blacklist(cb.replace("bbl_", ""))
                        send_telegram(f"🚫 Dodano <b>{bs}</b> do czarnej listy BitBase (nadal badana w laboratoriach, zero alertow).")
                    elif cb.startswith("aud_"):
                        sym_a = cb.replace("aud_", "")
                        rep_a = cam.audit_token_contract(sym_a)
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": rep_a, "parse_mode": "HTML"}, timeout=15)
                    elif cb == "open_chrome_ui":
                        import subprocess
                        subprocess.Popen(["am", "start", "--user", "0", "-a", "android.intent.action.VIEW", "-d", "http://127.0.0.1:5000"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "🌐 <b>Otwieram Pulpit PRO 2.0 w Chrome...</b>\nAdres: <a href=\"http://127.0.0.1:5000\">http://127.0.0.1:5000</a>", "parse_mode": "HTML"}, timeout=10)
                    elif cb == "scan_pd":
                        p_msg = requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "🚀 <b>Skanuję WSZYSTKIE pary na giełdzie (7 wzorców Pump & Dump + Wywiad Sieciowy)...</b>\n<code>[░░░░░░░░░░] 0%</code>", "parse_mode": "HTML"}, timeout=15).json()
                        p_mid = p_msg.get("result", {}).get("message_id")
                        uniq_syms = apm.get_all_futures_symbols()
                        tot_u = max(1, len(uniq_syms))
                        pd_hits, done_u = [], 0
                        with ThreadPoolExecutor(max_workers=20) as pdp:
                            for r_pd in pdp.map(apm.scan_macro_pump_dump_coin, uniq_syms):
                                done_u += 1
                                if r_pd: pd_hits.append(r_pd)
                                if p_mid and (done_u % 28 == 0 or done_u == tot_u):
                                    pct_u = int(done_u * 100 / tot_u)
                                    bars_u = "█" * (pct_u // 10) + "░" * (10 - pct_u // 10)
                                    try:
                                        requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": p_mid, "text": f"🚀 <b>Skanuję {tot_u} par (7 wzorców Pump & Dump)...</b>\n<code>[{bars_u}] {pct_u}%</code> ({done_u}/{tot_u})", "parse_mode": "HTML"}, timeout=10)
                                    except Exception as err: log_listener_error("TG_LISTENER_PUMP_PROGRESS_ERR", err)
                        if not pd_hits:
                            requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "⠀⠀🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥\n⛔ <b>BRAK AKTYWNYCH SYGNAŁÓW</b> ⛔\n⠀⠀🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥\n🚀 <b>Skan Pump & Dump (100% par na giełdzie)</b>\nSprawdzono rynek pod kątem <b>7 wzorców</b>:\n1️⃣ <i>Wybicie z bazy (BLZ/LOOM)</i> — skok vol &gt;4x na 1D\n2️⃣ <i>Blow-Off Top (TRB/CYBER)</i> — rajd &gt;100% + knot odrzucenia\n3️⃣ <i>Parabolic Rug Bleed (RAVE/OM)</i> — spadek po paraboli pod MA7/MA25\n4️⃣ <i>Flash Pump &amp; Dump (15M)</i> — szybka pompa &gt;8% i zrzut\n5️⃣ <i>Bot Ping-Pong</i> — równe słupki 50/50 + wybicie\n6️⃣ <i>Funding Squeeze</i> — ujemny funding &lt;-0.15%\n7️⃣ <i>Staircase Dump</i> — 5+ zielonych 1H + pierwsza czerwona", "parse_mode": "HTML"}, timeout=15)
                        else:
                            pd_hits.sort(key=lambda x: -x.get("win_prob", 0))
                            LATEST["hits"] = pd_hits.__getitem__(slice(0, 4))
                            requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "⠀⠀🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩\n✅ <b>SĄ AKTYWNE OKAZJE!</b> ✅\n⠀⠀🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩\n🚀 <b>WYKRYTO POMPĘ / ZRZUT (7 WZORCÓW)!</b>", "parse_mode": "HTML"}, timeout=15)
                            for h in pd_hits.__getitem__(slice(0, 4)):
                                tps_p = h.get("tp", [])
                                card_p = (
                                    f"{h.get('mode', '🚀 PUMP/DUMP')} — <b>{h['symbol']} ({h['side']})</b>\n"
                                    f"🏅 Poziom: <b>{atm.get_tier_label(h.get('win_prob', 60))}</b> | 🎯 Szansa: <b>{h['win_prob']}%</b> | 🧬 <i>{h['alpha_tag']}</i>\n📐 <b>Wzorzec:</b> {h.get('pattern_fit', '-')}\n📖 <b>Rozwoj sytuacji:</b> <i>{h.get('narrative', '-')}</i>\n"
                                    f"💵 Cena: <code>{h['price']}</code> | 🛑 SL: <code>{h['stop']}</code>\n"
                                    f"✅ TP1: <code>{tps_p.__getitem__(0)}</code> | 💰 TP2: <code>{tps_p.__getitem__(1)}</code> | 🏆 TP3: <code>{tps_p.__getitem__(2)}</code>"
                                )
                                kb_p = {"inline_keyboard": [[{"text": f"🧮 Plan ({h['symbol']})", "callback_data": f"plan_{h['symbol']}"}, {"text": "➕ Obstawiam", "callback_data": f"addp_{h['symbol']}"}, {"text": "📈 Wykres", "callback_data": f"ch_{h['symbol']}"}, {"text": "📋 Kryteria", "callback_data": f"crit_{h['symbol']}"}, {"text": "🛡️ Audyt", "callback_data": f"aud_{h['symbol']}"}, {"text": "🚫 Brak BitBase", "callback_data": f"bbl_{h['symbol']}"}]]}
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": card_p, "parse_mode": "HTML", "reply_markup": kb_p}, timeout=15)
                    elif cb == "clear_cfd_hist":
                        if os.path.exists(CFD_HIST_FILE): os.remove(CFD_HIST_FILE)
                        send_telegram("🗑️ <b>Historia trafien Live CFD zostala wyczyszczona!</b>")
                    elif cb in ("scan_tradfi", "scan_tradfi_now"):
                        m_tf = requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": "🏛️ <b>Skanuję Rynki TradFi (Surowce, Indeksy, Tech/AI)...</b>\n<code>[██░░░░░░░░] 20%</code>", "parse_mode": "HTML"}, timeout=15).json()
                        mid_tf = m_tf.get("result", {}).get("message_id")
                        def bg_tf():
                            try:
                                if mid_tf:
                                    requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid_tf, "text": "🏛️ <b>Analizuję 28 kontraktów TradFi (1H/4H ATR)...</b>\n<code>[██████░░░░] 60%</code>", "parse_mode": "HTML"}, timeout=8)
                                rep_tf = tsm.run_tradfi_dedicated_scan(sys.modules[__name__], acm)
                                if mid_tf:
                                    requests.post(tg_url(tok, "editMessageText"), json={"chat_id": cid, "message_id": mid_tf, "text": "✅ <b>Skan Rynków TradFi zakończony!</b>\n<code>[██████████] 100%</code>", "parse_mode": "HTML"}, timeout=8)
                                requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": rep_tf[:3900], "parse_mode": "HTML", "reply_markup": {"inline_keyboard": [[{"text": "🔄 Odśwież TradFi", "callback_data": "scan_tradfi_now"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}}, timeout=15)
                            except Exception as e_tf:
                                send_telegram(f"⚠️ Błąd skanu TradFi: <code>{e_tf}</code>")
                        threading.Thread(target=bg_tf, daemon=True).start()
                    elif cb == "export_genesis_ai":
                        import glob as _gb, subprocess as _sp
                        gdir = os.path.expanduser("~/genesis_aether_vault")
                        edir = os.path.expanduser("~/.ecosystem")
                        gname = "genesis_pelny_pakiet.txt"
                        gparts = ["=== PELNY ZRZUT PROJEKTU GENESIS + MOST EKOSYSTEMU ==="]
                        for _tn in ("genesis", "genesis_gui", "genesis_wd", "supervisor"):
                            try:
                                _to = _sp.run(["tmux", "capture-pane", "-pt", _tn], capture_output=True, text=True, timeout=3).stdout
                                if _to: gparts.append(f"=== TMUX {_tn} ===\n" + "\n".join(_to.strip().splitlines()[-35:]))
                            except Exception: pass
                        for _ef in sorted(_gb.glob(os.path.join(edir, "*.*"))):
                            if os.path.isfile(_ef):
                                gparts.append(f"=== ECOSYSTEM: {os.path.basename(_ef)} ===\n" + open(_ef, encoding="utf-8", errors="ignore").read()[-15000:])
                        for _gf in sorted(_gb.glob(os.path.join(gdir, "*.json")) + _gb.glob(os.path.join(gdir, "*.txt")) + _gb.glob(os.path.join(gdir, "*.md"))):
                            if os.path.isfile(_gf):
                                gparts.append(f"=== GENESIS DANE: {os.path.basename(_gf)} ===\n" + open(_gf, encoding="utf-8", errors="ignore").read()[-15000:])
                        for _gpy in sorted(_gb.glob(os.path.join(gdir, "*.py"))):
                            gparts.append(f"=== GENESIS KOD: {os.path.basename(_gpy)} ===\n" + open(_gpy, encoding="utf-8", errors="ignore").read())
                        full_g = "\n\n".join(gparts)
                        open(gname, "w", encoding="utf-8").write(full_g)
                        try: open("/storage/emulated/0/Download/" + gname, "w", encoding="utf-8").write(full_g)
                        except Exception: pass
                        with open(gname, "rb") as g_bin:
                            requests.post(tg_url(tok, "sendDocument"), data={"chat_id": cid, "caption": "🌌 Kompletny Pakiet GENESIS (1 plik: Kod + Most Makro + Dialog AI + Konsola tmux, zapisany tez w Pobrane)"}, files={"document": g_bin}, timeout=25)
                    elif cb == "export_mega_ai":
                        import glob as _gb
                        mname = "pelny_pakiet_ai.txt"
                        mparts = ["=== PELNY ZRZUT SYSTEMU CRYPTO PRO (RAPORTY + BAZY + KOD) ==="]
                        for fn in ("PROJECT_MASTER.md", "SESSION_NOTES.txt", "raport_24h_dla_ai.txt", "funnel_stats.json", "shadow_rejects.jsonl", "forecast_ledger.json", "evolution_tournament.json", "tuner_state.json", "module_heartbeats.json", "qa_health_history.json", "last_scan_full_xray.json", "tradfi_markets_xray.json"):
                            if os.path.exists(fn):
                                mparts.append(f"=== DANE: {fn} ===\n" + open(fn, encoding="utf-8", errors="ignore").read())
                        if os.path.isdir("archive_reports"):
                            for af in sorted(os.listdir("archive_reports"))[-10:]:
                                mparts.append(f"=== ARCHIWUM: {af} ===\n" + open(os.path.join("archive_reports", af), encoding="utf-8", errors="ignore").read())
                        for _pyf in sorted(_gb.glob("*.py")):
                            mparts.append(f"=== KOD: {_pyf} ===\n" + open(_pyf, encoding="utf-8", errors="ignore").read())
                        full_m = "\n\n".join(mparts)
                        open(mname, "w", encoding="utf-8").write(full_m)
                        try: open("/storage/emulated/0/Download/" + mname, "w", encoding="utf-8").write(full_m)
                        except Exception: pass
                        with open(mname, "rb") as m_bin:
                            requests.post(tg_url(tok, "sendDocument"), data={"chat_id": cid, "caption": "🧠 Kompletny Pakiet AI (1 plik: Raport 24H + wszystkie bazy + archiwum + caly kod .py, zapisany tez w Pobrane)"}, files={"document": m_bin}, timeout=25)
                    elif cb == "recap_72h_charts":
                        txt72, top_r = r24.build_72h_targets_recap(72)
                        with open("podsumowanie_targetow_72h.txt", "rb") as f72:
                            requests.post(tg_url(tok, "sendDocument"), data={"chat_id": cid, "caption": "🎯 Lista wszystkich targetow z ostatnich 72H (zapisana tez w Pobrane) + generuje wykresy porownawcze..."}, files={"document": f72}, timeout=20)
                        for item in top_r[-5:]:
                            s_ch = item.get("sym", "")
                            if s_ch:
                                buf_c, _ = cm.build_chart_buf("BITGET", s_ch)
                                if buf_c:
                                    requests.post(tg_url(tok, "sendPhoto"), data={"chat_id": cid, "caption": f"📈 {s_ch} ({item.get('side')}) | Entry: {item.get('en_f')} | SL: {item.get('sl_f')} | Wynik: {item.get('status')}"}, files={"photo": ("chart.png", buf_c, "image/png")}, timeout=20)
                    elif cb == "export_all_code":
                        import subprocess; subprocess.Popen(["python3", os.path.expanduser("~/zrzut_wszystkiego.py")]); continue
                        import glob as _gb, subprocess as _sp
                        send_telegram("⏳ <b>Pakuję wszystkie moduły .py do pliku TXT...</b>")
                        try:
                            cname = "caly_kod_projektu.txt"
                            py_files = sorted(_gb.glob("*.py"))
                            cparts = [
                                f"=== PLIK: {_pyf} ===\n" + open(_pyf, encoding="utf-8", errors="ignore").read()
                                for _pyf in py_files
                            ]
                            full_c = "\n\n".join(cparts)
                            with open(cname, "w", encoding="utf-8") as out_f:
                                out_f.write(full_c)
                            dl_path = "/storage/emulated/0/Download/" + cname
                            try:
                                with open(dl_path, "w", encoding="utf-8") as dl_f:
                                    dl_f.write(full_c)
                                _sp.run(["termux-media-scan", dl_path], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                            except Exception:
                                pass
                            with open(cname, "rb") as c_bin:
                                resp_doc = requests.post(
                                    tg_url(tok, "sendDocument"),
                                    data={"chat_id": cid, "caption": f"📜 Pełny kod ({len(py_files)} plików .py, {len(full_c)//1024} KB)"},
                                    files={"document": (cname, c_bin, "text/plain")},
                                    timeout=60,
                                )
                            if not resp_doc.ok:
                                send_telegram(f"⚠️ Telegram odrzucił plik (HTTP {resp_doc.status_code}), ale zapisano go w <code>Pobrane/{cname}</code>.")
                        except Exception as exp_err:
                            err_clean = log_listener_error("TG_EXPORT_CODE_ERR", exp_err)
                            send_telegram(f"⚠️ Błąd eksportu kodu: <code>{err_clean}</code>")
                    elif cb == "send_archive_zip":
                        import subprocess; subprocess.Popen(["python3", os.path.expanduser("~/zrzut_wszystkiego.py")])
                        continue
                        zname = "archiwum_postepu_ai.txt"
                        parts = []
                        for fn in ("raport_24h_dla_ai.txt", "funnel_stats.json", "shadow_rejects.jsonl", "forecast_ledger.json", "evolution_tournament.json", "tuner_state.json", "module_heartbeats.json", "qa_health_history.json", "last_scan_full_xray.json"):
                            if os.path.exists(fn):
                                parts.append(f"=== {fn} ===\n" + open(fn, encoding="utf-8", errors="ignore").read())
                        if os.path.isdir("archive_reports"):
                            for af in sorted(os.listdir("archive_reports"))[-15:]:
                                parts.append(f"=== archive_reports/{af} ===\n" + open(os.path.join("archive_reports", af), encoding="utf-8", errors="ignore").read())
                        full_arch = "\n\n".join(parts)
                        open(zname, "w", encoding="utf-8").write(full_arch)
                        try: open("/storage/emulated/0/Download/" + zname, "w", encoding="utf-8").write(full_arch)
                        except Exception: pass
                        with open(zname, "rb") as zf_bin:
                            requests.post(tg_url(tok, "sendDocument"), data={"chat_id": cid, "caption": "📦 Pelne archiwum postepu w formacie TXT (widoczne w Dodaj plik!)"}, files={"document": zf_bin}, timeout=20)
                    elif cb == "force_r24":
                        r24.check_and_build_24h_report(sys.modules[__name__], force=True)
                    elif cb in ("doc_rep", "account_diag"):
                        requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": sdm.run_account_doctor(), "parse_mode": "HTML", "reply_markup": {"inline_keyboard": [[{"text": "ℹ️ Opis / Legenda", "callback_data": "leg_doc"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}}, timeout=15)
                    elif cb == "csv":
                        try:
                            tbl_txt = render_cfd_history_table()
                            if len(tbl_txt) > 3800:
                                tbl_txt = tbl_txt[:3800] + "\n<i>...(skrócono do limitu TG)...</i>"
                            kb_h = {"inline_keyboard": [[{"text": "🔄 Odśwież", "callback_data": "csv"}, {"text": "ℹ️ Opis / Legenda", "callback_data": "leg_csv"}], [{"text": "🗑️ Wyczyść", "callback_data": "clear_cfd_hist"}, {"text": "⬅ Menu", "callback_data": "back_menu"}]]}
                            requests.post(tg_url(tok, "sendMessage"), json={"chat_id": cid, "text": tbl_txt, "parse_mode": "HTML", "reply_markup": kb_h}, timeout=15)
                        except Exception as e_csv:
                            send_telegram(f"⚠️ Błąd Telemetrii: <code>{e_csv}</code>")
                    elif cb == "_old_csv":
                        lines = open(CSV_FILE).readlines().__getitem__(slice(-5, None)) if os.path.exists(CSV_FILE) else ["Pusto."]
                        send_telegram("<pre>" + "".join(lines) + "</pre>")
        except Exception as err:
            log_listener_error("TG_LISTENER_ERR", err)
            time.sleep(2)



