"""Cross-process listener/shell broker.

Every /terminal tab the dashboard opens forks its own OS process running
aws_simulation_lab_1.py (see dashboard/app.py's pty.fork()), so two tabs
have two completely separate Python interpreters and two separate STATE
dicts in memory - one process has no way to see into the other's memory.

That's exactly why, for real, you need two terminals for a reverse shell:
one to listen, one to trigger the callback. To model that honestly here,
both processes talk through this tiny SQLite file instead of shared
memory - the same trick two real terminals use the real network for.

Everything is scoped by AWS_LAB_USER_ID (set by dashboard/app.py when it
forks the process) so one student's listener can never catch another
student's reverse shell.
"""

import os
import sqlite3
import time
from pathlib import Path

USER_ID = os.environ.get("AWS_LAB_USER_ID", "default")

_DB_PATH = Path(__file__).resolve().parent.parent / "broker.db"


def _conn():
    conn = sqlite3.connect(_DB_PATH, timeout=5)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS listeners ("
        " user_id TEXT NOT NULL, port INTEGER NOT NULL, started_at REAL NOT NULL,"
        " PRIMARY KEY (user_id, port))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS shells ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, port INTEGER NOT NULL,"
        " source_host TEXT NOT NULL, source_ip TEXT NOT NULL, created_at REAL NOT NULL)"
    )
    return conn


def register_listener(port):
    """Called by `nc -lvnp <port>` in the listening terminal."""
    with _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO listeners (user_id, port, started_at) VALUES (?, ?, ?)",
            (USER_ID, port, time.time()),
        )


def unregister_listener(port):
    """Called when the listener exits (shell caught, or Ctrl+C)."""
    with _conn() as c:
        c.execute("DELETE FROM listeners WHERE user_id=? AND port=?", (USER_ID, port))


def is_listening(port):
    """Checked by the curl-injection side before it bothers 'sending' a shell."""
    with _conn() as c:
        row = c.execute(
            "SELECT 1 FROM listeners WHERE user_id=? AND port=?", (USER_ID, port)
        ).fetchone()
    return row is not None


def push_shell(port, source_host, source_ip):
    """Called by the curl-injection terminal once a reverse-shell one-liner
    actually matches a live listener. Doesn't switch anything in THIS
    process - the listening terminal picks it up and switches itself."""
    with _conn() as c:
        c.execute(
            "INSERT INTO shells (user_id, port, source_host, source_ip, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (USER_ID, port, source_host, source_ip, time.time()),
        )


def poll_shell(port):
    """Called in a loop by the listening terminal. Pops (and deletes) one
    pending shell for this user+port if one has arrived, else None."""
    with _conn() as c:
        row = c.execute(
            "SELECT id, source_host, source_ip FROM shells WHERE user_id=? AND port=? "
            "ORDER BY id LIMIT 1",
            (USER_ID, port),
        ).fetchone()
        if not row:
            return None
        c.execute("DELETE FROM shells WHERE id=?", (row[0],))
        return row[1], row[2]
