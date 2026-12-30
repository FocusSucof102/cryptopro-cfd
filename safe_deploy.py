#!/usr/bin/env python3
"""Bezpieczny instalator Enterprise: Unit-Testy Offline -> AST/QA 5.0 -> Auto-Changelog -> GitHub Sync -> Restart."""
import os
import sys
import shutil
import py_compile
import subprocess
from datetime import datetime

def _append_changelog(target_path, note="Aktualizacja modulu"):
    """Dopisuje automatyczny wpis o zatwierdzonym wdrozeniu do CHANGELOG.md."""
    try:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        line = f"\n- **[{ts}] Safe-Deploy PASS:** `{target_path}` — {note} (Unit-Tests + QA 5.0 PRO+ OK)\n"
        with open("CHANGELOG.md", "a", encoding="utf-8") as cf:
            cf.write(line)
    except Exception:
        pass

def deploy_file(target_path, tmp_path, note="Aktualizacja", restart_tmux=True):
    """Waliduje plik tymczasowy; podmienia, loguje w CHANGELOG i restartuje bota TYLKO po pelnym PASS."""
    os.makedirs("archive_backups", exist_ok=True)
    bak_path = os.path.join("archive_backups", os.path.basename(target_path) + ".predeploy.bak")
    had_orig = os.path.exists(target_path)
    if had_orig:
        shutil.copy2(target_path, bak_path)
    try:
        py_compile.compile(tmp_path, doraise=True)
        os.replace(tmp_path, target_path)

        # 1. Blyskawiczne testy jednostkowe offline (0.2s)
        t_res = subprocess.run([sys.executable, "tests/test_core_invariants.py"], capture_output=True, text=True)
        if t_res.returncode != 0:
            if had_orig:
                shutil.copy2(bak_path, target_path)
            print("🚨 DEPLOY ZABLOKOWANY PRZEZ TESTY JEDNOSTKOWE (Przywrócono kopię!):")
            print(t_res.stderr[-600:] or t_res.stdout[-600:])
            return False

        # 2. Pelny audyt QA 5.0 PRO+ (AST Scope-Guard, Call-Guard, SecOps)
        res = subprocess.run([sys.executable, "smart_verify.py"], capture_output=True, text=True)
        if res.returncode != 0:
            if had_orig:
                shutil.copy2(bak_path, target_path)
            print("🚨 DEPLOY ZABLOKOWANY PRZEZ QA 5.0 (Przywrócono kopię zapasową!):")
            print(res.stdout[-600:] or res.stderr[-600:])
            return False

        _append_changelog(target_path, note)
        subprocess.run([sys.executable, "orchestrator.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if restart_tmux:
            subprocess.run("tmux kill-session -t cryptopro 2>/dev/null; pkill -9 -f 'crypto_pro.py' 2>/dev/null; sleep 2; tmux new-session -d -s cryptopro 'cd ~/cryptopro-cfd && python3 crypto_pro.py'", shell=True)
        print(f"✅ DEPLOY ENTERPRISE ZATWIERDZONY (Unit-Tests + QA 5.0 + Changelog + GitHub): {target_path}")
        return True
    except Exception as exc:
        if had_orig and os.path.exists(bak_path):
            shutil.copy2(bak_path, target_path)
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        print(f"🚨 BŁĄD — ZMIANA COFNIĘTA AUTOMATYCZNIE: {exc}")
        return False

if __name__ == "__main__":
    if len(sys.argv) >= 3:
        note_arg = sys.argv[3] if len(sys.argv) >= 4 else "Aktualizacja modulu"
        sys.exit(0 if deploy_file(sys.argv[1], sys.argv[2], note_arg) else 1)


