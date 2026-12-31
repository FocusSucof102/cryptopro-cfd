"""Wtyczka /test_przyciski i /mapa: idealnie rowna tabela S26 Ultra + animowany zrzut."""
import os, re, glob, json, html, time, subprocess, requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME_DIR = os.path.dirname(BASE_DIR)

def _clean_lbl(raw_lbl, cb_k):
    """Tworzy czytelna etykiete przycisku bez emoji i smieci z f-stringow."""
    s = re.sub(r"\{[^}]+\}", "", raw_lbl).replace("\\n", " ").replace("\n", " ")
    s = re.sub(r"<[^>]+>|\([^)]*\)", "", s)
    s = re.sub(r"[^A-Za-z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ\s\-/%+:.]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if s in ("", "%"):
        m = {"bt_stop": "Postęp CFD %", "chtgl_": "Przełącz warstwę", "ch_": "Wykres interwał", "cpv_": "Kopiuj poziom", "rmp_": "Zamknij pozycję"}
        s = next((v for k, v in m.items() if cb_k.startswith(k)), f"Akcja ({cb_k[:10]})")
    return s[:16]

def _scan_project(src_files, h_files):
    """Skanuje przyciski i handlery (cb, cd, act) dla jednego projektu."""
    buttons = {}
    for fp in src_files:
        if not os.path.exists(fp): continue
        code = open(fp, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r'"text"\s*:\s*f?"([^"]+)"[^}]*"callback_data"\s*:\s*f?"([^"]+)"', code):
            pref = re.split(r"\{", m.group(2))[0]
            if pref: buttons[pref] = _clean_lbl(m.group(1), pref)

    exact, prefixes = set(), set()
    for hfp in h_files:
        if not os.path.exists(hfp) or os.path.basename(hfp).startswith("_"): continue
        psrc = open(hfp, encoding="utf-8", errors="ignore").read()
        exact.update(re.findall(r'(?:cb|cd|act)\s*==\s*"([^"]+)"', psrc))
        for tup in re.findall(r'(?:cb|cd|act)\s+in\s*\(([^)]+)\)', psrc):
            exact.update(re.findall(r'"([^"]+)"', tup))
        prefixes.update(re.findall(r'(?:cb|cd|act)\.startswith\(\s*"([^"]+)"', psrc))

    rows, ok_c, err_c = [], 0, 0
    for cb_k, lbl in sorted(buttons.items(), key=lambda x: x[1].lower()):
        ok = cb_k in exact or any(cb_k.startswith(p) or p.startswith(cb_k) for p in prefixes)
        if ok: ok_c += 1
        else: err_c += 1
        st = "OK " if ok else "ERR"
        rows.append((ok, f"|{st}|{lbl:<16}|{cb_k[:9]:<9}|"))
    rows.sort(key=lambda x: (x[0], x[1].lower()))
    return ok_c, err_c, [r[1] for r in rows]

def run_button_audit(progress_cb=None):
    """Buduje idealnie rowna tabele ASCII pod ekran Samsung S26 Ultra dla 4 programow."""
    targets = [
        ("₿ MERCURIUS (CFD)", [os.path.join(BASE_DIR, "crypto_pro.py"), os.path.join(BASE_DIR, "tg_bot_ui_mod.py")], [os.path.join(BASE_DIR, "tg_bot_ui_mod.py")] + glob.glob(os.path.join(BASE_DIR, "plugins", "*.py"))),
        ("⚛ AETHER OS (:5095)", glob.glob(os.path.join(HOME_DIR, "aether_os", "*.py")), glob.glob(os.path.join(HOME_DIR, "aether_os", "*.py"))),
        ("🛡️ ANON SENTINEL", [os.path.join(HOME_DIR, "anon_sentinel", "plugins", "tg_sentinel_bot.py")], [os.path.join(HOME_DIR, "anon_sentinel", "plugins", "tg_sentinel_bot.py")]),
        ("🚨 OMNIA WATCHDOG", [os.path.join(HOME_DIR, "omnia", "watchdog_alert_bot.py")], [os.path.join(HOME_DIR, "omnia", "watchdog_alert_bot.py")]),
    ]
    tot_ok, tot_err, sections = 0, 0, []
    top_b = "+---+----------------+---------+"
    hdr_b = "|ST |PRZYCISK        |KOD      |"
    mid_b = "+---+----------------+---------+"
    bot_b = "+---+----------------+---------+"
    for idx, (pname, sfiles, hfiles) in enumerate(targets, 1):
        if callable(progress_cb): progress_cb(int((idx / len(targets)) * 100), pname)
        ok_c, err_c, r_lines = _scan_project(sfiles, hfiles)
        tot_ok += ok_c; tot_err += err_c
        if r_lines:
            tbl = "\n".join([top_b, hdr_b, mid_b] + r_lines + [bot_b])
            sections.append(f"<b>{pname}</b> (✅ {ok_c} | ❌ {err_c})\n<pre>{html.escape(tbl)}</pre>")
    return f"🩺 <b>AUDYT PRZYCISKÓW EKOSYSTEMU</b>\nŁącznie: <b>{tot_ok + tot_err}</b> | ✅ OK: <b>{tot_ok}</b> | ❌ Błędy: <b>{tot_err}</b>\n\n" + "\n\n".join(sections)

def run_ecosystem_map():
    """Generuje mape AST 4 projektow na Telegrama."""
    projs = [("MERCURIUS", os.path.join(HOME_DIR, "cryptopro-cfd")), ("GENESIS", os.path.join(HOME_DIR, "genesis_aether_vault")), ("VIATOR", os.path.join(HOME_DIR, "loty_pro")), ("SENTINEL", os.path.join(HOME_DIR, "anon_sentinel"))]
    out = ["🗺️ <b>MAPA ARCHITEKTURY EKOSYSTEMU (AST)</b>\n"]
    for name, path in projs:
        if not os.path.isdir(path): continue
        py_files = [f for f in sorted(os.listdir(path)) if f.endswith(".py") and not f.endswith(".bak")]
        out.append(f"🔹 <b>{name}</b> ({len(py_files)} modułów)\n<code>" + html.escape(", ".join(py_files[:8])) + ("..." if len(py_files) > 8 else "") + "</code>\n")
    return "\n".join(out)

def _tg_post(tok, method, payload):
    """Wysyla zadanie do API Telegrama."""
    return requests.post("https://" + "api.telegram.org/bot" + str(tok).strip() + "/" + method, json=payload, timeout=15)

def _send_chunked_html(cid, tok, full_html):
    """Dzieli raport na bezpieczne wiadomosci <3600 znakow."""
    buf = ""
    for b in full_html.split("\n\n"):
        if len(buf) + len(b) + 2 > 3600 and buf:
            _tg_post(tok, "sendMessage", {"chat_id": str(cid).strip(), "text": buf, "parse_mode": "HTML"})
            buf = b
        else:
            buf = (buf + "\n\n" + b).strip()
    if buf:
        _tg_post(tok, "sendMessage", {"chat_id": str(cid).strip(), "text": buf, "parse_mode": "HTML"})

def _run_with_progress_bar(cid, tok):
    """Wyswietla animowany pasek postepu jak w innych skanerach."""
    res = _tg_post(tok, "sendMessage", {"chat_id": str(cid).strip(), "text": "🩺 <b>Audyt przycisków ekosystemu...</b>\n<code>[██░░░░░░░░] 20%</code> Inicjalizacja AST...", "parse_mode": "HTML"}).json()
    mid = res.get("result", {}).get("message_id")
    def _on_prog(pct, pname):
        if mid:
            bars = "█" * (pct // 10) + "░" * (10 - pct // 10)
            try: _tg_post(tok, "editMessageText", {"chat_id": str(cid).strip(), "message_id": mid, "text": f"🩺 <b>Audyt przycisków ekosystemu...</b>\n<code>[{bars}] {pct}%</code> Skanuję: <b>{html.escape(pname)}</b>", "parse_mode": "HTML"})
            except Exception: pass
        time.sleep(0.35)
    report = run_button_audit(progress_cb=_on_prog)
    if mid:
        try: _tg_post(tok, "editMessageText", {"chat_id": str(cid).strip(), "message_id": mid, "text": "✅ <b>Audyt przycisków zakończony!</b>\n<code>[██████████] 100%</code>", "parse_mode": "HTML"})
        except Exception: pass
    _send_chunked_html(cid, tok, report)

def handle_callback_safe(callback_obj, tok_fallback="", mode="buttons"):
    """Obsluguje klikniecie przycisku audytu lub mapy."""
    cfg = json.load(open(os.path.join(BASE_DIR, "tg_config.json"), encoding="utf-8"))
    tok = str(tok_fallback or cfg.get("token") or "").strip()
    cid = str((callback_obj or {}).get("message", {}).get("chat", {}).get("id") or cfg.get("chat_id") or "").strip()
    if tok and cid:
        _send_chunked_html(cid, tok, run_ecosystem_map()) if mode == "map" else _run_with_progress_bar(cid, tok)

def on_tg_command(cmd, args, cid, tok):
    """Obsluguje /test_przyciski, /przyciski oraz /mapa."""
    if cmd in ("/test_przyciski", "/przyciski"): _run_with_progress_bar(cid, tok); return True
    if cmd == "/mapa": _send_chunked_html(cid, tok, run_ecosystem_map()); return True
    return False
