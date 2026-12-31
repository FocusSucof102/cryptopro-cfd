"""Wtyczka komend tekstowych Telegrama (/raport, /ranking, /inzynier) bez modyfikacji rdzenia."""
import subprocess
import sys
import crypto_pro as cp
import demo_sim_mod as ds24
import token_predictability_mod as tpm

def on_tg_command(cmd, args, cid, tok):
    """Obsluguje rozszerzone komendy tekstowe z Telegrama."""
    if cmd == "/raport":
        cp.send_telegram(ds24.get_full_paper_learning_report())
        return True
    if cmd == "/ranking":
        top = tpm.get_top_predictable_symbols(12)
        txt = "🏆 <b>TOP 12 NAJBARDZIEJ PRZEWIDYWALNYCH PAR (365D):</b>\n" + "\n".join(f"{i}. <code>{s}</code>" for i, s in enumerate(top, 1)) if top else "⏳ Rejestr w trakcie budowy."
        cp.send_telegram(txt)
        return True
    if cmd == "/inzynier":
        cp.send_telegram("🤖🛠️ <b>Inżynier AI uruchamia przegląd kodu i testów...</b>")
        res = subprocess.run([sys.executable, "auto_ai_engineer.py", "--once"], capture_output=True, text=True)
        tail = "\n".join((res.stdout or res.stderr).strip().splitlines()[-3:])
        cp.send_telegram(f"✅ <b>Status Inżyniera AI:</b>\n<code>{tail}</code>")
        return True
    return False

