"""Wtyczka komend /soma, /energia oraz /bazy1m na Telegramie."""
import os, sys, json
import crypto_pro as cp

sys.path.insert(0, os.path.expanduser("~/omnia"))
from soma_chronos import record_soma_entry
from universal_codex_1m import audit_all_databases_1m, compute_thermodynamic_value

def on_tg_command(cmd, args, cid, tok):
    """Obsluguje /soma <energia 1-5> <mysl>, /energia oraz /bazy1m."""
    if cmd == "/soma":
        lvl = int(args[0]) if (args and args[0].isdigit()) else 4
        txt = " ".join(args[1:]) if (args and args[0].isdigit()) else (" ".join(args) or "Punkt kontrolny obserwatora")
        rec = record_soma_entry(lvl, txt)
        cp.send_telegram(f"🧬 <b>SOMA / CHRONOS (1M LAT)</b>\nZapisano refleksję (Energia: <b>{lvl}/5</b>):\n<i>„{txt}”</i>\n🔐 Pieczęć SHA3: <code>{rec['cryptographic_seal']['sha3_512'][:24]}...</code>")
        return True
    if cmd in ("/energia", "/waty"):
        th = compute_thermodynamic_value()
        cp.send_telegram(
            f"⚡ <b>EKONOMIA TERMODYNAMICZNA (J / MWh)</b>\n"
            f"• 1 BTC = <b>{th['btc_energy_equivalent']['mwh']} MWh</b> (<code>{th['btc_energy_equivalent']['gigajoules_gj']} GJ</code>)\n"
            f"• 1 oz Złota = <b>{th['gold_1oz_energy_equivalent']['gigajoules_gj']} GJ</b>\n"
            f"• Kotwica fizyczna: Wodór HI <code>1420.405 MHz</code> | Cez-133"
        )
        return True
    if cmd == "/exodus":
        from hermit_exodus import build_exodus_ark
        m = build_exodus_ark()
        cp.send_telegram(f"🦀 <b>HERMIT / EXODUS (ARKA 1M LAT)</b>\n• Wygenerowano kod C + Kodeks ASCII: <b>{m['codex_bytes']//1024} KB</b>\n• Stan nośnika: <b>{m['hardware_migration_status']}</b> ({m['storage_age_days']} dni)\n• Pieczęć SHA3: <code>{m['sha3_512_seal'][:24]}...</code>")
        return True
    if cmd == "/lex":
        from lex_civitas import run_lex_civitas_scan
        r = run_lex_civitas_scan()
        top_h = "\n".join(f"• {x}" for x in r["headlines"][:3]) or "Brak nowych nagłówków"
        cp.send_telegram(f"🏛️ <b>LEX / CIVITAS (PRAWO &amp; ETYKA AI)</b>\n• Indeks legislacyjny: <b>{r['index']}/100</b>\n{top_h}")
        return True
    if cmd == "/pakiet20y":
        from commercial_vault_20y import build_commercial_20y_dataset
        p = build_commercial_20y_dataset()
        cp.send_telegram(f"💎 <b>PAKIET KOMERCYJNY 20Y (2026–2046)</b>\n• Zweryfikowane rekordy WORM: <b>{p['total_verified_records']}</b>\n• Aktywne domeny: <b>{len(p['domains_breakdown'])}</b>\n• Certyfikat SHA3: <code>{p['dataset_sha3_512_certificate'][:24]}...</code>\n📁 Zapisano w <code>Download/OMNIA_COMMERCIAL_VAULT_20Y/</code>")
        return True
    if cmd in ("/ewolucja_slow", "/errata"):
        from semantic_drift_ledger import record_evolution_shift, auto_audit_semantic_and_physics_drift
        if len(args) >= 4:
            rec = record_evolution_shift(args[0], args[1], args[2], args[3], " ".join(args[4:]) or "Korekta / ewolucja reczna")
            cp.send_telegram(f"🧬 <b>ZAPISANO MUTACJĘ #{rec['seq']} ({rec['category']})</b>\n• <b>{rec['entity']}</b>: <code>{rec['lineage']['from']}</code> → <code>{rec['lineage']['to']}</code>\n• Powód: <i>{rec['reason']}</i>")
        else:
            st = auto_audit_semantic_and_physics_drift()
            cp.send_telegram(f"🧬 <b>STRAŻNIK EWOLUCJI POJĘĆ, WZORÓW I STAŁYCH</b>\n• Ogniwa w łańcuchu WORM: <b>{st['total_entries']}</b>\n• Użycie: <code>/ewolucja_slow WORD pisać pisać hubabuba Dryf po 1M lat</code>")
        return True
    if cmd == "/bazy1m":
        rep = audit_all_databases_1m()
        cp.send_telegram(
            f"🗄️ <b>AUDYT BAZ DANYCH (HORYZONT 1 000 000 LAT)</b>\n"
            f"• Wszystkich baz i rejestrów: <b>{rep['total_data_stores']}</b>\n"
            f"• Z pełnym opisem SI/1M: <b>{rep['self_describing_1m_ready']}</b>\n"
            f"• Do uzupełnienia słownikiem: <b>{rep['needs_semantic_header']}</b>"
        )
        return True
    return False
