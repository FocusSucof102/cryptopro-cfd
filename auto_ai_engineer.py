import ast
import deep_ecosystem_auditor as dea
#!/usr/bin/env python3
"""Autonomiczny Zewnetrzny Inzynier AI: pelny audyt 3 projektow, naprawy Gemini, auto-pull GitHub oraz szczegolowe raporty."""
import os
import sys
import json
import time
import glob
import subprocess
from datetime import datetime

import ai_evolution_agent as aea
import auto_repair_mod as arm
import safe_deploy as sdep
import hook_bus_mod as hbus

LOG_ENG = "ai_engineer_journal.log"

def _log(msg):
    """Zapisuje szczegolowy wpis z pracy autonomicznego Inzyniera AI."""
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_ENG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def _pull_github_updates():
    """Pobiera nowe zatwierdzone zmiany z GitHuba i przeladowuje wtyczki."""
    try:
        subprocess.run(["git", "fetch", "origin", "main"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        behind = subprocess.check_output(["git", "rev-list", "HEAD..origin/main", "--count"], text=True).strip()
        if behind.isdigit() and int(behind) > 0:
            subprocess.run(["git", "pull", "--rebase", "origin", "main"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            hbus.reload_plugins()
            _log(f"☁️ AUTO-PULL GITHUB: pobrano {behind} nowych commitów i przeładowano wtyczki.")
    except Exception:
        pass

def _collect_diagnostics():
    """Sprawdza testy jednostkowe, QA 5.0 oraz strażników GENESIS i VIATOR."""
    issues = []
    t_res = subprocess.run([sys.executable, "tests/test_core_invariants.py"], capture_output=True, text=True)
    if t_res.returncode != 0:
        issues.append(("UNIT_TEST_FAIL", "tests/test_core_invariants.py", t_res.stderr[-700:] or t_res.stdout[-700:]))

    q_res = subprocess.run([sys.executable, "smart_verify.py"], capture_output=True, text=True)
    if q_res.returncode != 0:
        issues.append(("QA_VERIFY_FAIL", "smart_verify.py", q_res.stdout[-700:] or q_res.stderr[-700:]))

    for label, sh_p in (("GENESIS", os.path.expanduser("~/genesis_aether_vault/project_shield.py")), ("VIATOR", os.path.expanduser("~/loty_pro/project_shield.py")), ("ANON_SENTINEL", os.path.expanduser("~/anon_sentinel/guards/shield.py"))):
        if os.path.exists(sh_p):
            r_ex = subprocess.run([sys.executable, sh_p], capture_output=True, text=True)
            if r_ex.returncode != 0:
                issues.append((f"{label}_SHIELD_FAIL", sh_p, r_ex.stderr[-700:] or r_ex.stdout[-700:]))

    tm_res = subprocess.run(["tmux", "capture-pane", "-pt", "cryptopro"], capture_output=True, text=True)
    if tm_res.returncode == 0 and "Traceback (most recent call last):" in tm_res.stdout:
        tb = tm_res.stdout.split("Traceback (most recent call last):")[-1][-700:]
        issues.append(("RUNTIME_TRACEBACK", "tmux:cryptopro", tb))
    for _t, _s, _d in dea.run_deep_audit():
        issues.append((_t, _s, _d))
    return issues

_CB_HISTORY = {}

def check_circuit_breaker(issues):
    """Blokuje zapetlone restarty (3x w 10 min) i uruchamia audyt AST na katalogu uslugi."""
    now = time.time()
    filtered, alerts = [], []
    dirs = {"GENESIS": os.path.expanduser("~/genesis_aether_vault"), "VIATOR": os.path.expanduser("~/loty_pro"), "MERCURIUS": os.path.expanduser("~/cryptopro-cfd")}
    for itype, isrc, idet in issues:
        key = f"{itype}:{isrc}"
        hist = [t for t in _CB_HISTORY.get(key, []) if now - t < 600]
        hist.append(now)
        _CB_HISTORY[key] = hist
        if len(hist) >= 3:
            ast_err = "brak bledow AST"
            for tag, pdir in dirs.items():
                if (tag in itype or tag.lower() in isrc.lower()) and os.path.isdir(pdir):
                    for fn in sorted(os.listdir(pdir)):
                        if fn.endswith(".py"):
                            try:
                                ast.parse(open(os.path.join(pdir, fn), encoding="utf-8", errors="ignore").read())
                            except SyntaxError as se:
                                ast_err = f"SyntaxError w {fn}:{se.lineno} ({se.msg})"
                                break
            alerts.append(f"CIRCUIT BREAKER [{key}] ({len(hist)}x w 10m) -> wstrzymano restart | {ast_err}")
        else:
            filtered.append((itype, isrc, idet))
    return filtered, alerts

def _attempt_ai_code_fix(issue_type, source_hint, detail):
    """Wykonuje auto-naprawe lokalna lub przez Gemini API i rejestruje szczegoly."""
    repairs = arm.run_self_healing_repair()
    if repairs:
        desc = "; ".join(str(x) for x in repairs)
        _log(f"🛠️ AUTO-REPAIR LOKALNY [{issue_type}]: {desc}")
        return f"Lokalny Auto-Repair: {desc}"
    if not aea.API_KEY:
        _log(f"⚠️ Brak GEMINI_API_KEY dla [{issue_type}] w {source_hint}")
        return f"Wymaga ręcznej uwagi w {source_hint} (brak klucza API)"

    target_py = next((fn for fn in sorted(os.listdir(".")) if fn.endswith(".py") and fn in detail), None)
    if not target_py or not os.path.exists(target_py):
        return f"Zdiagnozowano {issue_type} w {source_hint}"

    src = open(target_py, encoding="utf-8").read()
    prompt = (
        f"Jesteś starszym inżynierem Pythona. Wykryto błąd ({issue_type}) w `{target_py}`:\n{detail}\n\n"
        f"Zwróć WYŁĄCZNIE JSON: {{\"old_text\": \"dokladny fragment\", \"new_text\": \"poprawiony kod\", \"why\": \"szczegolowy opis przyczyny i naprawy\"}}.\n"
        f"KOD `{target_py}`:\n{src[:12000]}"
    )
    raw_resp, mdl = aea.query_gemini_with_fallback(prompt)
    try:
        patch = json.loads(raw_resp[raw_resp.index("{"):raw_resp.rindex("}") + 1])
        old_t, new_t = patch.get("old_text", ""), patch.get("new_text", "")
        why_t = patch.get("why", issue_type)
        if old_t and new_t and src.count(old_t) == 1:
            tmp_f = target_py + ".ai_eng.tmp"
            open(tmp_f, "w", encoding="utf-8").write(src.replace(old_t, new_t, 1))
            if sdep.deploy_file(target_py, tmp_f, note=f"Auto-Fix ({mdl}): {why_t}"):
                _log(f"🤖🛠️ GEMINI AUTO-FIX [{target_py}] ({mdl}): {why_t}")
                return f"Naprawiono `{target_py}` przez {mdl}: {why_t}"
    except Exception as exc:
        _log(f"Błąd parsowania poprawki Gemini: {exc}")
    return f"Nieudana próba automatycznej łaty dla {target_py}"

def build_detailed_engineer_report(actions_taken, final_issues):
    """Tworzy pelny, czytelny raport techniczny z audytu calego ekosystemu dla uzytkownika."""
    m_py = len(glob.glob("*.py")) + len(glob.glob("plugins/*.py"))
    g_py = len(glob.glob(os.path.expanduser("~/genesis_aether_vault/*.py"))) + len(glob.glob(os.path.expanduser("~/genesis_aether_vault/plugins/*.py")))
    v_py = len(glob.glob(os.path.expanduser("~/loty_pro/*.py"))) + len(glob.glob(os.path.expanduser("~/loty_pro/src/*.py")))
    plugs = [os.path.basename(p)[:-3] for p in sorted(glob.glob("plugins/*.py")) if not os.path.basename(p).startswith("_")]

    recent_fixes = []
    if os.path.exists(LOG_ENG):
        for ln in open(LOG_ENG, encoding="utf-8", errors="ignore").read().splitlines()[-40:]:
            if "AUTO-REPAIR" in ln or "AUTO-FIX" in ln or "AUTO-PULL" in ln:
                recent_fixes.append("• " + ln)

    act_txt = "\n".join(f"• {a}" for a in actions_taken) if actions_taken else "• Brak usterek wymagających interwencji w tym cyklu."
    hist_txt = "\n".join(recent_fixes[-5:]) if recent_fixes else "• Brak wcześniejszych awarii — system stabilny."
    err_txt = "\n".join(f"🚨 <b>{t}</b> ({s}): <code>{d[:180]}</code>" for t, s, d in final_issues) if final_issues else "✅ <b>0 błędów</b> (Unit-Testy Offline + AST Scope-Guard + SecOps + Runtime tmux PASS)"

    return (
        f"🤖📋 <b>SZCZEGÓŁOWY RAPORT INŻYNIERA AI</b> ({datetime.now().strftime('%H:%M:%S')})\n\n"
        f"<b>1. Zakres audytu (3 niezależne projekty):</b>\n"
        f"• ₿ <b>MERCURIUS:</b> {m_py} plików .py | Wtyczki ({len(plugs)}): <code>{', '.join(plugs)}</code>\n"
        f"• ⚛ <b>GENESIS:</b> {g_py} plików .py | Radar makro i regionów\n"
        f"• ✈️ <b>VIATOR:</b> {v_py} plików .py | Skaner podróży WRO/PL\n\n"
        f"<b>2. Wynik aktualnej kontroli:</b>\n{err_txt}\n\n"
        f"<b>3. Działania podjęte w tym cyklu:</b>\n{act_txt}\n\n"
        f"<b>4. Ostatnie naprawy i aktualizacje w dzienniku:</b>\n<code>{hist_txt}</code>"
    )



def export_unified_ecosystem_bundle(report_txt):
    """Sklada jeden zbiorczy plik EKOSYSTEM_DLA_AI.txt (Raport + Bazy Nauki + Kody 3 projektow) i wysyla na Telegram."""
    import re, requests
    home = os.path.expanduser("~")
    parts = [
        "======================================================================",
        "=== KOMPLETNY ZRZUT EKOSYSTEMU DLA AI (MERCURIUS + GENESIS + VIATOR) ===",
        f"=== Wygenerowano: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===",
        "======================================================================",
        re.sub(r"<[^>]+>", "", report_txt)
    ]
    # 1. Kluczowe bazy wiedzy i telemetria (bez sekretow)
    data_files = [
        "paper_trading_learning_log.txt", "hypothesis_evolution.json", "brier_calibration_state.json",
        "PROJECT_MASTER.md", "CHANGELOG.md", "ECOSYSTEM_ROADMAP.md", "ECOSYSTEM_ROLES.md", "ARCHITECTURE_BLUEPRINT.md", os.path.join(home, "omnia", "ECOSYSTEM_TEMPLATE.md"), os.path.join(home, "loty_pro", "AI_CONTEXT.md"), os.path.join(home, "loty_pro", "HANDOFF_ZMIANA.md"), os.path.join(home, "loty_pro", "PROJECT_STATE.md"), os.path.join(home, "loty_pro", "HEALTH_REPORT.md"), os.path.join(home, "genesis_aether_vault", "AEGIS_SHIELD_BLUEPRINT.md"), os.path.join(home, "genesis_aether_vault", "DATA_DICTIONARY.md"), os.path.join(home, "genesis_aether_vault", "DISASTER_RECOVERY.md"), "learned_ai_rules.json", "ai_engineer_journal.log",
        os.path.join(home, ".ecosystem", "market_signals_bridge.json"),
        os.path.join(home, ".ecosystem", "causal_memory.json"),
        os.path.join(home, ".ecosystem", "region_safety_bridge.json")
    ]
    for df in data_files:
        if os.path.exists(df) and os.path.getsize(df) > 0:
            raw_d = open(df, encoding="utf-8", errors="ignore").read()[-18000:]
            parts.append(f"==> DANE: {os.path.basename(df)} <==\n{raw_d}")

    # 2. Kody zrodlowe wszystkich 3 projektow
    proj_dirs = [
        ("MERCURIUS", os.path.join(home, "cryptopro-cfd")),
        ("GENESIS", os.path.join(home, "genesis_aether_vault")),
        ("VIATOR", os.path.join(home, "loty_pro")),
    ]
    file_cnt = 0
    for pname, pdir in proj_dirs:
        if not os.path.isdir(pdir):
            continue
        for fp in sorted(glob.glob(os.path.join(pdir, "**", "*.py"), recursive=True)):
            if "__pycache__" in fp or ".bak" in fp or "archive" in fp:
                continue
            rel = os.path.relpath(fp, home)
            if any(k in rel.lower() for k in ("config", "token", "secret")):
                continue
            try:
                src = open(fp, encoding="utf-8", errors="ignore").read()
                src = re.sub(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b", "[REDACTED_TG_TOKEN]", src)
                src = re.sub(r"\bghp_[A-Za-z0-9]{36}\b", "[REDACTED_GH_TOKEN]", src)
                parts.append(f"==> [{pname}] {rel} <==\n{src}")
                file_cnt += 1
            except Exception:
                pass

    full_txt = "\n\n".join(parts)
    os.makedirs(os.path.join(home, "omnia"), exist_ok=True); out_local = os.path.join(home, "omnia", "EKOSYSTEM_DLA_AI.txt")
    open(out_local, "w", encoding="utf-8").write(full_txt)
    for dl_d in (os.path.join(home, "storage", "downloads"), "/storage/emulated/0/Download"):
        try:
            if os.path.isdir(dl_d):
                dst_p = os.path.join(dl_d, "EKOSYSTEM_DLA_AI.txt")
                tmp_p = dst_p + ".tmp"
                with open(tmp_p, "w", encoding="utf-8") as df:
                    df.write(full_txt)
                os.replace(tmp_p, dst_p)
                subprocess.run(["termux-media-scan", dst_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    if os.path.exists("tg_config.json"):
        try:
            tc = json.load(open("tg_config.json", encoding="utf-8"))
            u = "https://" + "api.telegram.org/bot" + tc["token"].strip() + "/sendDocument"
            with open(out_local, "rb") as fb:
                requests.post(u, data={"chat_id": tc["chat_id"], "caption": f"📦 EKOSYSTEM_DLA_AI.txt ({file_cnt} plików kodu + bazy + raport, {len(full_txt)//1024} KB)"}, files={"document": ("EKOSYSTEM_DLA_AI.txt", fb, "text/plain")}, timeout=30)
        except Exception:
            pass



def auto_heal_infrastructure(issues):
    """Samodzielnie wskrzesza padniete porty tmux, naprawia most JSON i rotuje duze logi."""
    healed = []
    home = os.path.expanduser("~")
    port_cmds = {
        "MERCURIUS": ("cryptopro", f"cd {home}/cryptopro-cfd && python3 crypto_pro.py"),
        "GENESIS": ("genesis_gui", f"cd {home}/genesis_aether_vault && python3 dashboard.py"),
        "VIATOR": ("viator", f"cd {home}/loty_pro && python3 src/web_app.py"),
    }
    for itype, isrc, idet in issues:
        if itype in ("PORT_DOWN", "HTTP_FAIL") and isrc in port_cmds:
            sess, cmd_str = port_cmds[isrc]
            subprocess.run(f"tmux kill-session -t {sess} 2>/dev/null; tmux new-session -d -s {sess} '{cmd_str}'", shell=True)
            _log(f"🚑 AUTO-HEAL PORT: Zrestartowano usługę {isrc} (sesja tmux: {sess})")
            healed.append(f"Zrestartowano padnięty port/usługę {isrc} ({sess})")
        elif itype == "BRIDGE_CONTRACT_DRIFT":
            br_p = os.path.join(home, ".ecosystem", "market_signals_bridge.json")
            if os.path.exists(br_p):
                bd = json.load(open(br_p, encoding="utf-8"))
                rm = float(bd.get("risk_multiplier", 1.0))
                bd["trading_directive"] = {"action": "ALLOW" if rm >= 1.0 else "SCALE_RISK", "risk_multiplier": rm, "min_prob_boost": 0, "reason": "Auto-normalized by AI Engineer"}
                json.dump(bd, open(br_p, "w", encoding="utf-8"), indent=2)
                healed.append("Znormalizowano kontrakt mostu GENESIS <-> MERCURIUS")
    # Rotacja duzych logow > 5 MB
    for lf in ("ai_engineer_journal.log", "bot_bg.log", "paper_trading_learning_log.txt"):
        if os.path.exists(lf) and os.path.getsize(lf) > 5 * 1024 * 1024:
            lines = open(lf, encoding="utf-8", errors="ignore").readlines()[-2000:]
            open(lf, "w", encoding="utf-8").writelines(lines)
            healed.append(f"Przycięto duży plik logu: {lf}")
    return healed

def run_engineer_loop(once=False):
    """Glowna petla autonomicznego Inzyniera AI."""
    _log("🚀 Rozpoczęto pełny przegląd inżynieryjny 3 projektów.")
    tick = 0
    while True:
        _pull_github_updates()
        actions_taken, final_issues = [], []
        if tick % 6 == 0:
            export_unified_ecosystem_bundle("📦 Szybki zrzut plików ekosystemu przed startem audytu i skanu...")
            for attempt in range(1, 5):
                issues = _collect_diagnostics()
                if not issues:
                    _log(f"✅ AUDYT ZAKOŃCZONY (próba {attempt}): 0 błędów w 3 projektach.")
                    final_issues = []
                    break
                itype, isrc, idet = issues[0]
                _log(f"⚠️ Wykryto [{itype}] w {isrc} (próba {attempt}/4)...")
                clean_issues, cb_alerts = check_circuit_breaker(issues)
                infra_h = auto_heal_infrastructure(clean_issues) + cb_alerts
                res_msg = ('; '.join(infra_h)) if infra_h else _attempt_ai_code_fix(itype, isrc, idet)
                actions_taken.append(res_msg)
                final_issues = issues
                time.sleep(2)
            if once or actions_taken or final_issues:
                _rep_full = build_detailed_engineer_report(actions_taken, final_issues)
                aea.send_tg(_rep_full)
                try:
                    import ecosystem_sqlite_bus as esb
                    esb.publish_event("MERCURIUS", "ENGINEER_CYCLE", {"actions": len(actions_taken), "issues": len(final_issues)})
                except Exception:
                    pass
                pass
        if once:
            break
        tick += 1
        time.sleep(300)

if __name__ == "__main__":
    run_engineer_loop(once=("--once" in sys.argv))


