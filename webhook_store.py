import sqlite3
import threading
from typing import Optional, Dict, Any

DB_PATH = "webhook_events.db"
_init_lock = threading.Lock()


def _get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _init_lock:
        conn = _get_conn()
        cur = conn.cursor()
        cur.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id TEXT,
            callback_id TEXT,
            event_type TEXT,
            status TEXT,
            video_url TEXT,
            meta TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        conn.commit()
        conn.close()

    # create an index to help idempotency checks
    conn = _get_conn()
    cur = conn.cursor()
    # create a non-unique index to help lookups; avoid UNIQUE constraint failures on existing data
    cur.execute("CREATE INDEX IF NOT EXISTS idx_events_video_cb ON events (video_id, callback_id)")
    conn.commit()
    conn.close()


def get_event_by_video_id(video_id: str):
    if not video_id:
        return None
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM events WHERE video_id=? ORDER BY id DESC LIMIT 1", (video_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def insert_event(event_type: str, event_data: Dict[str, Any]) -> int:
    """Insert event, but return existing event id if the same video_id / callback_id already recorded.

    This provides basic idempotency so repeated webhooks don't create duplicate processing.
    """
    conn = _get_conn()
    cur = conn.cursor()
    video_id = event_data.get("video_id")
    callback_id = event_data.get("callback_id")
    video_url = event_data.get("url") or event_data.get("video_url")
    meta = str(event_data)

    # If we already have a record for this video_id, return it (idempotent)
    if video_id:
        cur.execute("SELECT id, status FROM events WHERE video_id=? ORDER BY id DESC LIMIT 1", (video_id,))
        existing = cur.fetchone()
        if existing:
            rowid = existing[0]
            conn.close()
            return rowid

    try:
        cur.execute(
            "INSERT INTO events (video_id, callback_id, event_type, status, video_url, meta) VALUES (?, ?, ?, ?, ?, ?)",
            (video_id, callback_id, event_type, 'received', video_url, meta),
        )
        conn.commit()
        rowid = cur.lastrowid
    except Exception:
        # Fallback: try to look up an existing record (race-safe)
        cur.execute("SELECT id FROM events WHERE video_id=? OR callback_id=? ORDER BY id DESC LIMIT 1", (video_id, callback_id))
        r = cur.fetchone()
        rowid = r[0] if r else None
    finally:
        conn.close()

    return rowid


def update_event_status(event_id: int, status: str, video_url: Optional[str] = None) -> None:
    conn = _get_conn()
    cur = conn.cursor()
    if video_url is not None:
        cur.execute("UPDATE events SET status=?, video_url=? WHERE id=?", (status, video_url, event_id))
    else:
        cur.execute("UPDATE events SET status=? WHERE id=?", (status, event_id))
    conn.commit()
    conn.close()


def get_event(event_id: int) -> Optional[Dict[str, Any]]:
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM events WHERE id=?", (event_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None
