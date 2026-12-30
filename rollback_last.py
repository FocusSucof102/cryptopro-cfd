#!/usr/bin/env python3
"""Natychmiastowy powrot (1s) do ostatniej stabilnej kopii sprzed wdrozenia."""
import os
import glob
import shutil
import subprocess

baks = sorted(glob.glob("archive_backups/*.predeploy.bak"), key=os.path.getmtime, reverse=True)
if not baks:
    print("ℹ️ Brak kopii zapasowych w archive_backups/")
    raise SystemExit(1)

latest_bak = baks[0]
target_name = os.path.basename(latest_bak).replace(".predeploy.bak", "")
shutil.copy2(latest_bak, target_name)
subprocess.run("tmux kill-session -t cryptopro 2>/dev/null; pkill -9 -f 'crypto_pro.py' 2>/dev/null; sleep 2; tmux new-session -d -s cryptopro 'cd ~/cryptopro-cfd && python3 crypto_pro.py'", shell=True)
print(f"⏪ PRZYWRÓCONO POPRZEDNIĄ STABILNĄ WERSJĘ: {target_name} (z {latest_bak})")


