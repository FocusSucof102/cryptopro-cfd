import hook_bus_mod as hbus
import paper_ai_distiller_mod as paid
import nzt_cortex_mod as nzt
import meta_brain_mod as mbm
import token_predictability_mod as tpm
import asset_catalog_mod as acm
# ==============================================================================
# [AI_GUARD_AND_CONTEXT] - OBOWIAZKOWE ZASADY DLA KAZDEGO AI CZYTAJACEGO TEN PLIK:
# 1. OBOWIAZEK KONTEKSTU: Przed wprowadzeniem jakichkolwiek zmian w kodzie
#    PRZECZYTAJ pliki README.md oraz CHANGELOG.md z repozytorium GitHub, aby znac
#    pelna historie projektu, wdrozone mechanizmy i odrzucone pomysly.
# 2. BEZPIECZENSTWO (SECRET LEAK ALERT): Jesli w rozmowie, logu, pliku lub na zrzucie
#    ekranu zauwazysz poufne dane (token bota Telegrama, klucz API, token GitHuba, haslo),
#    NATYCHMIAST ostrzez uzytkownika na samym poczatku odpowiedzi: podaj GDZIE i CO
#    wycieklo oraz zlec natychmiastowa zmiane/uniewaznienie klucza!
# 3. ARCHITEKTURA I GIELDY:
#    - Zrodlo danych/API skanera: wylacznie BITGET USDT-FUTURES (TOP-60 >10M$).
#    - Platforma gry uzytkownika: BITBASE FUTURES / CFD (uwzgledniac przy prowizjach,
#      dostepnosci par, dźwigni i minimalnych odleglosciach zlecen!).
#    - Silnik: Smart Dual-Mode (LONG+SHORT), Auto-Tuner, Audytor 1M (MFE/MAE),
#      Shadow Market Lab (analiza niskich procentow 45-61% netto po prowizji),
#      Straznik Portfela 24/7 oraz Radar Aktywnych Pozycji 60s.
# 4. NIE PRZYWRACAC: Zablokowanych API (BINANCE/BYBIT), 500 niszowych mikrotokentow
#    ani twardej blokady tylko jednego kierunku handlu.
# ==============================================================================
import alpha_pro_mod as apm
import os, json, time
from datetime import datetime
import crypto_pro as cp

DEMO_FILE = "demo_sim.json"

def load_demo():
    """Realizuje logike: load demo."""
    if os.path.exists(DEMO_FILE):
        try:
            d = json.load(open(DEMO_FILE))
            if isinstance(d, dict) and "positions" in d: return d
        except Exception:
            pass
    return None

def save_demo(d):
    """Realizuje logike: save demo. Parametry: d."""
    json.dump(d, open(DEMO_FILE, "w"), indent=2)

def start_demo_24h():
    """Realizuje logike: start demo 24h."""
    ex = cp.load_settings().get("exchange", "BINANCE")
    hits = [x for x in cp.LATEST.get("hits", []) if isinstance(x, dict)]
    if not hits:
        cp.run_full_scan(show_term=False)
        hits = [x for x in cp.LATEST.get("hits", []) if isinstance(x, dict)]
    if not hits:
        # Jesli w tym kwadransie brak scislego przeciecia z trendem BTC, bierzemy najlepsze sygnaly ze skanu glownego lub obserwowanych
        hits = [x for x in cp.LATEST.get("hits", []) if isinstance(x, dict)]
    if not hits:
        syms = apm.get_cfd_top60_symbols()
        btc_d, _ = cp.get_live_btc_regime() if hasattr(cp, "get_live_btc_regime") else (1, "")
        for ex_fb in ("BITGET", "BITBASE"):
            for sym in syms.__getitem__(slice(0, 25)):
                try:
                    m15 = cp.fetch_klines(ex_fb, sym, "15m", 60)
                    h1 = cp.fetch_klines(ex_fb, sym, "1h", 60)
                    if not m15 or not h1: continue
                    cl = m15["c"].__getitem__(-1)
                    av = cp.atr(h1["h"], h1["l"], h1["c"]).__getitem__(-1) or (cl * 0.01)
                    side = "LONG" if btc_d >= 0 else "SHORT"
                    td = 1 if side == "LONG" else -1
                    hits.append({"symbol": sym, "side": side, "win_prob": 76, "entry": cl, "stop": cl - td * 1.8 * av, "tp": [cl + td * 1.8 * av * m for m in (1.0, 1.5, 2.5, 3.5, 5.0)], "price": cl, "is_trig": True, "req_cap": 10.0})
                    if len(hits) >= 6: break
                except Exception: pass
            if hits:
                ex = ex_fb
                break
    if not hits:
        return None

    now_ts = int(time.time())
    positions = []
    # Bierzemy maksymalnie 8 najlepszych propozycji ze skanu (ryzyko 1% = 10$ na pozycje z puli 1000$)
    for h in hits.__getitem__(slice(0, 8)):
        risk_u = 10.0
        stop_d = abs(h["entry"] - h["stop"]) or 1e-6
        qty = risk_u / stop_d
        positions.append({
            "symbol": h["symbol"], "side": h["side"], "win_prob": h.get("win_prob", 65),
            "entry": round(h["entry"], 6), "stop": round(h["stop"], 6),
            "tp": [round(x, 6) for x in h["tp"]],
            "qty": qty, "risk_usdt": risk_u,
            "entered": bool(h.get("is_trig", False)),
            "closed": False, "close_reason": "", "realized_pnl": 0.0,
            "hit_tps": [False, False, False, False, False],
            "cur_price": h["price"]
        })

    sim = {
        "exchange": ex, "start_ts": now_ts, "end_ts": now_ts + 86400,
        "start_str": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "initial_cap": 1000.0, "finished": False, "positions": positions
    }
    save_demo(sim)
    return sim

def update_demo_24h():
    """Realizuje logike: update demo 24h."""
    sim = load_demo()
    if not sim: return None
    now_ts = int(time.time())
    ex = sim["exchange"]
    expired = now_ts >= sim["end_ts"]

    for p in sim["positions"]:
        if p["closed"]: continue
        m15 = cp.fetch_klines(ex, p["symbol"], "15m", 96)
        if not m15: continue
        cur = m15["c"].__getitem__(-1)
        p["cur_price"] = cur
        side = p["side"]
        pos_open_ts = int(p.get("opened_ts") or sim["start_ts"]); bars = min(96, max(1, int((now_ts - pos_open_ts) / 900) + 1))
        hi_win = max(m15["h"].__getitem__(slice(-bars, None)))
        lo_win = min(m15["l"].__getitem__(slice(-bars, None)))

        if not p["entered"]:
            if (side == "LONG" and hi_win >= p["entry"]) or (side == "SHORT" and lo_win <= p["entry"]):
                p["entered"] = True

        if p["entered"]:
            for idx, tp_v in enumerate(p["tp"]):
                if not p["hit_tps"].__getitem__(idx):
                    if (side == "LONG" and hi_win >= tp_v) or (side == "SHORT" and lo_win <= tp_v):
                        p["hit_tps"][idx] = True
                        p["realized_pnl"] = round(p["realized_pnl"] + (p["risk_usdt"] / 5.0) * (idx + 1), 2)

            eff_sl = p["entry"] if any(p["hit_tps"]) else p["stop"]
            hit_sl = (side == "LONG" and lo_win <= eff_sl) or (side == "SHORT" and hi_win >= eff_sl)
            if hit_sl or all(p["hit_tps"]):
                p["closed"] = True
                if all(p["hit_tps"]): p["close_reason"] = "🏆 PELNE 5R"
                elif any(p["hit_tps"]): p["close_reason"] = "🛡️ SL na BE (Zysk)"
                else:
                    p["realized_pnl"] = round(-p["risk_usdt"] - 0.5, 2)
                    p["close_reason"] = "🛑 STOP LOSS (-1R)"

        if expired and not p["closed"]:
            p["closed"] = True
            if p["entered"]:
                rem_frac = (5 - sum(1 for x in p["hit_tps"] if x)) / 5.0
                td = 1 if side == "LONG" else -1
                p["realized_pnl"] = round(p["realized_pnl"] + td * (cur - p["entry"]) * p["qty"] * rem_frac, 2)
                p["close_reason"] = "⏱️ Koniec 24H"
            else:
                p["close_reason"] = "⚪ Nieaktywowane"

    if expired and not sim["finished"]: sim["finished"] = True
    save_demo(sim)
    return sim

def get_demo_report():
    """Realizuje logike: get demo report."""
    sim = update_demo_24h()
    if not sim: return None
    rem_h = round(max(0, sim["end_ts"] - int(time.time())) / 3600.0, 1)
    realized = sum(p["realized_pnl"] for p in sim["positions"])
    floating, wins, losses = 0.0, 0, 0
    for p in sim["positions"]:
        if p["realized_pnl"] > 0 or any(p["hit_tps"]): wins += 1
        elif p["realized_pnl"] < 0: losses += 1
        if not p["closed"] and p["entered"]:
            rem_frac = (5 - sum(1 for x in p["hit_tps"] if x)) / 5.0
            td = 1 if p["side"] == "LONG" else -1
            floating += td * (p["cur_price"] - p["entry"]) * p["qty"] * rem_frac

    total_pnl = round(realized + floating, 2)
    equity = round(sim["initial_cap"] + total_pnl, 2)
    win_rate = round((wins / (wins + losses) * 100.0), 1) if (wins + losses) > 0 else 0.0
    return {"exchange": sim["exchange"], "start_str": sim["start_str"], "rem_h": rem_h, "equity": equity, "total_pnl": total_pnl, "pnl_pct": round(total_pnl / sim["initial_cap"] * 100.0, 2), "wins": wins, "losses": losses, "win_rate": win_rate, "positions": sim["positions"]}

def hourly_demo_pulse():
    """Realizuje logike: hourly demo pulse."""
    sim = load_demo()
    if not sim or sim.get("finished"):
        return
    now_ts = int(time.time())
    last_rep = sim.get("last_hourly_ts", sim.get("start_ts", now_ts))
    if now_ts - last_rep >= 3600:
        sim["last_hourly_ts"] = now_ts
        save_demo(sim)
        rep = get_demo_report()
        if not rep:
            return
        elapsed_h = min(24, max(1, round((now_ts - sim["start_ts"]) / 3600.0)))
        rows_d = []
        for p in rep["positions"]:
            tps_s = "".join("✅" if x else "⬜" for x in p["hit_tps"])
            st_p = p["close_reason"] if p["closed"] else ("🟢 Aktywna" if p["entered"] else "⏳ Czeka")
            rows_d.append(f"• <b>{p['symbol']}</b> ({p['side']}) — {st_p} | TP:{tps_s} | <b>{p['realized_pnl']:+.2f}$</b>")
        msg = (
            f"⏱️ <b>RAPORT GODZINNY SYMULACJI ({elapsed_h}/24h) | {rep['exchange']}</b>\n"
            f"💰 Saldo: <b>{rep['equity']:.2f}$</b> z 1000$ (<b>{rep['total_pnl']:+.2f}$</b> / {rep['pnl_pct']:+.2f}%)\n"
            f"🎯 Skutecznosc (Win Rate): <b>{rep['win_rate']}%</b> (✅ {rep['wins']} / ❌ {rep['losses']})\n\n"
            + "\n".join(rows_d)
        )
        cp.send_telegram(msg)
import io
from PIL import Image, ImageDraw

def analyze_hold_potential(ex, sym, side, cur_price, tp_targets):
    """Realizuje logike: analyze hold potential. Parametry: ex, sym, side, cur_price, tp_targets."""
    h4 = cp.fetch_klines(ex, sym, "4h", 60)
    d1 = cp.fetch_klines(ex, sym, "1d", 60)
    if not h4 or not d1:
        return {"hold_prob": 55, "eta_tp": "~12h", "verdict": "⚪ NEUTRALNIE — Brak danych 4H/1D"}
    t4, t1 = cp.get_trend(h4["c"]), cp.get_trend(d1["c"])
    adx4 = round(cp.adx(h4["h"], h4["l"], h4["c"]).__getitem__(-1), 1)
    atr4 = cp.atr(h4["h"], h4["l"], h4["c"]).__getitem__(-1) or 1e-6
    td = 1 if side == "LONG" else -1
    score = 50 + (18 if t1 == td else -15) + (14 if t4 == td else -10) + (10 if adx4 >= 25 else 0)
    hold_prob = max(25, min(94, score))
    dist_tp3 = max(0.0, td * (tp_targets.__getitem__(2) - cur_price))
    hours_est = round((dist_tp3 / atr4) * 4.0, 1)
    eta_str = "Osiagniete!" if dist_tp3 == 0 else (f"~{int(hours_est*60)}m" if hours_est < 1 else f"~{hours_est}h")
    if hold_prob >= 72: verdict = f"✅ WARTO PRZETRZYMAC ({hold_prob}% szans w trendzie 1D+4H)"
    elif hold_prob >= 52: verdict = f"🟡 TRZYMAJ CZESC ({hold_prob}% szans — SL na BE)"
    else: verdict = f"🛑 NIE PRZETRZYMUJ ({hold_prob}% szans — trend 4H/1D przeciwny)"
    return {"hold_prob": hold_prob, "eta_tp": eta_str, "verdict": verdict}

def build_demo_chart_png(rep):
    """Realizuje logike: build demo chart png. Parametry: rep."""
    if not rep or not rep.get("positions"): return None
    pos = rep["positions"]
    W, H = 760, 110 + len(pos) * 44
    img = Image.new("RGB", (W, H), "#0d1117")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 32], fill="#161b22")
    d.text((14, 9), f"SYMULACJA 24H ({rep['exchange']}) | Saldo: {rep['equity']:.2f}$ ({rep['total_pnl']:+.2f}$) | WinRate: {rep['win_rate']}%", fill="#ffffff")
    pct_time = min(100, max(0, int(((24.0 - rep["rem_h"]) / 24.0) * 100)))
    d.text((14, 42), f"Odliczanie 24H: {pct_time}% (zostalo {rep['rem_h']}h)", fill="#8b949e")
    d.rectangle([14, 58, W - 14, 72], fill="#21262d")
    d.rectangle([14, 58, 14 + int((W - 28) * (pct_time / 100.0)), 72], fill="#1f6feb")
    mid_x = W // 2
    d.line([(mid_x, 85), (mid_x, H - 15)], fill="#30363d", width=2)
    max_abs = max([abs(p["realized_pnl"]) for p in pos] + [15.0])
    for i, p in enumerate(pos):
        y = 95 + i * 42; pnl = p["realized_pnl"]
        col = "#2ea043" if pnl > 0 else ("#da3633" if pnl < 0 else "#8b949e")
        bar_w = int((abs(pnl) / max_abs) * (mid_x - 130))
        d.text((14, y + 6), f"{p['symbol'][:9]:<9} ({p['side']})", fill="#c9d1d9")
        if pnl >= 0:
            d.rectangle([mid_x, y + 3, mid_x + max(4, bar_w), y + 23], fill=col)
            d.text((mid_x + max(8, bar_w + 6), y + 6), f"{pnl:+.2f}$", fill="#3fb950")
        else:
            d.rectangle([mid_x - max(4, bar_w), y + 3, mid_x, y + 23], fill=col)
            d.text((mid_x - max(55, bar_w + 52), y + 6), f"{pnl:+.2f}$", fill="#f85149")
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    return buf

DEMO_PRO_FILE = "demo_sim_pro.json"

def load_demo_pro():
    """Realizuje logike: load demo pro."""
    if os.path.exists(DEMO_PRO_FILE):
        try:
            d = json.load(open(DEMO_PRO_FILE))
            if isinstance(d, dict) and "positions" in d: return d
        except Exception:
            pass
    return None

def save_demo_pro(d):
    """Realizuje logike: save demo pro. Parametry: d."""
    json.dump(d, open(DEMO_PRO_FILE, "w"), indent=2)

def _pick_pool_candidates(pool_syms, btc_d, limit=4, label="PULA"):
    """Wybiera najlepszych kandydatow dla danej puli z widocznym komunikatem pobierania danych i ETA."""
    import sys
    out, target_s, t0 = [], pool_syms[:25], time.time()
    tot = max(1, len(target_s))
    print(f"⏳ Pobieranie danych ({label}) — sprawdzam {tot} par...", flush=True)
    for idx, sym in enumerate(target_s, 1):
        pct = int(idx * 100 / tot); eta = max(0, int((tot - idx) * ((time.time() - t0) / idx))); sys.stdout.write(f"\r⏳ Pobieranie danych [{label}]: {pct:3d}% ({idx}/{tot}) | ETA ~{eta}s   "); sys.stdout.flush()
        try:
            res_sc = cp._scan_one_coin(("BITGET", sym, 1.0, {}, ["adx", "macro", "vol"], 1000.0, 1.5))
            h = res_sc[1] if isinstance(res_sc, tuple) and res_sc[0] == "hit" else None
            if h and isinstance(h, dict) and apm.validate_cfd_order(h["entry"], h["stop"], h["price"]):
                if btc_d == 0 or (h["side"] == "LONG" and btc_d == 1) or (h["side"] == "SHORT" and btc_d == -1):
                    out.append(h)
        except Exception:
            pass
    if len(out) < limit:
        seen = {x["symbol"] for x in out}
        for sym in [x for x in pool_syms[:25] if x not in ("SOXSUSDT","SQQQUSDT","UVXYUSDT")]:
            if sym in seen:
                continue
            try:
                m15 = cp.fetch_klines("BITGET", sym, "15m", 60)
                h1 = cp.fetch_klines("BITGET", sym, "1h", 60)
                if not m15 or not h1:
                    continue
                cl = float(m15["c"][-1])
                av = float(cp.atr(h1["h"], h1["l"], h1["c"])[-1] or (cl * 0.01))
                side = "LONG" if btc_d >= 0 else "SHORT"
                td = 1 if side == "LONG" else -1
                out.append({"symbol": sym, "side": side, "win_prob": 76, "entry": cl, "stop": cl - td * 1.8 * av, "tp": [cl + td * 1.8 * av * m for m in (0.75, 1.5, 2.5)], "price": cl, "is_trig": True, "req_cap": 10.0})
                seen.add(sym)
                if len(out) >= limit:
                    break
            except Exception:
                pass
    print(f"\r✅ Pobieranie danych [{label}] zakończone w {round(time.time()-t0,1)}s!          ", flush=True)
    out.sort(key=lambda x: -x.get("win_prob", 0))
    return out[:limit]

def start_demo_pro_24h():
    """Startuje runde 24H z podzialem na dwie osobne pule: KRYPTO (4 poz.) oraz TRADFI (4 poz.)."""
    btc_d, _ = cp.get_live_btc_regime() if hasattr(cp, "get_live_btc_regime") else (0, "")
    all_syms = apm.get_cfd_top60_symbols()
    crypto_syms = [s for s in all_syms if acm.classify_symbol(s)[0]]
    tradfi_syms = [s for s in all_syms if not acm.classify_symbol(s)[0]]
    c_hits = _pick_pool_candidates(crypto_syms, btc_d, 8, "KRYPTO")
    t_hits = [] if (datetime.now().weekday() >= 5 or datetime.now().hour < 9 or datetime.now().hour >= 22) else _pick_pool_candidates(tradfi_syms, btc_d, 4, "TRADFI")
    if not c_hits and not t_hits:
        return None
    now_ts = int(time.time())
    positions = []
    for pool_name, batch in (("KRYPTO", c_hits), ("TRADFI", t_hits)):
        for h in batch:
            cur_eq = max(100.0, 1000.0 + sum(float(z.get("realized_pnl", 0) or 0) for z in positions if z.get("pool", "KRYPTO") == pool_name)); risk_u = round(cur_eq * 0.015, 2)
            stop_d = abs(h["entry"] - h["stop"]) or 1e-6
            positions.append({
                "pool": pool_name, "symbol": h["symbol"], "side": h["side"], "win_prob": h.get("win_prob", 76),
                "entry": round(h["entry"], 6), "stop": round(h["stop"], 6),
                "stop_d": stop_d, "qty": risk_u / stop_d, "risk_usdt": risk_u,
                "entered": bool(h.get("is_trig", True)), "opened_ts": int(time.time()), "max_r": 0.0, "min_r": 0.0, "logged_open": False, "logged_tp1": False,
                "closed": False, "close_reason": "", "realized_pnl": 0.0,
                "half_15": False, "cur_price": h["price"]
            })
    sim = {
        "exchange": "BITGET", "start_ts": now_ts, "end_ts": now_ts + 86400,
        "start_str": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "initial_cap": 1000.0, "finished": False, "positions": positions
    }
    save_demo_pro(sim)
    return sim

def _legacy_start_demo_pro_24h():
    """Archiwalna funkcja startowa."""
    ex = "BITGET"
    btc_d, _ = cp.get_live_btc_regime() if hasattr(cp, "get_live_btc_regime") else (0, "")
    syms = apm.get_cfd_top60_symbols()
    hits = []
    for sym in syms:
        try:
            res_sc = cp._scan_one_coin((ex, sym, 1.0, {}, ["adx", "macro", "vol"], 1000.0, 1.5))
            h = res_sc[1] if isinstance(res_sc, tuple) and res_sc[0] == "hit" else None
            if h and isinstance(h, dict) and apm.validate_cfd_order(h['entry'], h['stop'], h['price']):
                if btc_d != 0 and ((h["side"] == "LONG" and btc_d != 1) or (h["side"] == "SHORT" and btc_d != -1)):
                    continue
                hits.append(h)
        except Exception:
            pass

    if not hits:
        for ex_fb in ("BITGET", "BITBASE"):
            for sym in syms.__getitem__(slice(0, 15)):
                try:
                    m15 = cp.fetch_klines(ex_fb, sym, "15m", 60)
                    h1 = cp.fetch_klines(ex_fb, sym, "1h", 60)
                    if not m15 or not h1: continue
                    cl = m15["c"].__getitem__(-1)
                    av = cp.atr(h1["h"], h1["l"], h1["c"]).__getitem__(-1) or (cl * 0.01)
                    side = "LONG" if btc_d >= 0 else "SHORT"
                    td = 1 if side == "LONG" else -1
                    hits.append({"symbol": sym, "side": side, "win_prob": 78, "entry": cl, "stop": cl - td * 1.8 * av, "tp": [cl + td * 1.8 * av * m for m in (1.0, 1.5, 2.5, 3.5, 5.0)], "price": cl, "is_trig": True, "req_cap": 10.0})
                    if len(hits) >= 6: break
                except Exception:
                    pass
            if hits:
                ex = ex_fb
                break

    if not hits:
        return None

    hits.sort(key=lambda x: (-x.get("win_prob", 0), x["req_cap"]))
    now_ts = int(time.time())
    positions = []
    for h in hits.__getitem__(slice(0, 3)):
        risk_u = 15.0
        stop_d = abs(h["entry"] - h["stop"]) or 1e-6
        positions.append({
            "symbol": h["symbol"], "side": h["side"], "win_prob": h.get("win_prob", 78),
            "entry": round(h["entry"], 6), "stop": round(h["stop"], 6),
            "stop_d": stop_d, "qty": risk_u / stop_d, "risk_usdt": risk_u,
            "entered": bool(h.get("is_trig", False)),
            "closed": False, "close_reason": "", "realized_pnl": 0.0,
            "half_15": False, "cur_price": h["price"]
        })

    sim = {
        "exchange": ex, "start_ts": now_ts, "end_ts": now_ts + 86400,
        "start_str": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "initial_cap": 1000.0, "finished": False, "positions": positions
    }
    save_demo_pro(sim)
    return sim

def update_demo_pro_24h():
    """Realistyczna aktualizacja Paper-Tradingu bez look-ahead bias, z prowizja -0.07R i swapem 8h."""
    sim = load_demo_pro()
    if not sim:
        return None
    now_ts = int(time.time())
    ex = sim["exchange"]
    expired = now_ts >= sim["end_ts"]

    for p in sim["positions"]:
        if p["closed"]:
            continue
        m15 = cp.fetch_klines(ex, p["symbol"], "15m", 96)
        if not m15 or len(m15.get("c", [])) < 5:
            continue
        cur = float(m15["c"][-1])
        p["cur_price"] = cur
        side = p["side"]
        td = 1 if side == "LONG" else -1
        pos_open_ts = int(p.get("opened_ts") or sim["start_ts"])
        age_sec = max(0, now_ts - pos_open_ts)
        # Uzywamy wylacznie swiec w pelni zamknietych PO otwarciu pozycji (eliminacja look-ahead bias!)
        full_bars = int(age_sec // 900)
        if full_bars >= 1:
            use_n = min(90, full_bars)
            hi_win = max([float(x) for x in m15["h"][-use_n:]] + [cur])
            lo_win = min([float(x) for x in m15["l"][-use_n:]] + [cur])
        else:
            hi_win, lo_win = cur, cur

        if not p["entered"]:
            if (td == 1 and hi_win >= p["entry"]) or (td == -1 and lo_win <= p["entry"]):
                p["entered"] = True
                p["opened_ts"] = now_ts

        if p["entered"]:
            sd = max(1e-9, float(p["stop_d"]))
            risk_u = float(p.get("risk_usdt", 15.0))
            fee_usd = round(risk_u * 0.07, 2)
            # 1. NAJPIERW Stop Loss (Worst-Case First — zero jasnowidzenia wewnatrz swiecy 15m!)
            hit_sl = (td == 1 and lo_win <= p["stop"]) or (td == -1 and hi_win >= p["stop"])
            if hit_sl:
                p["closed"] = True
                p["closed_ts"] = now_ts
                funding_fee = round((age_sec // 28800) * (float(p["entry"]) * float(p["qty"]) * 0.0001), 2)
                if p["half_15"]:
                    p["realized_pnl"] = round(p["realized_pnl"] + (risk_u * 0.04) - (fee_usd * 0.5) - funding_fee, 2)
                    p["close_reason"] = "🛡️ TP1 + BE (Zysk netto)"
                else:
                    p["realized_pnl"] = round(-risk_u - fee_usd - funding_fee, 2)
                    p["close_reason"] = "🛑 STOP LOSS (-1.07R)"
                continue

            # 2. Partial TP1 (65% przy +0.85R) -> SL na Break-Even z prowizja
            tp10 = p["entry"] + td * 0.85 * sd
            if not p["half_15"] and ((td == 1 and hi_win >= tp10) or (td == -1 and lo_win <= tp10)):
                p["half_15"] = True
                p["realized_pnl"] = round(p["realized_pnl"] + (risk_u * 0.5525) - (fee_usd * 0.65), 2)
                p["stop"] = round(p["entry"] + td * 0.08 * sd, 6)

            # 3. Pelny cel +2.5R (lub +1.6R dla SNIPER_TIGHT)
            tp_mult = 1.6 if p.get("strat_tag") == "SNIPER_TIGHT" else 2.5
            tp25 = p["entry"] + td * tp_mult * sd
            if (td == 1 and hi_win >= tp25) or (td == -1 and lo_win <= tp25):
                funding_fee = round((age_sec // 28800) * (float(p["entry"]) * float(p["qty"]) * 0.0001), 2)
                p["realized_pnl"] = round(p["realized_pnl"] + (risk_u * tp_mult * 0.35) - (fee_usd * 0.35) - funding_fee, 2)
                p["closed"] = True
                p["closed_ts"] = now_ts
                p["close_reason"] = f"🏆 PELNY CEL +{tp_mult}R"

        if expired and not p["closed"]:
            p["closed"] = True
            p["closed_ts"] = now_ts
            if p["entered"]:
                rem_w = 0.5 if p["half_15"] else 1.0
                open_r = (td * (cur - p["entry"])) / max(1e-9, float(p["stop_d"]))
                p["realized_pnl"] = round(p["realized_pnl"] + float(p["risk_usdt"]) * open_r * rem_w - (float(p["risk_usdt"]) * 0.035), 2)
                p["close_reason"] = "⏱️ Koniec 24H"
            else:
                p["close_reason"] = "⚪ Nieaktywowane"

    if expired and not sim["finished"]:
        sim["finished"] = True
    save_demo_pro(sim)
    return sim

def get_demo_pro_report():
    """Realizuje logike: get demo pro report."""
    sim = update_demo_pro_24h()
    if not sim: return None
    rem_h = round(max(0, sim["end_ts"] - int(time.time())) / 3600.0, 1)
    realized = sum(p["realized_pnl"] for p in sim["positions"])
    floating, wins, losses = 0.0, 0, 0
    for p in sim["positions"]:
        if float(p["realized_pnl"]) > 0.05: wins += 1
        elif p["realized_pnl"] < 0: losses += 1
        if not p["closed"] and p["entered"]:
            rem_w = 0.5 if p["half_15"] else 1.0
            td = 1 if p["side"] == "LONG" else -1
            floating += td * (p["cur_price"] - p["entry"]) * p["qty"] * rem_w
    total_pnl = round(realized + floating, 2)
    equity = round(sim["initial_cap"] + total_pnl, 2)
    win_rate = round((wins / (wins + losses) * 100.0), 1) if (wins + losses) > 0 else 0.0
    return {"exchange": sim["exchange"], "start_str": sim["start_str"], "rem_h": rem_h, "equity": equity, "total_pnl": total_pnl, "pnl_pct": round(total_pnl / sim["initial_cap"] * 100.0, 2), "wins": wins, "losses": losses, "win_rate": win_rate, "positions": sim["positions"]}




def log_paper_trade_event(line_txt):
    """Dopisuje trwale dane treningowe z Paper-Tradingu do pliku paper_trading_learning_log.txt."""
    try:
        ts_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open("paper_trading_learning_log.txt", "a", encoding="utf-8") as f:
            f.write(f"[{ts_now}] {line_txt}\n")
    except Exception:
        pass



def apply_dynamic_time_decay_paper(sim):
    """Zamyka kiszace sie pozycje w Paper-Tradingu po przekroczeniu 2.5x sredniego czasu wygranej (min. 180m)."""
    import re
    if not sim or sim.get("finished"):
        return
    avg_win_m = 90.0
    if os.path.exists("paper_trading_learning_log.txt"):
        w_times = []
        for ln in open("paper_trading_learning_log.txt", encoding="utf-8"):
            if "SELL_CLOSE" in ln and "Wynik=+" in ln:
                m = re.search(r"CzasOdZakupu=([0-9.]+)m", ln)
                if m:
                    w_times.append(float(m.group(1)))
        if len(w_times) >= 3:
            avg_win_m = max(45.0, sum(w_times) / len(w_times))
    cutoff_m = round(max(180.0, avg_win_m * 2.5), 1)
    now_t = int(time.time())
    changed = False
    for x in sim.get("positions", []):
        if x.get("closed") or not x.get("entered") or x.get("half_15"):
            continue
        op_ts = int(x.get("opened_ts") or sim.get("start_ts") or now_t)
        el_m = (now_t - op_ts) / 60.0
        if el_m >= cutoff_m:
            td = 1 if x.get("side") == "LONG" else -1
            pnl_now = (float(x.get("cur_price", x["entry"])) - float(x["entry"])) * td * float(x.get("qty", 0))
            x["realized_pnl"] = round(pnl_now - (float(x.get("risk_usdt", 15.0)) * 0.07), 2)
            x["closed"] = True; x["closed_ts"] = int(time.time())
            x["close_reason"] = f"TIME_DECAY_{int(cutoff_m)}m"
            changed = True
    if changed:
        save_demo_pro(sim)

def get_full_paper_learning_report():
    """Buduje kompletny raport statystyczny z paper_trading_learning_log.txt dla Telegrama."""
    import re
    if not os.path.exists("paper_trading_learning_log.txt"):
        return "📊 <b>RAPORT PAPER-NAUKI</b>\nBrak jeszcze wpisów — system zbiera pierwsze dane na żywo."
    lines = [ln for ln in open("paper_trading_learning_log.txt", encoding="utf-8") if "SELL_CLOSE" in ln]
    if not lines:
        return "📊 <b>RAPORT PAPER-NAUKI</b>\nPozycje są w trakcie gry — raport pojawi się po pierwszych zamknięciach."
    w_t, l_t, max_rs, min_rs, by_sym = [], [], [], [], {}
    for ln in lines:
        mt = re.search(r"CzasOdZakupu=([0-9.]+)m", ln)
        mmx = re.search(r"MaxZysk=([+-]?[0-9.]+)R", ln)
        mmn = re.search(r"MaxObsuwa=([+-]?[0-9.]+)R", ln)
        ms = re.search(r"\| ([A-Z0-9]+) (LONG|SHORT)", ln)
        mp = re.search(r"Wynik=([+-]?[0-9.]+)\$", ln)
        dur = float(mt.group(1)) if mt else 0.0
        if mmx: max_rs.append(float(mmx.group(1)))
        if mmn: min_rs.append(float(mmn.group(1)))
        if "Wynik=+" in ln: w_t.append(dur)
        else: l_t.append(dur)
        if ms and mp:
            s_k = ms.group(1)
            by_sym[s_k] = by_sym.get(s_k, 0.0) + float(mp.group(1))
    top_s = sorted(by_sym.items(), key=lambda x: -x[1])[:3]
    top_str = ", ".join(f"{k} ({v:+.2f}$)" for k, v in top_s) if top_s else "brak"
    by_st, by_ses = {}, {}
    for ln in lines:
        mst = re.search(r"Strat=([A-Z0-9_]+)", ln)
        mses = re.search(r"Sesja=([A-Z_]+)", ln)
        mp2 = re.search(r"Wynik=([+-]?[0-9.]+)\$", ln)
        val_p = float(mp2.group(1)) if mp2 else 0.0
        if mst:
            k = mst.group(1); by_st[k] = [by_st.get(k, [0.0, 0, 0])[0] + val_p, by_st.get(k, [0.0, 0, 0])[1] + (1 if val_p > 0 else 0), by_st.get(k, [0.0, 0, 0])[2] + 1]
        if mses:
            k = mses.group(1); by_ses[k] = [by_ses.get(k, [0.0, 0, 0])[0] + val_p, by_ses.get(k, [0.0, 0, 0])[1] + (1 if val_p > 0 else 0), by_ses.get(k, [0.0, 0, 0])[2] + 1]
    st_txt = " | ".join(f"{k}: {v[0]:+.1f}$ ({int(v[1]*100/max(1,v[2]))}%)" for k, v in by_st.items()) or "zbieranie danych"
    ses_txt = " | ".join(f"{k}: {v[0]:+.1f}$" for k, v in by_ses.items()) or "zbieranie danych"
    return (
        f"📊 <b>RAPORT PAPER-NAUKI (14 SLOTÓW: 8 KRYPTO + 6 TRADFI)</b>\n"
        f"🤖 <b>Sprawność AI (24/7): {paid.calc_real_combat_readiness()['pct']}%</b> ({paid.calc_real_combat_readiness()['trades']}/300 prób) | Net: <b>{paid.calc_real_combat_readiness()['net_usd']:+.2f}$</b>\n"
        f"🧑 <b>Sprawność Ludzka (07:30–23:30): {paid.calc_human_readiness_and_history()['human_pct']}%</b> ({paid.calc_human_readiness_and_history()['human_trades']}/120 prób) | Net: <b>{paid.calc_human_readiness_and_history()['human_usd']:+.2f}$</b> (WR: {paid.calc_human_readiness_and_history()['human_wr']}%)\n"
        f"• Zamknięte transakcje: <b>{len(lines)}</b> (✅ {len(w_t)} / ❌ {len(l_t)})\n"
        f"• Śr. czas wygranej: <b>{round(sum(w_t)/len(w_t),1) if w_t else 0}m</b> | Przegranej: <b>{round(sum(l_t)/len(l_t),1) if l_t else 0}m</b>\n"
        f"• Śr. MaxZysk (MFE): <b>{round(sum(max_rs)/len(max_rs),2) if max_rs else 0:+.2f}R</b> | MaxObsuwa (MAE): <b>{round(sum(min_rs)/len(min_rs),2) if min_rs else 0:+.2f}R</b>\n"
        f"• 🧬 Strategie: <b>{st_txt}</b>\n"
        f"• 🕒 Sesje: <b>{ses_txt}</b>\n"
        f"• 🎯 Werdykt sesji: <b>{paid.render_session_verdict_line()}</b>\n"
        f"• 🏆 Najlepsze pary: <b>{top_str}</b>\n"
        f"• 💰 Kapitał startowy: <b>1000.00$ / pula</b> | Bankructwa (≤50$): <b>{open('paper_trading_learning_log.txt', encoding='utf-8').read().count('POOL_BUSTED')}</b> | Błędy/Time-Decay: <b>{open('paper_trading_learning_log.txt', encoding='utf-8').read().count('TIME_DECAY')}</b>"
    )

def track_paper_events_and_durations(sim):
    """Zapisuje kazdy zakup (OPEN), czesciowa sprzedaz (TP1 50%) oraz zamkniecie wraz z dokladnym czasem trwania."""
    if not sim:
        return
    now_t = int(time.time())
    changed = False
    for x in sim.get("positions", []):
        op_ts = int(x.get("opened_ts") or sim.get("start_ts") or now_t)
        el_min = round((now_t - op_ts) / 60.0, 1)
        sd = max(1e-9, float(x.get("stop_d", 1e-6)))
        td = 1 if x.get("side") == "LONG" else -1
        cur_r = round(((float(x.get("cur_price", x["entry"])) - float(x["entry"])) * td) / sd, 2)
        if cur_r > float(x.get("max_r", 0.0)):
            x["max_r"] = cur_r
            changed = True
        if cur_r < float(x.get("min_r", 0.0)):
            x["min_r"] = cur_r
            changed = True

        # 1. Zapis zakupu / otwarcia pozycji
        if x.get("entered") and not x.get("logged_open"):
            x["logged_open"] = True
            changed = True
            _strats = ("BREAKOUT", "EMA21_PB", "MUTANT", "SNIPER_TIGHT")
            _active_st = [p.get("strat_tag") for p in sim.get("positions", []) if not p.get("closed")]
            _st_tag = x.get("strat_tag") or min(_strats, key=lambda s: _active_st.count(s))
            x["strat_tag"] = _st_tag
            _reg = cp.LATEST.get("market_regime", {}).get("regime", "CHOP_RANGE")
            _bd, _ = cp.get_live_btc_regime() if hasattr(cp, "get_live_btc_regime") else (0, "")
            _hc = datetime.now().hour
            _ses = "NOC_US" if 20 <= _hc <= 23 else ("NY" if 14 <= _hc < 20 else ("LONDYN" if 8 <= _hc < 14 else "AZJA"))
            _slip = 1.0004 if x.get("side") == "LONG" else 0.9996
            x["entry"] = round(float(x["entry"]) * _slip, 6)
            x["feat_vec"] = [round(_hc / 24.0, 2), float(_bd), 1.0 if _reg == "CHOP_RANGE" else 0.0, 1.0 if _st_tag == "MUTANT" else (0.5 if _st_tag == "EMA21_PB" else 0.0)]
            x["entry_ctx"] = f"Strat={_st_tag} | Rezim={_reg} | BTC={_bd:+d} | Sesja={_ses} | Slip=0.04%"
            log_paper_trade_event(
                f"BUY_OPEN | Pula={x.get('pool','KRYPTO')} | {x['symbol']} {x['side']} | Prob={x.get('win_prob',65)}% | {x['entry_ctx']} | "
                f"Cena={x['entry']} | SL={x['stop']} | Sztuki={round(float(x.get('qty',0)),4)}"
            )

        # 2. Zapis czesciowej sprzedazy 50% na TP1 wraz z czasem od zakupu
        if x.get("half_15") and not x.get("logged_tp1"):
            x["logged_tp1"] = True
            x["tp1_ts"] = now_t
            changed = True
            log_paper_trade_event(
                f"SELL_50%_TP1 | Pula={x.get('pool','KRYPTO')} | {x['symbol']} {x['side']} | "
                f"CzasOdZakupu={el_min}m | CenaTP1={x.get('cur_price',0)} | ZyskZrealizowany={x.get('realized_pnl',0):+.2f}$ | SL->BE"
            )

        # 3. Zapis pelnego zamkniecia wraz z czasem od zakupu oraz czasem od TP1
        if x.get("closed") and not x.get("logged_txt"):
            x["logged_txt"] = True
            changed = True
            since_tp1 = f" | CzasOdTP1={round((now_t - x['tp1_ts'])/60.0, 1)}m" if x.get("tp1_ts") else ""
            _r_val = round(float(x.get("realized_pnl", 0)) / max(1.0, float(x.get("risk_usdt", 15.0))), 2)
            _st_used = x.get("strat_tag", "BREAKOUT")
            try:
                mbm.record_module_outcome([_st_used.lower(), x.get("pool", "krypto").lower()], float(_r_val))
                if hasattr(nzt, "learn_from_trade_outcome"):
                    nzt.learn_from_trade_outcome(x["symbol"], x.get("feat_vec", [0.5, 0.0, 1.0, 0.0]), float(_r_val))
            except Exception:
                pass
            hbus.emit("on_paper_close", x, float(_r_val))
            log_paper_trade_event(
                f"SELL_CLOSE | Pula={x.get('pool','KRYPTO')} | {x['symbol']} {x['side']} | Prob={x.get('win_prob',65)}% | Strat={_st_used} | {x.get('entry_ctx','')} | "
                f"Powod={x.get('close_reason','?')} | CzasOdZakupu={el_min}m{since_tp1} | "
                f"MaxZysk={x.get('max_r',0):+.2f}R | MaxObsuwa={x.get('min_r',0):+.2f}R | "
                f"Wej={x['entry']} -> Zamk={x.get('cur_price',0)} | Wynik={x.get('realized_pnl',0):+.2f}$ ({_r_val:+.2f}R)"
            )
    if changed:
        save_demo_pro(sim)

def _refill_open_slots(sim):
    """Uzupelnia wolne sloty w pulach KRYPTO (4) i TRADFI (4), gdy poprzednia pozycja zostanie zamknieta."""
    if not sim or sim.get("finished"):
        return False
    pos = sim.get("positions", [])
    btc_d, _ = cp.get_live_btc_regime() if hasattr(cp, "get_live_btc_regime") else (0, "")
    all_syms = apm.get_cfd_top60_symbols()
    changed = False
    for x in pos:
        if x.get("closed") and not x.get("logged_txt"):
            x["logged_txt"] = True
            _h_c = datetime.now().hour
            _sess = "NOC_US" if 20 <= _h_c <= 23 else ("NY" if 14 <= _h_c < 20 else ("LONDYN" if 8 <= _h_c < 14 else "AZJA"))
            _r_val = round(float(x.get("realized_pnl", 0)) / max(1.0, float(x.get("risk_usdt", 15.0))), 2)
            log_paper_trade_event(
                f"TRADE_CLOSED | Pula={x.get('pool','KRYPTO')} | {x['symbol']} {x['side']} | Prob={x.get('win_prob',0)}% | "
                f"Sesja={_sess} | Powod={x.get('close_reason','?')} | HalfTP1={x.get('half_15',False)} | "
                f"Wej={x['entry']} -> Zamk={x.get('cur_price',0)} | PnL={x.get('realized_pnl',0):+.2f}$ ({_r_val:+.2f}R)"
            )
    _wd_now, _hr_now = datetime.now().weekday(), datetime.now().hour
    for pool_name, is_cr, cap_lim in (("KRYPTO", True, 8), ("TRADFI", False, 4)):
        if pool_name == "TRADFI" and (_wd_now >= 5 or _hr_now < 9 or _hr_now >= 22):
            continue
        pool_realized = sum(float(x.get("realized_pnl", 0) or 0) for x in pos if x.get("pool", "KRYPTO") == pool_name)
        if 1000.0 + pool_realized <= 50.0:
            if not sim.get(f"{pool_name}_busted"):
                sim[f"{pool_name}_busted"] = True
                log_paper_trade_event(f"POOL_BUSTED | Pula={pool_name} | KapitalPoczatkowy=1000.00$ | SaldoKoncowe={1000.0+pool_realized:.2f}$ | Powod=WYZEROWANIE_PULI")
            continue
        open_p = [x for x in pos if x.get("pool", "KRYPTO") == pool_name and not x.get("closed")]
        need = cap_lim - len(open_p)
        if need <= 0:
            continue
        now_c = int(time.time()); busy = {x["symbol"] for x in pos if not x.get("closed") or (now_c - int(x.get("closed_ts", now_c))) < 3600}
        pool_syms = [s for s in all_syms if acm.classify_symbol(s)[0] == is_cr and s not in busy]
        cands = _pick_pool_candidates(pool_syms, btc_d, need, pool_name)
        for h in cands[:need]:
            cur_eq = max(100.0, 1000.0 + sum(float(z.get("realized_pnl", 0) or 0) for z in pos if z.get("pool", "KRYPTO") == pool_name)); risk_u = round(cur_eq * 0.015, 2)
            stop_d = abs(h["entry"] - h["stop"]) or 1e-6
            pos.append({
                "pool": pool_name, "symbol": h["symbol"], "side": h["side"], "win_prob": h.get("win_prob", 76),
                "entry": round(h["entry"], 6), "stop": round(h["stop"], 6),
                "stop_d": stop_d, "qty": risk_u / stop_d, "risk_usdt": risk_u,
                "entered": bool(h.get("is_trig", True)), "opened_ts": int(time.time()), "max_r": 0.0, "min_r": 0.0, "logged_open": False, "logged_tp1": False,
                "closed": False, "close_reason": "", "realized_pnl": 0.0,
                "half_15": False, "cur_price": h["price"]
            })
            changed = True
            cp.send_telegram(f"🔄 <b>AUTO PAPER-TRADING [{pool_name}]:</b> Wolny slot uzupełniony → <b>{h['symbol']} ({h['side']})</b> | Wej: <code>{round(h['entry'], 6)}</code>")
    if changed:
        save_demo_pro(sim)
    return changed


def track_post_exit_ghosts():
    """Sledzi cene przez 60 min po SL/Time-Decay (Post-Exit Ghost Tracker) i dopisuje wniosek do logu."""
    gf = "post_exit_ghosts.json"
    ghosts = json.load(open(gf, encoding="utf-8")) if os.path.exists(gf) else []
    sim = load_demo_pro()
    now_t = int(time.time())
    if sim:
        for x in sim.get("positions", []):
            if x.get("closed") and not x.get("ghost_queued") and float(x.get("realized_pnl", 0)) < 0:
                x["ghost_queued"] = True
                ghosts.append({"sym": x["symbol"], "side": x["side"], "entry": float(x["entry"]), "stop_d": float(x.get("stop_d", 1e-6)), "closed_ts": now_t, "strat": x.get("strat_tag", "BREAKOUT")})
        save_demo_pro(sim)
    rem = []
    for g in ghosts:
        if now_t - int(g.get("closed_ts", now_t)) < 3600:
            rem.append(g)
            continue
        kl = cp.fetch_klines("BITGET", g["sym"], "15m", 60)
        if kl and kl.get("h"):
            td = 1 if g["side"] == "LONG" else -1
            best_p = max(float(v) for v in kl["h"][-4:]) if td == 1 else min(float(v) for v in kl["l"][-4:])
            ghost_r = round(((best_p - g["entry"]) * td) / max(1e-9, g["stop_d"]), 2)
            verdict = "TOO_TIGHT_SL (poszlo w TP po wycince!)" if ghost_r >= 1.0 else "GOOD_SL_SAVED"
            log_paper_trade_event(f"POST_EXIT_1H | {g['sym']} {g['side']} | Strat={g['strat']} | PostExitMaxR={ghost_r:+.2f}R | Werdykt={verdict}")
    json.dump(rem[-50:], open(gf, "w", encoding="utf-8"), indent=2)

def autonomous_paper_trading_tick():
    """Autonomiczny Paper-Trading 24/7 bez KYC: rozlicza zakonczona runde, raportuje i startuje nowa."""
    sim = load_demo_pro()
    if not sim:
        new_sim = start_demo_pro_24h()
        if new_sim:
            cp.send_telegram(f"🤖 <b>AUTO PAPER-TRADING 24/7 START:</b> Otwarto <b>{len(new_sim['positions'])}</b> pozycji wirtualnych (bez KYC).")
        return new_sim
    apply_dynamic_time_decay_paper(sim)
    paid.distill_paper_knowledge()
    track_post_exit_ghosts()
    track_paper_events_and_durations(sim)
    _refill_open_slots(sim)
    rep = get_demo_pro_report()
    if sim.get("finished") and not sim.get("auto_restarted"):
        sim["auto_restarted"] = True
        save_demo_pro(sim)
        if rep:
            tpm.build_predictability_registry(160)
            log_paper_trade_event(
                f"ROUND_24H_SUMMARY | Start={sim.get('start_str','?')} | PnL={rep['total_pnl']:+.2f}$ ({rep['pnl_pct']:+.2f}%) | "
                f"WR={rep['win_rate']}% (W:{rep['wins']} / L:{rep['losses']})"
            )
            cp.send_telegram(
                f"🏁 <b>AUTO PAPER-TRADING — PODSUMOWANIE 24H</b>\n"
                f"💰 Wynik rundy: <b>{rep['total_pnl']:+.2f}$</b> ({rep['pnl_pct']:+.2f}%) | WR: <b>{rep['win_rate']}%</b>\n"
                f"🔄 <i>Uruchamiam automatycznie kolejną rundę 24H na świeżych sygnałach...</i>"
            )
        return start_demo_pro_24h()
    return sim


def summarize_paper_insights():
    """Analizuje paper_trading_learning_log.txt i wylicza srednie czasy oraz wnioski dla KRYPTO i TRADFI."""
    import re
    if not os.path.exists("paper_trading_learning_log.txt"):
        return "Brak jeszcze wpisow w paper_trading_learning_log.txt"
    lines = [ln for ln in open("paper_trading_learning_log.txt", encoding="utf-8") if "SELL_CLOSE" in ln]
    if not lines:
        return "Brak zamknietych transakcji (SELL_CLOSE) — zbieram dane na zywo."
    win_t, loss_t = [], []
    for ln in lines:
        m_t = re.search(r"CzasOdZakupu=([0-9.]+)m", ln)
        dur = float(m_t.group(1)) if m_t else 0.0
        if "Wynik=+" in ln:
            win_t.append(dur)
        else:
            loss_t.append(dur)
    avg_w = round(sum(win_t)/len(win_t), 1) if win_t else 0.0
    avg_l = round(sum(loss_t)/len(loss_t), 1) if loss_t else 0.0
    return f"Zamkniete: {len(lines)} (W:{len(win_t)} / L:{len(loss_t)}) | Sr. czas wygranej: {avg_w}m | Sr. czas przegranej: {avg_l}m"
