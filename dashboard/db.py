import json
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).parent / "lab.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            user_id INTEGER PRIMARY KEY,
            current_flag INTEGER NOT NULL DEFAULT 1,
            flags_solved TEXT NOT NULL DEFAULT '[]',
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def create_user(username, password_hash):
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, time.strftime("%Y-%m-%d %H:%M:%S")),
        )
        user_id = cur.lastrowid
        conn.execute(
            "INSERT INTO progress (user_id, current_flag, flags_solved, updated_at) VALUES (?, 1, '[]', ?)",
            (user_id, time.strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_username(username):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row


def get_user_by_id(user_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return row


def get_progress(user_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM progress WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        return {"current_flag": 1, "flags_solved": []}
    return {
        "current_flag": row["current_flag"],
        "flags_solved": json.loads(row["flags_solved"]),
    }


def mark_flag_solved(user_id, flag_number, total_flags):
    progress = get_progress(user_id)
    if flag_number not in progress["flags_solved"]:
        progress["flags_solved"].append(flag_number)
    next_flag = flag_number + 1 if flag_number + 1 <= total_flags else flag_number
    conn = get_conn()
    conn.execute(
        "UPDATE progress SET current_flag = ?, flags_solved = ?, updated_at = ? WHERE user_id = ?",
        (next_flag, json.dumps(progress["flags_solved"]), time.strftime("%Y-%m-%d %H:%M:%S"), user_id),
    )
    conn.commit()
    conn.close()


def reset_progress(user_id):
    conn = get_conn()
    conn.execute(
        "UPDATE progress SET current_flag = 1, flags_solved = '[]', updated_at = ? WHERE user_id = ?",
        (time.strftime("%Y-%m-%d %H:%M:%S"), user_id),
    )
    conn.commit()
    conn.close()
