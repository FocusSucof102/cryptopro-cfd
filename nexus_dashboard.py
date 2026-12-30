#!/usr/bin/env python3
"""NEXUS (:5555) — Cyfrowy Blizniak (Digital Twin) laczacy MERCURIUS, GENESIS i VIATOR."""
import os
import json
from flask import Flask
import digital_twin_state as dts

app = Flask(__name__)

@app.route("/")
def index():
    """Renderuje centralny kokpit Digital Twin NEXUS (:5555) ze stanem 3 projektow."""
    snap = dts.get_digital_twin_snapshot()
    mp = snap.get("mercurius_paper", {})
    gf = snap.get("genesis_future", {})
    bus_rows = []
    if os.path.exists("ecosystem_sqlite_bus.py"):
        try:
            import ecosystem_sqlite_bus as esb
            bus_rows = esb.fetch_events(limit=6)
        except Exception:
            pass
    v_deals = []
    vp = os.path.expanduser("~/loty_pro/baza_lotow.json")
    if os.path.exists(vp):
        try:
            raw_v = json.load(open(vp, encoding="utf-8"))
            if isinstance(raw_v, list):
                v_deals = raw_v[-3:]
        except Exception:
            pass
    v_html = "".join(f"<li><b>{d.get('route','Trasa')}</b> — {d.get('price_pln','?')} PLN</li>" for d in v_deals) or "<li>Skaner lotniczy gotowy (:8765)</li>"
    b_html = "".join(f"<li><code>[{e['source']}] {e['topic']}</code>: {json.dumps(e['payload'], ensure_ascii=False)[:70]}</li>" for e in bus_rows) or "<li>Oczekiwanie na zdarzenia SQLite...</li>"
    return f"""<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="20">
    <title>NEXUS :5555 — Digital Twin</title>
    <style>body{{background:#060b14;color:#e2e8f0;font-family:system-ui,sans-serif;padding:14px}}.card{{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;margin-bottom:12px}}.btn{{display:inline-block;padding:8px 12px;border-radius:8px;color:#fff;text-decoration:none;font-weight:bold;margin:3px;font-size:13px}}</style></head><body>
    <div class="card"><h2>🏛️ NEXUS (:5555) — Cyfrowy Bliźniak Ekosystemu</h2>
    <a class="btn" style="background:#2563eb" href="http://127.0.0.1:5000">₿ MERCURIUS (:5000)</a>
    <a class="btn" style="background:#0f766e" href="http://127.0.0.1:5090">⚛ GENESIS (:5090)</a>
    <a class="btn" style="background:#0369a1" href="http://127.0.0.1:8765">✈️ VIATOR (:8765)</a></div>
    <div class="card"><h3>₿ MERCURIUS — Predykcja &amp; Paper-Trading 24/7</h3>
    Sprawność AI: <b>{mp.get('ai_readiness_pct',0)}%</b> | Sprawność Ludzka: <b>{mp.get('human_readiness_pct',0)}%</b> | Wynik: <b>{mp.get('total_pnl',0):+.2f}$</b> (WR: {mp.get('win_rate',0)}%)</div>
    <div class="card"><h3>⚛ GENESIS — Hurtownia Przyszłości &amp; Makro</h3>
    Tryb wyprzedzający: <b>{gf.get('recommended_bias','ADAPTIVE')}</b> | OPEX: <b>{'TAK' if gf.get('month_end_opex_window') else 'NIE'}</b></div>
    <div class="card"><h3>✈️ VIATOR — Radar Podróży (WRO/PL)</h3><ul>{v_html}</ul></div>
    <div class="card"><h3>🗄️ Strumień Szyny SQLite (WAL)</h3><ul>{b_html}</ul></div>
    </body></html>"""

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5555, threaded=True, debug=False)


