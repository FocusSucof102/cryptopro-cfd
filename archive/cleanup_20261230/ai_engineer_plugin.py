"""Wtyczka obslugujaca przycisk Autonomicznego Inzyniera AI w Telegramie bez edycji rdzenia."""
import subprocess
import sys
import crypto_pro as cp

def on_tg_button(cb, cid, tok):
    """Uruchamia natychmiastowy audyt i samonaprawe Inzyniera AI po kliknieciu w Telegramie."""
    if cb == "run_ai_engineer_now":
        cp.send_telegram("🤖🛠️ <b>Inżynier AI rozpoczął pełny audyt kodu, testów i logów runtime...</b>")
        res = subprocess.run([sys.executable, "auto_ai_engineer.py", "--once"], capture_output=True, text=True)
        tail = "\n".join((res.stdout or res.stderr).strip().splitlines()[-4:])
        cp.send_telegram(f"✅ <b>Meldunek Inżyniera AI:</b>\n<code>{tail}</code>")
        return True
    return False

