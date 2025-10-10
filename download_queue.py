"""Lightweight SQLite-backed persistent download queue used by batch_generate and a background worker.

Schema: download_queue(id INTEGER PRIMARY KEY, video_id TEXT, video_url TEXT, local_path TEXT, status TEXT,
                         attempts INTEGER, max_attempts INTEGER, last_error TEXT, created_at INTEGER, updated_at INTEGER)

Status: pending, in_progress, done, failed
"""
import sqlite3
import time
from typing import Optional, Dict

DEFAULT_DB = 'download_queue.db'

# Sequence allocation table: stores reserved seq numbers per (lang, chapter)
# Schema: seq_alloc(id INTEGER PRIMARY KEY AUTOINCREMENT, lang TEXT NOT NULL, chapter INTEGER NOT NULL, seq INTEGER NOT NULL, reserved_at INTEGER NOT NULL)

def init_db(db_path: str = DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS download_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT,
                video_url TEXT NOT NULL,
                local_path TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 3,
                last_error TEXT,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            )
        ''')
        conn.commit()
    finally:
        conn.close()

    # also create seq allocation table
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS seq_alloc (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lang TEXT NOT NULL,
                chapter INTEGER NOT NULL,
                seq INTEGER NOT NULL,
                reserved_at INTEGER NOT NULL,
                UNIQUE(lang, chapter, seq)
            )
        ''')
        conn.commit()
    finally:
        conn.close()


def enqueue(video_url: str, local_path: str, video_id: Optional[str] = None, db_path: str = DEFAULT_DB, max_attempts: int = 3) -> int:
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        now = int(time.time())
        cur = conn.cursor()
        cur.execute('''INSERT INTO download_queue (video_id, video_url, local_path, status, attempts, max_attempts, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)''',
                    (video_id, video_url, local_path, 'pending', 0, max_attempts, now, now))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_next(db_path: str = DEFAULT_DB) -> Optional[Dict]:
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        # select next pending with lowest created_at
        cur.execute("SELECT id, video_id, video_url, local_path, attempts, max_attempts FROM download_queue WHERE status='pending' OR (status='failed' AND attempts<max_attempts) ORDER BY created_at ASC LIMIT 1")
        row = cur.fetchone()
        if not row:
            return None
        return {
            'id': row[0],
            'video_id': row[1],
            'video_url': row[2],
            'local_path': row[3],
            'attempts': row[4],
            'max_attempts': row[5]
        }
    finally:
        conn.close()


def mark_in_progress(task_id: int, db_path: str = DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    try:
        now = int(time.time())
        cur = conn.cursor()
        cur.execute('UPDATE download_queue SET status=?, updated_at=? WHERE id=?', ('in_progress', now, task_id))
        conn.commit()
    finally:
        conn.close()


def mark_done(task_id: int, db_path: str = DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    try:
        now = int(time.time())
        cur = conn.cursor()
        cur.execute('UPDATE download_queue SET status=?, updated_at=? WHERE id=?', ('done', now, task_id))
        conn.commit()
    finally:
        conn.close()


def mark_failed(task_id: int, error_text: str, db_path: str = DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    try:
        now = int(time.time())
        cur = conn.cursor()
        cur.execute('UPDATE download_queue SET status=?, attempts=attempts+1, last_error=?, updated_at=? WHERE id=?', ('failed', error_text, now, task_id))
        conn.commit()
    finally:
        conn.close()


def list_tasks(limit: int = 100, db_path: str = DEFAULT_DB):
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute('''SELECT id, video_id, video_url, local_path, status, attempts, max_attempts, last_error, created_at, updated_at FROM download_queue ORDER BY created_at DESC LIMIT ?''', (limit,))
        rows = cur.fetchall()
        keys = ['id','video_id','video_url','local_path','status','attempts','max_attempts','last_error','created_at','updated_at']
        res = [dict(zip(keys, r)) for r in rows]
        return res
    finally:
        conn.close()


def reserve_seq(lang: str, chapter: int, db_path: str = DEFAULT_DB) -> int:
    """Reserve and return the next available seq integer for (lang, chapter).

    This function is atomic using SQLite: it will insert a new seq row with
    the next candidate seq not already present.
    """
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        now = int(time.time())
        # find max existing seq for this lang/chapter
        cur.execute('SELECT MAX(seq) FROM seq_alloc WHERE lang=? AND chapter=?', (lang, chapter))
        row = cur.fetchone()
        start = (row[0] or 0) + 1
        # but ensure we don't collide with existing files on disk is caller's responsibility
        # try to insert; if UNIQUE constraint fails, increment and retry (loop)
        candidate = start
        while True:
            try:
                cur.execute('INSERT INTO seq_alloc (lang, chapter, seq, reserved_at) VALUES (?,?,?,?)', (lang, chapter, candidate, now))
                conn.commit()
                return candidate
            except sqlite3.IntegrityError:
                candidate += 1
                continue
    finally:
        conn.close()


def reserve_specific_seq(lang: str, chapter: int, seq: int, db_path: str = DEFAULT_DB) -> bool:
    """Attempt to reserve a specific seq for (lang, chapter). Returns True if reserved, False if already taken."""
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        now = int(time.time())
        try:
            cur.execute('INSERT INTO seq_alloc (lang, chapter, seq, reserved_at) VALUES (?,?,?,?)', (lang, chapter, seq, now))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    finally:
        conn.close()


def unreserve_seq(lang: str, chapter: int, seq: int, db_path: str = DEFAULT_DB):
    """Remove a previously reserved seq (best-effort)."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute('DELETE FROM seq_alloc WHERE lang=? AND chapter=? AND seq=?', (lang, chapter, seq))
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def get_allocated_seqs(lang: str = None, chapter: int = None, db_path: str = DEFAULT_DB):
    """Return allocated seqs as a dict keyed by 'lang:chapter' -> [seqs]

    If lang and chapter provided, returns list of seqs for that pair.
    """
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        if lang is not None and chapter is not None:
            cur.execute('SELECT seq FROM seq_alloc WHERE lang=? AND chapter=? ORDER BY seq ASC', (lang, chapter))
            rows = cur.fetchall()
            return [r[0] for r in rows]
        else:
            cur.execute('SELECT lang, chapter, seq FROM seq_alloc ORDER BY lang, chapter, seq')
            rows = cur.fetchall()
            out = {}
            for lg, ch, s in rows:
                key = f"{lg}:{ch}"
                out.setdefault(key, []).append(s)
            return out
    finally:
        conn.close()


def cancel_task(task_id: int, db_path: str = DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        now = int(time.time())
        cur.execute('UPDATE download_queue SET status=?, updated_at=? WHERE id=? AND status!=? ', ('failed', now, task_id, 'done'))
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def retry_task(task_id: int, db_path: str = DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        now = int(time.time())
        # reset attempts and status to pending
        cur.execute('UPDATE download_queue SET status=?, attempts=0, last_error=NULL, updated_at=? WHERE id=?', ('pending', now, task_id))
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()
