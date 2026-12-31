"""Zapisuje pelny proces uczenia sie (przyczyna -> mutacja -> wynik) w niezmiennej ksiedze 1000Y."""
import os, json, hashlib
from datetime import datetime, timezone
import crypto_pro as cp

HOME_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TREE_FILE = os.path.join(HOME_DIR, "omnia", "EVOLUTION_TREE_WORM.jsonl")

def record_learning_step(source_mod, hypothesis, old_val, new_val, evidence_r, survived):
    """Dopisuje pojedynczy krok ewolucji inteligencji z hashem rodzica SHA3-512."""
    os.makedirs(os.path.dirname(TREE_FILE), exist_ok=True)
    prev_hash = "ROOT_2026_GENESIS"
    gen = 1
    if os.path.exists(TREE_FILE):
        lines = [ln.strip() for ln in open(TREE_FILE, encoding="utf-8") if ln.strip()]
        if lines:
            last = json.loads(lines[-1])
            prev_hash = last.get("seal_sha3", prev_hash)
            gen = int(last.get("generation", 0)) + 1

    node = {
        "generation": gen,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "parent_sha3": prev_hash,
        "module": source_mod,
        "hypothesis": hypothesis,
        "mutation": {"from": old_val, "to": new_val},
        "evidence_net_r": round(float(evidence_r), 3),
        "verdict": "SURVIVED" if survived else "EXTINCT"
    }
    raw = json.dumps(node, sort_keys=True, ensure_ascii=False).encode("utf-8")
    node["seal_sha3"] = hashlib.sha3_512(raw).hexdigest()
    with open(TREE_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(node, ensure_ascii=False) + "\n")
    return node

def on_paper_close(trade_row, net_r):
    """Rejestruje lekcje z kazdej zamknietej pozycji w drzewie genealogicznym AI."""
    sym = trade_row.get("symbol", "?")
    strat = trade_row.get("strat_tag", "BREAKOUT")
    record_learning_step(
        source_mod="MERCURIUS_PAPER_AI",
        hypothesis=f"Setup {sym} ({trade_row.get('side')}) w strategii {strat}",
        old_val="waga=1.0",
        new_val="waga+0.05" if net_r > 0 else "waga-0.04",
        evidence_r=net_r,
        survived=(net_r > 0)
    )

def on_tg_command(cmd, args, cid, tok):
    """Wyswietla statystyki drzewa ewolucji inteligencji pod komenda /genealogia."""
    if cmd == "/genealogia":
        if not os.path.exists(TREE_FILE):
            record_learning_step("SYSTEM_CORE", "Inicjalizacja drzewa genealogicznego inteligencji", "v1.0", "v2.0", 0.0, True)
        rows = [json.loads(ln) for ln in open(TREE_FILE, encoding="utf-8") if ln.strip()]
        surv = sum(1 for r in rows if r.get("verdict") == "SURVIVED")
        last = rows[-1]
        cp.send_telegram(
            f"🌳 <b>DRZEWO GENEALOGICZNE INTELIGENCJI (1000Y)</b>\n"
            f"• Pokolenie (węzły WORM): <b>#{len(rows)}</b> (Przetrwało: <b>{surv}</b> | Wyeliminowano: <b>{len(rows)-surv}</b>)\n"
            f"• Ostatnia lekcja: <i>{last.get('hypothesis')}</i> → <b>{last.get('verdict')}</b>\n"
            f"• Pieczęć SHA3-512: <code>{last.get('seal_sha3','')[:24]}...</code>"
        )
        return True
    return False
