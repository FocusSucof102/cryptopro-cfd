"""Wspoldzielony kanal ostatnich alertow dla kokpitu NEXUS."""
import os, json
from datetime import datetime

FEED_FILE = os.path.join(os.path.expanduser("~"), ".ecosystem", "nexus_alerts_feed.json")

def publish_nexus_alert(project, title, detail, level="INFO"):
    """Zapisuje najnowszy alert z projektu do wspoldzielonej szyny NEXUS."""
    try:
        os.makedirs(os.path.dirname(FEED_FILE), exist_ok=True)
        rows = json.load(open(FEED_FILE, encoding="utf-8")) if os.path.exists(FEED_FILE) else []
        rows.append({"ts": datetime.now().strftime("%d.%m %H:%M"), "project": project.upper(), "title": title[:120], "detail": detail[:220], "level": level.upper()})
        json.dump(rows[-30:], open(FEED_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass


