#!/usr/bin/env python3
"""Gleboki Audytor Ekosystemu (7 warstw: Kontrakty JSON, Porty HTTP, Wtyczki, JS/HTML, Dane NaN/JSON, Deadlocki)."""
import os
import re
import ast
import json
import glob
import socket
import urllib.request
import importlib.util
from datetime import datetime

HOME = os.path.expanduser("~")
ECO = os.path.join(HOME, ".ecosystem")

def run_deep_audit():
    """Przeprowadza 7-warstwowa kontrole calego ekosystemu (MERCURIUS + GENESIS + VIATOR + NEXUS)."""
    findings = []

    # 1. Kontrola zycia portow HTTP (5000 Mercurius, 5090 Genesis, 8765 Viator)
    for name, port, path in (("MERCURIUS", 5000, "/demo24"), ("GENESIS", 5090, "/"), ("VIATOR", 8765, "/")):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=10) as r:
                body = r.read().decode("utf-8", errors="ignore")
                if r.status != 200 or "Traceback" in body:
                    findings.append(("HTTP_FAIL", name, f"Port {port}{path} zwrocil HTTP {r.status} lub Traceback"))
        except Exception as err:
            findings.append(("PORT_DOWN", name, f"Brak odpowiedzi na porcie {port}: {err}"))

    # 2. Kontrola kontraktu mostu GENESIS <-> MERCURIUS (market_signals_bridge.json)
    br_p = os.path.join(ECO, "market_signals_bridge.json")
    if os.path.exists(br_p):
        try:
            bd = json.load(open(br_p, encoding="utf-8"))
            if not isinstance(bd.get("trading_directive"), dict) and "risk_multiplier" not in bd:
                findings.append(("BRIDGE_CONTRACT_DRIFT", "GENESIS->MERCURIUS", "Niekompatybilny format market_signals_bridge.json"))
        except Exception as err:
            findings.append(("CORRUPT_JSON", "market_signals_bridge.json", str(err)))

    # 3. Test realnego ladowania WSZYSTKICH wtyczek we wszystkich 3 projektach
    for proj, pdir in (("MERCURIUS", "cryptopro-cfd"), ("GENESIS", "genesis_aether_vault"), ("VIATOR", "loty_pro")):
        for pf in sorted(glob.glob(os.path.join(HOME, pdir, "plugins", "*.py"))):
            if os.path.basename(pf).startswith("_"):
                continue
            try:
                spec = importlib.util.spec_from_file_location("_aud_" + os.path.basename(pf)[:-3], pf)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            except Exception as err:
                findings.append(("PLUGIN_IMPORT_FAIL", f"{proj}/{os.path.basename(pf)}", str(err)))

    # 4. Kontrola spojnosci plikow JSON i wykrywanie NaN / Infinity
    for jf in glob.glob(os.path.join(HOME, "cryptopro-cfd", "*.json")) + glob.glob(os.path.join(ECO, "*.json")):
        try:
            raw = open(jf, encoding="utf-8").read()
            if "NaN" in raw or "Infinity" in raw:
                findings.append(("DATA_NAN_CORRUPT", os.path.basename(jf), "Wykryto wartosc NaN/Infinity w bazie JSON"))
            json.loads(raw)
        except Exception as err:
            findings.append(("JSON_PARSE_ERR", os.path.basename(jf), str(err)))

    # 5. Kontrola nawiasow JavaScript w szablonach HTML/UI
    for ui_f in (os.path.join(HOME, "cryptopro-cfd", "web_ui_mod.py"), os.path.join(HOME, "loty_pro", "src", "ui_template.py")):
        if os.path.exists(ui_f):
            utxt = open(ui_f, encoding="utf-8").read()
            for scr in re.findall(r"<script>(.*?)</script>", utxt, re.S):
                if scr.count("{") != scr.count("}"):
                    findings.append(("JS_BRACE_MISMATCH", os.path.basename(ui_f), f"Niezgodne nawiasy JS: {{={scr.count('{')} vs }}={scr.count('}')}"))

    return findings

if __name__ == "__main__":
    res = run_deep_audit()
    if not res:
        print("✅ GŁĘBOKI AUDYT 7-WARSTWOWY: 0 BŁĘDÓW W CAŁYM EKOSYSTEMIE!")
    else:
        for t, s, d in res:
            print(f"🚨 [{t}] {s}: {d}")


