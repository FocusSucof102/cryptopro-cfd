"""Wtyczka pilnujaca waznosci kart okazji: ostrzega gdy cena odjedzie od Entry, zeby nie gonic rynku."""
import os
import json
import time
import urllib.request

WATCH_FILE = "active_card_watches.json"

def _send_tg_direct(msg):
    """Wysyla zwiezle ostrzezenie o odjechaniu ceny od poziomu karty."""
    if not os.path.exists("tg_config.json"):
        return
    try:
        tc = json.load(open("tg_config.json", encoding="utf-8"))
        tok, cid = tc.get("token", "").strip(), str(tc.get("chat_id", "")).strip()
        if tok and cid:
            u = "https://" + "api.telegram.org/bot" + tok + "/sendMessage"
            data = json.dumps({"chat_id": cid, "text": msg, "parse_mode": "HTML"}).encode("utf-8")
            urllib.request.urlopen(urllib.request.Request(u, data=data, headers={"Content-Type": "application/json"}), timeout=8)
    except Exception:
        pass

def on_scan_hit(sym, td, win_prob, price):
    """Rejestruje wysoka okazje (>=75%) i sprawdza czy wczesniej sledzona karta nie odjechala za daleko."""
    now_t = time.time()
    watches = json.load(open(WATCH_FILE, encoding="utf-8")) if os.path.exists(WATCH_FILE) else {}
    sym_u = str(sym).upper()

    # 1. Sprawdzenie istniejacych obserwacji (waznosc 2h = 7200s)
    for k in list(watches.keys()):
        w = watches[k]
        if now_t - float(w.get("ts", 0)) > 7200:
            del watches[k]
            continue
        if k == sym_u and not w.get("warned_away"):
            ent = float(w.get("entry", 0) or 0)
            w_td = int(w.get("td", 1))
            if ent > 0 and ((w_td == 1 and price > ent * 1.0065) or (w_td == -1 and price < ent * 0.9935)):
                w["warned_away"] = True
                diff_p = round(abs(price - ent) / ent * 100.0, 2)
                _send_tg_direct(
                    f"⚠️ <b>AKTUALIZACJA KARTY ({sym_u}):</b> Cena (<code>{price}</code>) odjechała o <b>{diff_p}%</b> od poziomu wejścia (<code>{ent}</code>).\n"
                    f"🛑 <b>Nie goń ceny z ręki (Market)!</b> Zostaw wyłącznie oczekujące zlecenie <b>LIMIT</b> na retest <code>{ent}</code>."
                )

    # 2. Dodanie nowej okazji Grupy A (>=75%) do 2-godzinnego nadzoru
    if int(win_prob or 0) >= 75 and sym_u not in watches:
        watches[sym_u] = {"ts": now_t, "entry": float(price), "td": int(td), "warned_away": False}

    json.dump(watches, open(WATCH_FILE, "w", encoding="utf-8"), indent=2)

