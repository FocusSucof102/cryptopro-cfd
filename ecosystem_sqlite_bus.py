"""Wspoldzielona szyna danych SQLite (WAL mode) dla calego ekosystemu."""
import json
import os
import sqlite3
import time

DB_PATH = os.path.expanduser("~/.ecosystem/ecosystem_bus.db")

def _get_conn():
    """Otwiera polaczenie SQLite z trybem WAL i bezpiecznym timeoutem."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS bus_events ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "ts REAL NOT NULL, "
        "source TEXT NOT NULL, "
        "topic TEXT NOT NULL, "
        "payload TEXT NOT NULL)"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_topic_ts ON bus_events(topic, ts);")
    return conn

def publish_event(source, topic, payload):
    """Zapisuje zdarzenie atomowo do szyny SQLite i utrzymuje limit 5000 wpisow."""
    raw = json.dumps(payload, ensure_ascii=False) if not isinstance(payload, str) else payload
    with _get_conn() as conn:
        conn.execute("INSERT INTO bus_events (ts, source, topic, payload) VALUES (?, ?, ?, ?)", (time.time(), source, topic, raw))
        conn.execute("DELETE FROM bus_events WHERE id NOT IN (SELECT id FROM bus_events ORDER BY id DESC LIMIT 5000)")

def fetch_events(topic=None, limit=50):
    """Pobiera najnowsze zdarzenia z szyny SQLite (opcjonalnie filtrujac po temacie)."""
    with _get_conn() as conn:
        if topic:
            rows = conn.execute("SELECT id, ts, source, topic, payload FROM bus_events WHERE topic=? ORDER BY id DESC LIMIT ?", (topic, limit)).fetchall()
        else:
            rows = conn.execute("SELECT id, ts, source, topic, payload FROM bus_events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for rid, rts, rsrc, rtop, rpay in rows:
        try:
            data = json.loads(rpay)
        except Exception:
            data = rpay
        out.append({"id": rid, "ts": rts, "source": rsrc, "topic": rtop, "payload": data})
    return out

def get_bus_stats(hours=24):
    """Zwraca zagregowane statystyki zdarzen SQLite z ostatnich N godzin wg zrodla i tematu."""
    cutoff = time.time() - (hours * 3600.0)
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT source, topic, COUNT(*) FROM bus_events WHERE ts >= ? GROUP BY source, topic ORDER BY COUNT(*) DESC",
            (cutoff,)
        ).fetchall()
    return [{"source": s, "topic": t, "count": c} for s, t, c in rows]


