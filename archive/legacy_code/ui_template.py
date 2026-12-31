"""
Moduł: ui_template.py
Opis: Szablon interfejsu użytkownika z wyrównaną siatką lotnisk i kalendarza,
      przyciskiem czyszczenia kierunku (X) oraz dwoma niezależnymi przełącznikami języka.
"""
import json
from datetime import date
from config import KIERUNKI_Z_LOTNISKA
from geo_data import LOTNISKA_LISTA
from travel_assistant import UI_TLUMACZENIA, generuj_panel_asystenta_html, generuj_tlumacz_na_zywo_html

def opcje_miesiecy_html():
    d = date.today()
    nazwy = ["Sty","Lut","Mar","Kwi","Maj","Cze","Lip","Sie","Wrz","Paź","Lis","Gru"]
    return "".join([
        f"<label class='chk-grid'><input type='checkbox' value='{d.year+(d.month+i-1)//12}-{(d.month+i-1)%12+1:02d}' class='m-item' onchange='setMMode(\"CUSTOM\")'><span>{nazwy[(d.month+i-1)%12]} {d.year+(d.month+i-1)//12}</span></label>"
        for i in range(18)
    ])

def buduj_strone_glowna():
    lotniska_html = "".join([f"<label class='chk-grid'><input type='checkbox' value='{k}' {'checked' if k=='WRO' else ''} onchange='setAirPreset(\"CUSTOM\",null);odswiezKierunki()'><span>{n} (<b>{k}</b>)</span></label>" for k,n in LOTNISKA_LISTA])
    return """<!DOCTYPE html><html lang='pl'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>Skaner Podróży Pro — Zmiana A</title><style>
body{background:radial-gradient(circle at top,#161b22,#090c10);color:#e6edf3;font-family:system-ui,-apple-system,sans-serif;margin:10px;}
h1{font-size:1.15rem;background:linear-gradient(90deg,#58a6ff,#74c69d);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0;}
h2{font-size:1rem;margin-top:20px;border-bottom:1px solid #30363d;padding-bottom:5px;}
.panel{background:rgba(22,27,34,0.88);backdrop-filter:blur(10px);border:1px solid #30363d;border-radius:14px;padding:12px;margin-bottom:14px;}
.token-bar{background:#0d1117;border:1px solid #30363d;border-radius:8px;padding:8px 10px;margin-bottom:10px;font-size:0.78rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;}
.pill-row{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 8px 0;}
.pill{background:#161b22;color:#c9d1d9;border:1px solid #30363d;padding:7px 11px;border-radius:8px;font-size:0.78rem;font-weight:bold;cursor:pointer;}
.pill.active{background:#238636;color:#fff;border-color:#2ea043;box-shadow:0 0 10px rgba(46,160,67,0.4);}
details{background:#0d1117;border:1px solid #30363d;border-radius:8px;padding:7px 10px;margin-bottom:10px;}
summary{font-size:0.78rem;color:#58a6ff;cursor:pointer;font-weight:bold;}
.grid-check{display:grid;grid-template-columns:repeat(auto-fill,minmax(145px,1fr));gap:6px;margin-top:8px;}
.chk-grid{background:#161b22;border:1px solid #30363d;padding:6px 8px;border-radius:6px;font-size:0.75rem;display:flex;align-items:center;gap:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.chk-grid input{width:auto;margin:0;flex-shrink:0;}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin-bottom:10px;}
label{font-size:0.73rem;color:#8b949e;display:block;margin-bottom:3px;}
input,select{width:100%;box-sizing:border-box;background:#0d1117;color:#fff;border:1px solid #30363d;padding:7px;border-radius:8px;font-size:0.82rem;}
.dest-wrap{display:flex;gap:4px;align-items:center;}
.btn-x{background:#30363d;color:#fff;border:none;border-radius:8px;padding:7px 10px;font-weight:bold;cursor:pointer;flex-shrink:0;}
button.go{background:linear-gradient(135deg,#238636,#2ea043);color:#fff;border:none;padding:10px 18px;border-radius:8px;font-weight:bold;cursor:pointer;font-size:0.85rem;}
button.stop{background:linear-gradient(135deg,#da3633,#f85149);color:#fff;border:none;padding:10px 16px;border-radius:8px;font-weight:bold;cursor:pointer;font-size:0.85rem;}
button.sec{background:#1f6feb;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer;}
.p-wrap{background:#0d1117;border-radius:8px;height:10px;overflow:hidden;margin-top:8px;border:1px solid #30363d;}
.p-fill{background:linear-gradient(90deg,#1f6feb,#74c69d);height:100%;width:0%;transition:width 0.4s ease;}
.card{border-radius:12px;padding:10px;margin-bottom:12px;border:1px solid #30363d;}
.row-box{background:rgba(13,17,23,0.92);border:1px solid #21262d;border-radius:10px;padding:10px;margin-bottom:8px;}
.row-main{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}
.det-box{margin-top:8px;padding-top:8px;border-top:1px dashed #30363d;font-size:0.78rem;line-height:1.5;}
.btn{background:#238636;color:#fff;padding:5px 10px;border-radius:6px;text-decoration:none;font-weight:bold;font-size:0.75rem;display:inline-block;}
.warn{background:#ffd16622;color:#ffd166;padding:3px 6px;border-radius:5px;font-size:0.72rem;margin-top:4px;display:inline-block;}

body.theme-cyber{background:radial-gradient(circle at 20% 0%,#0b192c,#04070d 70%);color:#e0f7fa;}
body.theme-cyber .panel{background:rgba(10,22,40,0.85);border:1px solid #00e5ff44;box-shadow:0 0 20px rgba(0,229,255,0.12);}
body.theme-cyber .boarding-pass{background:linear-gradient(135deg,#0a1628,#070e1a);border:1px solid #00e5ff55;border-left:4px solid #00e5ff;position:relative;}
body.theme-cyber .pill.active,body.theme-cyber button.go{background:linear-gradient(135deg,#00b4d8,#0077b6);box-shadow:0 0 12px rgba(0,180,216,0.5);}
body.theme-light{background:#f0f4f8;color:#102a43;}
body.theme-light .panel,body.theme-light .boarding-pass,body.theme-light details{background:#ffffff;color:#102a43;border:1px solid #bcccdc;}
body.theme-light input,body.theme-light select,body.theme-light .chk-grid,body.theme-light .pill{background:#f8fafc;color:#102a43;border:1px solid #bcccdc;}
body.theme-light .pill.active{background:#1f6feb;color:#fff;}
</style></head><body class='theme-cyber'>
<div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:8px'>
  <h1 id='uiTitle'>✈️🚆 Skaner Podróży Pro</h1>
    <select id='themeSel' onchange='zmienStyl(this.value)' style='width:auto;padding:5px 8px;font-weight:bold'>
    <option value='theme-cyber'>🚀 Cyber HUD</option>
    <option value='theme-amoled'>🌑 AMOLED</option>
    <option value='theme-light'>☀️ Jasny</option>
  </select>
  <select id='langSel' onchange='zmienJezykUI(this.value)' style='width:auto;padding:5px 8px;font-weight:bold'>
    <option value='pl'>🇵🇱 Polski</option><option value='en'>🇬🇧 English</option>
    <option value='it'>🇮🇹 Italiano</option><option value='es'>🇪🇸 Español</option>
    <option value='de'>🇩🇪 Deutsch</option>
  </select>
</div>
<details style='margin-bottom:10px;border-color:#1f6feb'><summary id='uiAssistBtn' style='color:#74c69d'>🗣️ Asystent Trasy & Rozmówki (Etapy 1-5)</summary>
  <div style='margin-top:8px'>""" + generuj_tlumacz_na_zywo_html() + generuj_panel_asystenta_html() + """</div>
</details>
<div class='panel'>
  <div class='token-bar' id='tokenBar'>⏳ Sprawdzam saldo tokenów SerpApi...</div>
  <label id='lblAir'><b>1. Lotniska wylotu (Wrocław pierwszy):</b></label>
  <div class='pill-row' id='airPills'>
    <button type='button' id='pWro' class='pill active' onclick='setAirPreset("WRO",this)'>Tylko Wrocław (WRO)</button>
    <button type='button' id='pNear' class='pill' onclick='setAirPreset("NEAR",this)'>WRO + Berlin + Praga</button>
    <button type='button' id='pAllPl' class='pill' onclick='setAirPreset("ALL_PL",this)'>Cała Polska (15)</button>
  </div>
  <details><summary id='sumAir'>▼ Rozwiń pełną listę lotnisk</summary><div class='grid-check' id='lbox'>""" + lotniska_html + """</div></details>
  <label id='lblTime'><b>2. Zakres czasu:</b></label>
  <div class='pill-row' id='mPills'>
    <button type='button' id='p3m' class='pill active' onclick='setMPreset("3M",this)'>Najbliższe 3 mies.</button>
    <button type='button' id='p6m' class='pill' onclick='setMPreset("6M",this)'>Najbliższe 6 mies.</button>
    <button type='button' id='p18m' class='pill' onclick='setMPreset("ALL",this)'>Cały horyzont (18m)</button>
  </div>
  <details><summary id='sumCal'>▼ Rozwiń kalendarz miesięcy</summary><div class='grid-check' id='mbox'>""" + opcje_miesiecy_html() + """</div></details>
  <div class='grid'>
    <div><label id='lblMode'>Tryb wyjazdu</label><select id='tryb'><option value='3'>ALL (3-4 dni + CB + Robocze)</option><option value='1'>Wyjazd 3-4 dniowy</option><option value='2'>City Break bez noclegu</option></select></div>
    <div><label id='lblDest'>Miasto / Państwo</label><div class='dest-wrap'><input id='cel' list='kierunkiList' value='ALL' placeholder='Wybierz...'><button type='button' class='btn-x' onclick='wyczyscCel()'>✕</button></div><datalist id='kierunkiList'></datalist></div>
    <div><label id='lblStops'>Przesiadki lot</label><select id='stops'><option value='1'>Bezpośrednie</option><option value='2'>Max 1 przesiadka</option><option value='0'>Wszystkie</option></select></div>
    <div><label>Max 3-4 dni (zł)</label><input type='number' id='max_w' value='450'></div>
    <div><label>Max City Break (zł)</label><input type='number' id='max_cb' value='250'></div>
    <div><label>Max Robocze (zł)</label><input type='number' id='max_r' value='150'></div>
  </div>
  <label class='chk-grid' style='margin-bottom:10px;display:inline-flex'><input type='checkbox' id='ladowe' checked><span id='lblBus'>Pociągi i Autobusy z Wrocławia (PKP / FlixBus / KD)</span></label><br>
  <button type='button' id='btnStartSkan' class='go' onclick='startSkan()'>🔍 Szukaj połączeń</button> <button type='button' class='stop' onclick='stopSkan()'>⏹ Przerwij</button>
  <div style='margin-top:8px;font-size:0.8rem;color:#58a6ff' id='stat'>Gotowy.</div>
  <div class='p-wrap'><div class='p-fill' id='pFill'></div></div>
</div><div id='tabBar' style='display:none;gap:6px;flex-wrap:wrap;margin-bottom:10px'>
  <button type='button' class='pill active' onclick='filtrujSekcje("ALL",this)'>📋 Wszystkie</button>
  <button type='button' class='pill' onclick='filtrujSekcje("DLUGIE",this)'>✈️ Wyjazd 3-4 dni</button>
  <button type='button' class='pill' onclick='filtrujSekcje("CB",this)'>⚡ City Break</button>
  <button type='button' class='pill' onclick='filtrujSekcje("ROBOCZE",this)'>🔥 Dni Robocze</button>
</div><div id='wyniki'></div>"""

def buduj_skrypt_js():
    return """<script>
const UI_LANG = """ + json.dumps(UI_TLUMACZENIA, ensure_ascii=False) + """;
const MAPA_KIER = """ + json.dumps(KIERUNKI_Z_LOTNISKA, ensure_ascii=False) + """;
let ostatniaWersja = -1, mTryb = "3M";
function zmienStyl(cls){document.body.className=cls;}
function zmienJezykUI(lang){
  let t = UI_LANG[lang] || UI_LANG['pl'];
  document.getElementById('uiTitle').innerText = '✈️🚆 ' + t.title;
  document.getElementById('uiAssistBtn').innerText = t.assist_btn;
  document.getElementById('lblAir').innerHTML = '<b>' + t.lbl_air + '</b>';
  document.getElementById('pWro').innerText = t.p_wro;
  document.getElementById('pNear').innerText = t.p_near;
  document.getElementById('pAllPl').innerText = t.p_allpl;
  document.getElementById('sumAir').innerText = t.sum_air;
  document.getElementById('lblTime').innerHTML = '<b>' + t.lbl_time + '</b>';
  document.getElementById('p3m').innerText = t.p_3m;
  document.getElementById('p6m').innerText = t.p_6m;
  document.getElementById('p18m').innerText = t.p_18m;
  document.getElementById('sumCal').innerText = t.sum_cal;
  document.getElementById('lblMode').innerText = t.lbl_mode;
  document.getElementById('lblDest').innerText = t.lbl_dest;
  document.getElementById('lblStops').innerText = t.lbl_stops;
  document.getElementById('lblBus').innerText = t.lbl_bus;
  document.getElementById('btnStartSkan').innerText = t.search;
  document.querySelector('button.stop').innerText = t.stop;
}
function zmienJezykPomocy(lang){
  document.querySelectorAll('.lang-item').forEach(el => el.style.display = (el.getAttribute('data-lang') === lang) ? 'block' : 'none');
}
function wyczyscCel(){
  let el = document.getElementById('cel');
  el.value = ''; el.focus();
}
function sluchajRozmowy(kier){
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!SR) return alert('Twoja przeglądarka nie wspiera rozpoznawania mowy.');
  let obcy = document.getElementById('assistLangSel').value || 'en';
  let glosy = {'en':'en-US','it':'it-IT','es':'es-ES','de':'de-DE'};
  let rec = new SR(); rec.interimResults = false; rec.maxAlternatives = 1;
  rec.lang = (kier==='PL_TO_OBCY') ? 'pl-PL' : (glosy[obcy] || 'en-US');
  document.getElementById('liveChatBox').innerHTML = (kier==='PL_TO_OBCY') ? '🎙️ <b>Nagrywanie PL... Mów po polsku!</b>' : '🎙️ <b>Nagrywanie ' + obcy.toUpperCase() + '... Mów w języku obcym!</b>';
  rec.onresult = async (e) => {
    let tekst = e.results[0][0].transcript;
    let sl = (kier==='PL_TO_OBCY') ? 'pl' : obcy;
    let tl = (kier==='PL_TO_OBCY') ? obcy : 'pl';
    let r = await(await fetch('/tlumacz',{method:'POST',body:JSON.stringify({txt:tekst,sl:sl,tl:tl})})).json();
    document.getElementById('liveChatBox').innerHTML = `<div style='color:#8b949e;font-size:0.75rem'>Usłyszano: ${tekst}</div><div style='color:#74c69d;font-size:1rem;font-weight:bold;margin-top:3px'>${r.wynik}</div>`;
    mow(r.wynik, (kier==='PL_TO_OBCY') ? (glosy[obcy]||'en-US') : 'pl-PL');
  };
  rec.start();
}
function mow(txt, glos){
  if('speechSynthesis' in window){ window.speechSynthesis.cancel(); let u = new SpeechSynthesisUtterance(txt); u.lang = glos; u.rate = 0.92; window.speechSynthesis.speak(u); }
  else { alert(txt); }
}
function setAirPreset(mode, btn){
  if(btn){document.querySelectorAll('#airPills .pill').forEach(b=>b.classList.remove('active'));btn.classList.add('active');}
  if(mode==="CUSTOM"){document.querySelectorAll('#airPills .pill').forEach(b=>b.classList.remove('active'));return;}
  document.querySelectorAll('#lbox input').forEach((e,i)=>e.checked=(mode==="WRO"?e.value==="WRO":(mode==="NEAR"?["WRO","BER","PRG"].includes(e.value):i<15)));
  odswiezKierunki();
}
function setMPreset(mode, btn){
  mTryb = mode; document.querySelectorAll('#mPills .pill').forEach(b=>b.classList.remove('active')); if(btn) btn.classList.add('active');
  document.querySelectorAll('.m-item').forEach((el,idx)=>el.checked=(mode==="3M"?idx<3:(mode==="6M"?idx<6:false)));
}
function setMMode(mode){mTryb=mode;document.querySelectorAll('#mPills .pill').forEach(b=>b.classList.remove('active'));}
function odswiezKierunki(){
  let wyb=[...document.querySelectorAll('#lbox input:checked')].map(e=>e.value), zbior=new Set(['ALL']);
  wyb.forEach(k=>(MAPA_KIER[k]||[]).forEach(c=>zbior.add(c)));
  document.getElementById('kierunkiList').innerHTML=[...zbior].map(c=>`<option value='${c}'>`).join('');
}
function toggleDet(id){let el=document.getElementById('det_'+id);el.style.display=el.style.display==='none'?'block':'none';}
async function dociagnijGodz(uid,st,kod,w,p,gw,gp,stops){
  document.getElementById('godz_'+uid).innerHTML='⏳ Pobieram godziny z API...';
  let r=await(await fetch('/godz',{method:'POST',body:JSON.stringify({st,kod,w,p,gw,gp,stops})})).json();
  document.getElementById('godz_'+uid).innerHTML=r.ok?`<b>✈️ TAM:</b> ${r.gt} &nbsp;|&nbsp; <b>POWRÓT:</b> ${r.gp} (bilet: ${r.cena} zł)`:'⚠️ Brak szczegółów w API.';
}
async function startSkan(){
  let lotniska=[...document.querySelectorAll('#lbox input:checked')].map(e=>e.value);
  let miesiace=(mTryb==="ALL")?["ALL"]:[...document.querySelectorAll('.m-item:checked')].map(e=>e.value);
  let celVal=document.getElementById('cel').value.trim() || 'ALL';
  let dane={lotniska,miesiace,tryb:document.getElementById('tryb').value,cel:celVal,stops:document.getElementById('stops').value,max_w:document.getElementById('max_w').value,max_cb:document.getElementById('max_cb').value,max_r:document.getElementById('max_r').value,ladowe:document.getElementById('ladowe').checked};
  await fetch('/szukaj',{method:'POST',body:JSON.stringify(dane)});
}
async function stopSkan(){await fetch('/stop',{method:'POST'});}
async function ladujTokeny(){
  let t=await(await fetch('/tokeny')).json();
  document.getElementById('tokenBar').innerHTML=t.ok?`<span>📊 <b>Kredyty API:</b> pozostało <b>${t.pozostalo}</b> / ${t.limit}</span><span>🤖 Automat: <b>${t.pula_automat}</b> | 🙋 Rezerwa ręczna: <b>${t.rezerwa_reczna}</b></span>`:'⚠️ Brak połączenia z API';
}
setMPreset("3M", document.querySelector('#mPills .pill')); odswiezKierunki(); ladujTokeny();
setInterval(async()=>{
  let r=await(await fetch('/status')).json();
  document.getElementById('stat').innerText=r.postep; document.getElementById('pFill').style.width=r.procent+'%';
  function filtrujSekcje(kat, btn){
        document.querySelectorAll('#tabBar .pill').forEach(b => b.classList.remove('active'));
        if(btn) btn.classList.add('active');
        document.querySelectorAll('.sekcja-box').forEach(s => {
            s.style.display = (kat === 'ALL' || s.getAttribute('data-sek') === kat) ? 'block' : 'none';
        });
    }
if(r.wersja !== ostatniaWersja){ostatniaWersja=r.wersja;document.getElementById('wyniki').innerHTML=r.html;document.getElementById('tabBar').style.display='flex';ladujTokeny();}
},1500);

window.filtrujSekcje = function(kat, btn){
    document.querySelectorAll('#tabBar .pill').forEach(function(b){ b.classList.remove('active'); });
    if(btn){ btn.classList.add('active'); }
    document.querySelectorAll('.sekcja-box').forEach(function(s){
        var ds = s.getAttribute('data-sek');
        s.style.display = (kat === 'ALL' || ds === kat) ? 'block' : 'none';
    });
};

window.pobierzICS = function(tytul, startD, endD, opis){
    var s = startD.replace(/-/g, '');
    var e = endD.replace(/-/g, '');
    var nl = String.fromCharCode(13, 10);
    var ics = 'BEGIN:VCALENDAR' + nl + 'VERSION:2.0' + nl + 'PRODID:-//SkanerPro//PL' + nl +
              'BEGIN:VEVENT' + nl + 'DTSTART;VALUE=DATE:' + s + nl + 'DTEND;VALUE=DATE:' + e + nl +
              'SUMMARY:' + tytul + nl + 'DESCRIPTION:' + opis + nl + 'END:VEVENT' + nl + 'END:VCALENDAR';
    var blob = new Blob([ics], {type: 'text/calendar;charset=utf-8'});
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'wyjazd_' + startD + '.ics';
    a.click();
};
window.onerror = function(msg, url, line){
    var b = document.createElement('div');
    b.style = 'background:#da3633;color:#fff;padding:8px;font-weight:bold;position:fixed;top:0;left:0;right:0;z-index:9999';
    b.innerText = '⚠️ Błąd JS (linia ' + line + '): ' + msg;
    document.body.prepend(b);
};

window.odswiezBudzet = function(){
    var unl = document.getElementById('odblokujRezerwe') && document.getElementById('odblokujRezerwe').checked ? 1 : 0;
    fetch('/api/budzet?unlock=' + unl).then(r => r.json()).then(d => {
        var el = document.getElementById('pulaEtykieta');
        if(el) el.innerText = d.etykieta;
        window._wolneTokeny = d.wolne;
    });
};
setTimeout(window.odswiezBudzet, 400);
</script></body></html>"""

STRONA_GLOWNA = buduj_strone_glowna() + buduj_skrypt_js()


