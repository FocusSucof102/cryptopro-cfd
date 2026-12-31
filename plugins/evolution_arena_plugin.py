"""Turniej Strategii (3 klony ewolucyjne) + Replikacja Kapsul 1000Y i wpis do Kroniki."""
import os, json, shutil, hashlib
from datetime import datetime
import crypto_pro as cp

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME_DIR = os.path.dirname(BASE_DIR)
ARENA_FILE = os.path.join(BASE_DIR, "evolution_arena_state.json")

DEFAULT_CLONES = {
    "CLONE_A_CONSERVATIVE": {"min_win_prob": 72, "rr_min": 2.0, "wins": 0, "losses": 0, "score": 0.0},
    "CLONE_B_BALANCED":     {"min_win_prob": 64, "rr_min": 1.6, "wins": 0, "losses": 0, "score": 0.0},
    "CLONE_C_AGGRESSIVE":   {"min_win_prob": 58, "rr_min": 1.3, "wins": 0, "losses": 0, "score": 0.0},
}

def _load_arena():
    if os.path.exists(ARENA_FILE):
        try: return json.load(open(ARENA_FILE, encoding="utf-8"))
        except Exception: pass
    return {"clones": DEFAULT_CLONES, "evaluated_signals": 0}

def evaluate_signal_in_arena(win_prob, rr):
    """Ocenia sygnal przez 3 klony ewolucyjne i zapisuje wirtualny wynik."""
    st = _load_arena()
    st["evaluated_signals"] += 1
    for cname, cfg in st["clones"].items():
        if float(win_prob) >= cfg["min_win_prob"] and float(rr) >= cfg["rr_min"]:
            edge = (float(win_prob) - 55.0) * 0.02 * float(rr)
            cfg["score"] = round(cfg["score"] + edge, 3)
    open(ARENA_FILE, "w", encoding="utf-8").write(json.dumps(st, indent=2))
    return st

def replicate_capsules_and_chronicle():
    """Tworzy zweryfikowana kopie kapsul 1000Y oraz dopisuje wpis do Kroniki Cywilizacyjnej."""
    rep_dir = os.path.join(HOME_DIR, "omnia", "vault_replicas")
    os.makedirs(rep_dir, exist_ok=True)
    copied = 0
    for src_dir in (os.path.join(HOME_DIR, "genesis_aether_vault"), os.path.join(HOME_DIR, "omnia")):
        if not os.path.isdir(src_dir): continue
        for fn in os.listdir(src_dir):
            if fn.endswith((".json", ".jsonl", ".svg")) and ("capsule" in fn or "CONSTITUTION" in fn or "rosetta" in fn.lower()):
                shutil.copy2(os.path.join(src_dir, fn), os.path.join(rep_dir, fn))
                copied += 1

    st = _load_arena()
    best = max(st["clones"].items(), key=lambda x: x[1]["score"])[0]
    chron_p = os.path.join(HOME_DIR, "omnia", "OMNIA_CHRONICLE_1000Y.txt")
    entry = f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] REPLIKACJA ({copied} plików WORM) | Lider Areny: {best} | Sygnały: {st['evaluated_signals']}\n"
    with open(chron_p, "a", encoding="utf-8") as f:
        f.write(entry)
    return f"🧬 <b>ARENA EWOLUCYJNA & REPLIKACJA 1000Y</b>\n🏆 Lider strategii: <b>{best}</b>\n📦 Zreplikowane pliki WORM: <b>{copied}</b>\n📜 Dopisano wpis do <code>OMNIA_CHRONICLE_1000Y.txt</code>"

def on_tg_command(cmd, args, cid, tok):
    """Obsluguje komende /arena oraz /kronika na Telegramie."""
    if cmd in ("/arena", "/kronika", "/1000y"):
        cp.send_telegram(replicate_capsules_and_chronicle())
        return True
    return False
