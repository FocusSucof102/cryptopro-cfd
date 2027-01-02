import os as _os, sys as _sys
_sys.path.insert(0, _os.path.expanduser("~/omnia"))
from i18n_loader import render_i18n_bar
import auto_tuner_mod as atm
import alpha_pro_mod as apm
import os, json
from flask import jsonify, request
from concurrent.futures import ThreadPoolExecutor
import session_analytics_mod as sam
import risk_guard_mod as rgm

HTML_UI = """<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CRYPTO PRO CFD 2.0</title>
<style>
body{background:#0b0f17;color:#e5e7eb;font-family:system-ui,sans-serif;margin:0;padding:12px}
.card{background:#131a29;border:1px solid #1f2937;border-radius:12px;padding:14px;margin-bottom:12px}
h1{font-size:18px;margin:0 0 8px;color:#38bdf8} h2{font-size:15px;margin:0 0 8px;color:#fbbf24}
.btn{background:#2563eb;color:#fff;border:none;border-radius:8px;padding:9px 13px;font-weight:600;cursor:pointer;margin:3px 2px;font-size:13px}
.btn-g{background:#059669} .btn-y{background:#d97706} .btn-r{background:#dc2626}
input{background:#0b0f17;color:#fff;border:1px solid #374151;border-radius:8px;padding:8px 10px;width:120px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px}
.stat{background:#0f1623;padding:10px;border-radius:8px;border:1px solid #1e293b;font-size:13px}
.tag{display:inline-block;padding:3px 8px;border-radius:6px;font-size:12px;background:#1e293b;color:#93c5fd;margin:2px}
.safe-on{background:#7f1d1d;color:#fca5a5;font-weight:bold}
.safe-off{background:#064e3b;color:#6ee7b7;font-weight:bold}
</style></head><body>
' + render_i18n_bar() + '
<div style="background:#0b0f17;border-bottom:1px solid #30363d;padding:6px 12px;display:flex;justify-content:space-between;align-items:center;font-family:system-ui,sans-serif"><a href="http://127.0.0.1:5050" style="background:#1f6feb;color:#fff;padding:4px 10px;border-radius:6px;text-decoration:none;font-size:12px;font-weight:700">⬅️ Pulpit :5050</a><span style="color:#64748b;font-size:11px">OMNIA ECOSYSTEM</span></div>
<div class="card"><h1>⚡ CRYPTO PRO CFD 2.0 — Pulpit Chrome</h1><div id="top-bar">Ładowanie...</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px"><button class="btn" style="margin:0;width:100%" onclick="loadState()">🔄 Odśwież</button><button class="btn btn-g" style="margin:0;width:100%" onclick="runCfd()">⚡ Skanuj CFD</button><button class="btn btn-y" style="margin:0;width:100%" onclick="runPd()">🚀 Pump &amp; Dump (7)</button><a href="/demo24" class="btn" style="margin:0;width:100%;text-align:center;box-sizing:border-box;text-decoration:none;background:#7c3aed">🤖 Paper-Trading 24/7</a></div></div>

<div class="card"><h2>🛡️ Strażnik Ryzyka & Bezpiecznik Safe-Lock (200 USDT Baza)</h2>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
  <label>Kapitał ($): <input id="risk-cap" type="number" step="10" value="200"></label>
  <label>Ryzyko (%): <input id="risk-pct" type="number" step="0.5" value="1.0"></label>
  <label>Max DD (%): <input id="risk-dd" type="number" step="1.0" value="6.0"></label>
  <button class="btn btn-g" onclick="saveRisk()">💾 Zapisz Ryzyko</button>
  <span id="safe-badge" class="tag safe-off">SAFE-LOCK: STANDBY</span>
</div>
<div id="risk-status" style="margin-top:8px;font-size:13px;color:#94a3b8">Ładowanie parametrów depozytu...</div>
</div>

<div class="card"><h2>🧮 Planer Pozycji + Time Machine (MTF 1D→15M)</h2>
<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
  <input id="pl-sym" value="BTCUSDT" placeholder="np. BTCUSDT" style="width:110px">
  <input id="pl-cap" type="number" value="200" placeholder="Kapitał $" style="width:85px">
  <input id="pl-rpct" type="number" step="0.5" value="1.5" placeholder="Ryzyko %" style="width:75px">
  <input id="pl-lev" type="number" value="10" placeholder="Max Lev" style="width:70px">
  <button class="btn btn-g" onclick="runPlannerTM()">📐 Analizuj + Time Machine</button>
</div>
<div id="pl-out" style="margin-top:10px;font-size:13px"></div></div>

<div class="card"><h2>🛡️ Audytor Kontraktu (Honeypot / Mint / Tax)</h2>
<input id="aud-sym" value="RAVE"> <button class="btn btn-g" onclick="runAudit()">🔍 Sprawdź Kod</button>
<div id="aud-out" style="margin-top:8px;font-size:13px"></div></div>
<div class="card" id="scan-card" style="display:none"><h2 id="scan-t">Wyniki</h2><div id="scan-out"></div></div>
<div class="card"><h2>🎯 Kalibracja Brier Score, Most GENESIS &amp; Turniej AI</h2><div class="grid" id="eco-box"></div></div>
<div class="card"><h2>💼 Portfel Aktywnych Pozycji (OBSTAWIONE)</h2><div class="grid" id="pf-box"></div></div>
<div class="card"><h2>🗄️ Szyna Ekosystemu SQLite (WAL — 24H)</h2><div class="grid" id="bus-box"></div></div>
<div class="card"><h2>💓 Watchdog & Zdrowie Modułów 24/7</h2><div class="grid" id="wd-box"></div></div>
<div class="card"><h2>🕒 Analityk Sesji Dobowych (Netto po prowizji -0.07R)</h2><div class="grid" id="sess-box"></div></div>
<div class="card"><h2>🧪 3 Laboratoria + Live CFD (Netto po prowizji -0.07R)</h2><div class="grid" id="labs"></div></div>
<div class="card"><h2>🌐 Wywiad Sieciowy</h2><div id="news" style="font-size:13px"></div></div>

<script>
async function loadState(){
  try{
    const r=await fetch('/api/web_full_state');
    if(!r.ok) return;
    const d=await r.json();
    document.getElementById('top-bar').innerHTML=`<span class="tag">${d.btc||'BTC OK'}</span> <span class="tag">Tuner: ${d.tuner.min_prob||58}%</span>`;
    if(d.risk){
      document.getElementById('risk-cap').value=d.risk.capital_usdt||200;
      document.getElementById('risk-pct').value=d.risk.risk_pct||1.0;
      document.getElementById('risk-dd').value=d.risk.max_drawdown_pct||6.0;
      const sl=d.risk.safe_lock_active;
      const b=document.getElementById('safe-badge');
      b.className='tag '+(sl?'safe-on':'safe-off');
      b.innerText=sl?`🚨 SAFE-LOCK AKTYWNY (DD -${d.risk.current_drawdown_pct}%)`:'🟢 SAFE-LOCK: STANDBY';
      document.getElementById('risk-status').innerHTML=`Kapitał: <b>${d.risk.capital_usdt}$</b> | Stawka ryzyka: <b>${(d.risk.capital_usdt*d.risk.risk_pct/100).toFixed(2)}$</b> | Obsuwa: <b>-${d.risk.current_drawdown_pct}%</b> (Max: ${d.risk.max_drawdown_pct}%)`;
    }
    let g=''; for(const[k,v] of Object.entries(d.labs||{})){const c=v.net_r>=0?'#34d399':'#f87171';g+=`<div class="stat"><b>${k}</b><br>${v.closed}/${v.total} | WR: <b>${v.wr}%</b><br>Netto: <b style="color:${c}">${v.net_r>=0?'+':''}${v.net_r}R</b></div>`;}
    document.getElementById('labs').innerHTML=g;
    const br=d.brier||{}; const gn=d.genesis||{}; const tr=d.tournament||{}; const hl=d.holiday||{};document.getElementById('eco-box').innerHTML=`<div class="stat"><b>🎯 Brier Score</b><br><b>${br.brier??'-'}</b> (${br.verdict||'Brak'})<br><small>Prog: ${br.avg_pred_pct||0}% vs Real: ${br.avg_real_pct||0}%</small></div><div class="stat"><b>⚛️ Most GENESIS</b><br><b>${gn.action||'ALLOW'}</b> (x${gn.risk_multiplier||1.0})<br><small>MRI: ${gn.macro_risk_index??35}/100</small></div><div class="stat"><b>🏆 Turniej Strategii</b><br>Lider: <b>${tr.leader||'CHAMPION_LIVE'}</b><br><small>Aktywne: ${tr.open_cnt||0} poz.</small></div><div class="stat"><b>📅 Płynność / Święta</b><br><b>${hl.label||'Normalny'}</b><br><small>Mnożnik: ${hl.risk_mult||1.0}x</small></div>`;let pfH=''; for(const p of (d.positions||[])){pfH+=`<div class="stat"><b>${p.symbol}</b> (${p.side} ${p.lev}x)<br>Wej: <code>${p.entry}</code> | SL: <code>${p.stop}</code><br><small>${p.live_pnl||'Aktywna'}</small></div>`;}document.getElementById('pf-box').innerHTML=pfH||'Brak otwartych pozycji w portfelu';let bs=''; for(const it of (d.bus_stats||[])){bs+=`<div class="stat"><b>${it.source}</b><br>${it.topic}: <b>${it.count}</b></div>`;}for(const ev of (d.bus_recent||[])){bs+=`<div class="stat"><small>${ev.source} • ${ev.topic}</small><br><code>${JSON.stringify(ev.payload).slice(0,48)}</code></div>`;}document.getElementById('bus-box').innerHTML=bs||'Brak wpisów SQLite';let w=''; for(const[k,v] of Object.entries(d.watchdog||{})){const ok=v.misses===0;w+=`<div class="stat"><b>${ok?'🟢':'🔴'} ${k}</b><br><small>${v.time_str||'-'}</small><br>${v.note||'OK'} (Restarty: ${v.restarts||0})</div>`;} document.getElementById('wd-box').innerHTML=w||'Oczekiwanie na cykl...';
    let s=''; for(const[k,v] of Object.entries(d.sessions||{})){const c=v.net_r>=0?'#34d399':'#f87171';s+=`<div class="stat"><b>${k}</b><br>Próby: ${v.count} | WR: <b>${v.wr}%</b><br>Netto: <b style="color:${c}">${v.net_r>=0?'+':''}${v.net_r}R</b></div>`;} document.getElementById('sess-box').innerHTML=s;
    document.getElementById('news').innerHTML=(d.news||[]).map(x=>`<div style="margin-bottom:4px">${x}</div>`).join('')||'Brak alertów';
  }catch(e){console.error(e);}
}
async function saveRisk(){
  const cap=parseFloat(document.getElementById('risk-cap').value)||200;
  const pct=parseFloat(document.getElementById('risk-pct').value)||1.0;
  const dd=parseFloat(document.getElementById('risk-dd').value)||6.0;
  try{
    const r=await fetch('/api/save_risk',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({capital_usdt:cap,risk_pct:pct,max_drawdown_pct:dd})});
    const res=await r.json();
    if(res.ok){ alert('Zapisano ustawienia ryzyka!'); loadState(); }
  }catch(e){alert('Błąd zapisu: '+e);}
}
async function runPlannerTM(){
  const s=document.getElementById('pl-sym').value;
  const cap=document.getElementById('pl-cap').value;
  const rpct=document.getElementById('pl-rpct').value;
  const lev=document.getElementById('pl-lev').value;
  const out=document.getElementById('pl-out');
  out.innerHTML='⏳ Obliczam poziom wybicia 1H, wielkość pozycji i rozkład Time Machine...';
  try{
    const r=await fetch(`/api/web_planner_tm?sym=${encodeURIComponent(s)}&cap=${cap}&rpct=${rpct}&lev=${lev}`);
    const d=await r.json();
    if(!d.ok){out.innerHTML=`<div class="stat" style="color:#f87171">⚠️ ${d.error||'Brak danych'}</div>`;return;}
    const stCol=d.status==='TRIGGER'?'#10b981':(d.status==='GOTOWY'?'#38bdf8':'#f59e0b');
    const passCol=d.passed?'#10b981':'#ef4444';
    const warnHtml=d.tm.n<15?`<div class="stat" style="border-color:#f59e0b;color:#fcd34d;margin-top:8px">⚠️ Próbka N=${d.tm.n} (&lt;15) dla podobnych setupów — traktuj wynik poglądowo.</div>`:'';
    const svgW=340, svgH=110, midY=60;
    const yLo90=Math.max(8,Math.min(102,midY-d.tm.p90*16));
    const yLo75=Math.max(12,Math.min(98,midY-d.tm.p75*16));
    const yMed=Math.max(15,Math.min(95,midY-d.tm.med*16));
    const yHi25=Math.max(18,Math.min(92,midY-d.tm.p25*16));
    const yHi10=Math.max(20,Math.min(90,midY-d.tm.p10*16));
    const coneSvg=`<svg width="100%" height="${svgH}" viewBox="0 0 ${svgW} ${svgH}" style="background:#0b0f17;border-radius:8px;border:1px solid #1e293b;margin-top:8px">
      <line x1="20" y1="${midY}" x2="${svgW-15}" y2="${midY}" stroke="#334155" stroke-dasharray="4"/>
      <polygon points="20,${midY} ${svgW-15},${yLo90} ${svgW-15},${yHi10}" fill="rgba(56,189,248,0.14)"/>
      <polygon points="20,${midY} ${svgW-15},${yLo75} ${svgW-15},${yHi25}" fill="rgba(56,189,248,0.28)"/>
      <line x1="20" y1="${midY}" x2="${svgW-15}" y2="${yMed}" stroke="#38bdf8" stroke-width="2.5"/>
      <text x="24" y="16" fill="#94a3b8" font-size="11">Time Machine Stożek R (N=${d.tm.n} | WR ${d.tm.wr}% | Mediana ${d.tm.med>=0?'+':''}${d.tm.med}R)</text>
      <text x="${svgW-62}" y="${yLo90+4}" fill="#34d399" font-size="10">P90 ${d.tm.p90>=0?'+':''}${d.tm.p90}R</text>
      <text x="${svgW-62}" y="${yHi10+4}" fill="#f87171" font-size="10">P10 ${d.tm.p10>=0?'+':''}${d.tm.p10}R</text>
    </svg>`;
    out.innerHTML=`
      <div class="grid">
        <div class="stat"><b>${d.symbol}</b> (<b style="color:${d.side==='LONG'?'#34d399':'#f87171'}">${d.side}</b>)<br>Status: <b style="color:${stCol}">${d.status}</b> | 1D/4H/1H: ${d.mtf}</div>
        <div class="stat">Cena: <code>${d.price}</code><br>Poziom wybicia: <code>${d.entry}</code> (${d.dist_atr>=0?'+':''}${d.dist_atr} ATR)</div>
        <div class="stat">SL: <code style="color:#f87171">${d.stop}</code> (${d.sl_pct}%)<br>TP1/2/3: <code>${d.tp1}</code> / <code>${d.tp2}</code> / <code>${d.tp3}</code></div>
        <div class="stat">Ilość: <b>${d.qty}</b> | Lev: <b>${d.lev}x</b><br>Margin: <b>${d.margin}$</b> | Ryzyko: <b>${d.risk_usdt}$</b></div>
      </div>
      ${coneSvg}
      ${warnHtml}
      <div class="stat" style="margin-top:8px;border-color:${passCol}"><b style="color:${passCol}">${d.passed?'✅ PASS':'❌ FAIL'}</b> — ${d.checks.join(' | ')}</div>`;
  }catch(e){out.innerHTML='⚠️ Błąd Planera: '+e;}
}
async function runAudit(){
  const s=document.getElementById('aud-sym').value;
  document.getElementById('aud-out').innerHTML='⏳ Skanuję...';
  try{
    const r=await fetch('/api/web_audit_contract?sym='+encodeURIComponent(s));
    const d=await r.json();
    document.getElementById('aud-out').innerHTML=d.html;
  }catch(e){document.getElementById('aud-out').innerHTML='⚠️ Błąd zapytania: '+e;}
}
async function runCfd(){
  const c=document.getElementById('scan-card');c.style.display='block';
  document.getElementById('scan-t').innerText='⚡ Skaner CFD (TOP-60)';
  document.getElementById('scan-out').innerHTML='⏳ Skanuję...';
  try{
    const r=await fetch('/api/web_scan_cfd');
    const d=await r.json();
    document.getElementById('scan-out').innerHTML=(d.hits||[]).map(h=>`<div class="stat" style="margin-bottom:6px"><b>${h.symbol} (${h.side})</b> | Szansa: <b>${h.win_prob}%</b><br>Wejście: <code>${h.entry}</code> | SL: <code>${h.stop}</code></div>`).join('')||'<div class="stat" style="background:#3f1219;border:2px solid #ef4444;color:#fca5a5;font-weight:bold;text-align:center">⛔ BRAK AKTYWNYCH OKAZJI >= 52% ⛔</div>';
  }catch(e){document.getElementById('scan-out').innerHTML='⚠️ Błąd: '+e;}
}
async function runPd(){
  const c=document.getElementById('scan-card');c.style.display='block';
  document.getElementById('scan-t').innerText='🚀 Skaner Pump & Dump (7 Wzorców)';
  document.getElementById('scan-out').innerHTML='⏳ Skanuję...';
  try{
    const r=await fetch('/api/web_scan_pd');
    const d=await r.json();
    document.getElementById('scan-out').innerHTML=(d.hits||[]).length?'<div class="stat" style="background:#064e3b;border:2px solid #10b981;color:#6ee7b7;font-weight:bold;text-align:center;margin-bottom:8px">✅ ZNALEZIONO AKTYWNE SYGNAŁY! ✅</div>'+(d.hits||[]).map(h=>`<div class="stat" style="margin-bottom:6px"><b>${h.mode} — ${h.symbol} (${h.side})</b> | <b>${h.win_prob}%</b><br><i>${h.pattern_fit}</i><br>${h.narrative}<br>Cena: <code>${h.price}</code> | SL: <code>${h.stop}</code></div>`).join(''):`<div class="stat" style="background:#3f1219;border:2px solid #ef4444;color:#fca5a5;font-weight:bold;text-align:center">⛔ BRAK AKTYWNEJ PARABOLI (Przeskanowano ${d.scanned} par) ⛔</div>`;
  }catch(e){document.getElementById('scan-out').innerHTML='⚠️ Błąd: '+e;}
}
loadState();setInterval(loadState,30000);
</script></body></html>"""

def register_web_ui(app, cp_mod, apm, atm, cam, wpr):
    """Rejestruje trasy interfejsu przegladarkowego Web UI, API ryzyka i skanerow."""
    if "api_web_full_state" in app.view_functions: return

    @app.route("/api/web_full_state")
    def api_web_full_state():
        """Zwraca pelny stan skanera, tunera, laboratoriow i straznika ryzyka."""
        t_st = atm.get_tuner_params()
        _, btc_lbl = cp_mod.get_live_btc_regime()
        try:
            news, _ = wpr.fetch_web_pump_intel()
        except Exception:
            news = []
        risk_data = rgm.load_risk_config()
        labs = {}
        for k_l, fn_l in [("TOP60_SHADOW", "market_shadow_lab.json"), ("WILD_61_160", "wild_market_lab.json"), ("MICRO_161_PLUS", "micro_market_lab.json"), ("LIVE_CFD", cp_mod.CFD_HIST_FILE)]:
            arr = json.load(open(fn_l, encoding="utf-8")) if os.path.exists(fn_l) else []
            closed = [x for x in arr if x.get("closed_final")]
            net_r = round(sum(float(x.get("res_r", 0)) - 0.07 for x in closed), 2)
            wr = round(sum(1 for x in closed if float(x.get("res_r", 0)) > 0) / max(1, len(closed)) * 100.0, 1)
            labs[k_l] = {"total": len(arr), "closed": len(closed), "wr": wr, "net_r": net_r}
        wd_data = json.load(open("module_heartbeats.json", encoding="utf-8")) if os.path.exists("module_heartbeats.json") else {}
        return jsonify({
            "tuner": t_st, "btc": btc_lbl, "news": news,
            "labs": labs, "watchdog": wd_data, "risk": risk_data,
            "sessions": sam.compute_session_edge(),
            "brier": json.load(open("brier_calibration_state.json", encoding="utf-8")) if os.path.exists("brier_calibration_state.json") else {},
            "genesis": cp_mod.GENESIS_MACRO_DIRECTIVE,
            "holiday": json.load(open(os.path.expanduser("~/.ecosystem/holiday_regime.json"), encoding="utf-8")) if os.path.exists(os.path.expanduser("~/.ecosystem/holiday_regime.json")) else {},
            "tournament": (lambda td: {"leader": td.get("leader", "CHAMPION_LIVE"), "open_cnt": sum(len(v.get("open_positions", {})) for v in td.get("strategies", {}).values() if isinstance(v, dict))})(json.load(open("evolution_tournament.json", encoding="utf-8"))) if os.path.exists("evolution_tournament.json") else {},
            "positions": cp_mod.pf.load_positions() if hasattr(cp_mod, "pf") else [],
            "bus_stats": __import__("ecosystem_sqlite_bus").get_bus_stats(24) if os.path.exists("ecosystem_sqlite_bus.py") else [],
            "bus_recent": __import__("ecosystem_sqlite_bus").fetch_events(limit=4) if os.path.exists("ecosystem_sqlite_bus.py") else []
        })

    @app.route("/api/save_risk", methods=["POST"])
    def api_save_risk():
        """Zapisuje parametry zarzadzania depozytem i progi Safe-Lock z formularza Web UI."""
        payload = request.get_json(silent=True) or {}
        cap = float(payload.get("capital_usdt", 200.0))
        rpct = float(payload.get("risk_pct", 1.0))
        mdd = float(payload.get("max_drawdown_pct", 6.0))
        ok = rgm.save_risk_config({"capital_usdt": cap, "risk_pct": rpct, "max_drawdown_pct": mdd})
        return jsonify({"ok": ok, "config": rgm.load_risk_config()})

    @app.route("/api/web_planner_tm")
    def api_web_planner_tm():
        """Wylicza plan pozycji MTF oraz historyczny rozklad Time Machine."""
        sym = request.args.get("sym", "BTCUSDT").strip().upper()
        if not sym.endswith("USDT"):
            sym += "USDT"
        cap = max(10.0, float(request.args.get("cap", 200.0) or 200.0))
        rpct = max(0.1, min(10.0, float(request.args.get("rpct", 1.5) or 1.5)))
        mlev = max(1, min(100, int(float(request.args.get("lev", 10) or 10))))
        d1 = cp_mod.fetch_klines("BITGET", sym, "1d", 80)
        h4 = cp_mod.fetch_klines("BITGET", sym, "4h", 80)
        h1 = cp_mod.fetch_klines("BITGET", sym, "1h", 80)
        if not h1 or len(h1.get("c", [])) < 55:
            return jsonify({"ok": False, "error": f"Brak danych świec 1H dla {sym}"})
        c1 = h1["c"]
        price = float(c1[-1])
        td1 = cp_mod.get_trend(d1["c"]) if d1 and len(d1.get("c", [])) >= 55 else 0
        td4 = cp_mod.get_trend(h4["c"]) if h4 and len(h4.get("c", [])) >= 55 else 0
        td = cp_mod.get_trend(c1) or td4 or td1 or (1 if price >= c1[-6] else -1)
        side = "LONG" if td == 1 else "SHORT"
        atr_v = float(cp_mod.atr(h1["h"], h1["l"], c1)[-1] or (price * 0.01))
        level = max(h1["h"][-25:-1]) if td == 1 else min(h1["l"][-25:-1])
        dist_atr = round(((price - level) / atr_v) if td == 1 else ((level - price) / atr_v), 2)
        status = "TRIGGER" if dist_atr >= 0 else ("GOTOWY" if dist_atr >= -1.8 else "WAIT")
        stop_d = max(1.2 * atr_v, min(1.6 * atr_v, level * 0.022))
        stop = round(level - td * stop_d, 6)
        plan = cp_mod.pm.calc_bitbase_plan(level, stop, side, cap, max_lev=mlev, risk_pct=rpct, atr_value=atr_v)
        if not plan:
            plan = cp_mod.pm.calc_plan("BITGET", sym, cap, rpct, mlev, level, stop, side)
        if not plan:
            return jsonify({"ok": False, "error": "Nie udało się przeliczyć planu dla podanych parametrów"})
        tps = plan.get("targets") or plan.get("tp", [level, level, level])
        rows = []
        for fn in (cp_mod.CFD_HIST_FILE, "market_shadow_lab.json", "wild_market_lab.json"):
            if os.path.exists(fn):
                try:
                    rows.extend(json.load(open(fn, encoding="utf-8")))
                except Exception:
                    pass
        matched = sorted([
            round(float(r.get("res_r", 0)) - 0.07, 2)
            for r in rows
            if isinstance(r, dict) and r.get("closed_final") and str(r.get("side", "")).upper() == side
        ])
        n_m = len(matched)
        def _pct(arr, q):
            return arr[min(len(arr) - 1, max(0, int(len(arr) * q)))] if arr else 0.0
        tm_stats = {
            "n": n_m,
            "wr": round(sum(1 for x in matched if x > 0) / max(1, n_m) * 100.0, 1) if n_m else 0.0,
            "p10": _pct(matched, 0.10),
            "p25": _pct(matched, 0.25),
            "med": _pct(matched, 0.50),
            "p75": _pct(matched, 0.75),
            "p90": _pct(matched, 0.90),
        }
        sl_pct = plan.get("sl_pct", round(abs(level - stop) / max(1e-9, level) * 100.0, 2))
        margin = plan.get("margin", plan.get("rec_margin", 0.0))
        lev = plan.get("leverage", plan.get("rec_lev", 1))
        passed = bool(margin <= cap * 0.80 and sl_pct <= 3.8)
        mtf_lbl = f"{'▲' if td1==1 else ('▼' if td1==-1 else '•')}/{'▲' if td4==1 else ('▼' if td4==-1 else '•')}/{'▲' if td==1 else '▼'}"
        return jsonify({
            "ok": True,
            "symbol": sym,
            "side": side,
            "status": status,
            "mtf": mtf_lbl,
            "price": cp_mod.fmt_p(price).strip(),
            "entry": cp_mod.fmt_p(level).strip(),
            "stop": cp_mod.fmt_p(stop).strip(),
            "tp1": cp_mod.fmt_p(tps[0]).strip(),
            "tp2": cp_mod.fmt_p(tps[1]).strip(),
            "tp3": cp_mod.fmt_p(tps[2]).strip(),
            "dist_atr": dist_atr,
            "sl_pct": sl_pct,
            "qty": plan.get("qty", 0),
            "lev": lev,
            "margin": margin,
            "risk_usdt": plan.get("risk_usdt", 0),
            "passed": passed,
            "checks": [f"Margin {margin}$ <= {round(cap*0.8,1)}$", f"SL {sl_pct}% <= 3.8%", f"Dźwignia {lev}x"],
            "tm": tm_stats,
        })

    @app.route("/api/web_audit_contract")
    def api_web_audit_contract():
        """Zwraca audyt bezpieczenstwa smart-kontraktu w formacie HTML."""
        return jsonify({"html": cam.audit_token_contract(request.args.get("sym", "RAVE"))})

    @app.route("/api/web_scan_cfd")
    def api_web_scan_cfd():
        """Uruchamia szybki skan par TOP-60 CFD z poziomu przegladarki."""
        syms, rules, hits = apm.get_cfd_top60_symbols(), cp_mod.load_settings().get("rules", {}), []
        with ThreadPoolExecutor(max_workers=12) as p:
            for h in p.map(lambda sm: cp_mod._scan_one_coin(("BITGET", sm, 1.0, rules, ["15m", "1h", "4h", "1d"], 1000.0, 1.5)), syms):
                if h and isinstance(h, dict) and h.get("win_prob", 0) >= 52: hits.append(h)
        hits.sort(key=lambda x: -x.get("win_prob", 0))
        return jsonify({"hits": hits})

    @app.route("/api/web_scan_pd")
    def api_web_scan_pd():
        """Uruchamia skaner 7 wzorcow Pump & Dump z poziomu przegladarki."""
        syms, hits = apm.get_all_futures_symbols(), []
        with ThreadPoolExecutor(max_workers=20) as p:
            for r in p.map(apm.scan_macro_pump_dump_coin, syms):
                if r: hits.append(r)
        hits.sort(key=lambda x: -x.get("win_prob", 0))
        return jsonify({"scanned": len(syms), "hits": hits})

    app.view_functions["index"] = lambda: HTML_UI


