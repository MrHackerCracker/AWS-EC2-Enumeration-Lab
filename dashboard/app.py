"""
Dashboard: the single entry point for the lab.

Handles login + saved progress, starts/stops the phase 1 target (flower shop
+ mock IMDS), gates the five flags one at a time, and bridges a websocket
terminal into phase2/aws_simulation_lab_1.py once flag 1 is solved.

Run via ../lab.py, not directly.
"""

import fcntl
import hashlib
import json
import os
import pty
import select
import signal
import struct
import subprocess
import sys
import termios
import threading
import time
from pathlib import Path

from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_sock import Sock
from werkzeug.security import generate_password_hash, check_password_hash

sys.path.insert(0, str(Path(__file__).parent))
import db

BASE_DIR = Path(__file__).parent.parent
CONFIG_DIR = BASE_DIR / "config"
PHASE1_SCRIPT = BASE_DIR / "phase1" / "run.py"
PHASE2_SCRIPT = BASE_DIR / "phase2" / "aws_simulation_lab_1.py"

app = Flask(__name__)
app.secret_key = os.environ.get("LAB_SECRET_KEY", "change-me-in-production-but-this-is-a-local-lab")
sock = Sock(app)

db.init_db()

with open(CONFIG_DIR / "settings.json") as f:
    SETTINGS = json.load(f)

with open(CONFIG_DIR / "flags.json") as f:
    FLAGS = json.load(f)

FLAG_KEYS = [k for k in FLAGS.keys() if k.startswith("flag_")]
FLAG_KEYS.sort(key=lambda k: int(k.split("_")[1]))
TOTAL_FLAGS = len(FLAG_KEYS)

# ---- phase 1 process management (single shared target, not per-user) -------

phase1_state = {"proc": None}
phase1_lock = threading.Lock()


def phase1_running():
    proc = phase1_state["proc"]
    return bool(proc and proc.poll() is None)


def start_phase1():
    with phase1_lock:
        if phase1_running():
            return True, "Phase 1 is already running."
        if not PHASE1_SCRIPT.exists():
            return False, f"{PHASE1_SCRIPT} not found. Place your phase 1 entry script there as run.py."
        cmd = [sys.executable, str(PHASE1_SCRIPT)]
        try:
            phase1_state["proc"] = subprocess.Popen(cmd, cwd=str(PHASE1_SCRIPT.parent))
        except Exception as e:
            return False, f"Failed to start phase 1: {e}"
        time.sleep(0.8)
        if not phase1_running():
            return False, "run.py exited immediately -- check the console lab.py was started from."
        return True, "Phase 1 is live."


def stop_phase1():
    with phase1_lock:
        proc = phase1_state["proc"]
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        phase1_state["proc"] = None
        return True, "Phase 1 stopped."


# ---- auth helpers ------------------------------------------------------

def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return db.get_user_by_id(uid)


def login_required(view):
    def wrapped(*args, **kwargs):
        if not current_user():
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


# ---- auth routes ---------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("dashboard_home"))
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            error = "Username and password are both required."
        elif len(password) < 6:
            error = "Password needs to be at least 6 characters."
        else:
            user_id = db.create_user(username, generate_password_hash(password))
            if user_id is None:
                error = "That username is already taken."
            else:
                session["user_id"] = user_id
                return redirect(url_for("dashboard_home"))
    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("dashboard_home"))
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.get_user_by_username(username)
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard_home"))
        error = "Incorrect username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---- dashboard -----------------------------------------------------------

@app.route("/")
@login_required
def dashboard_home():
    user = current_user()
    progress = db.get_progress(user["id"])
    flags_view = []
    for i, key in enumerate(FLAG_KEYS, start=1):
        flags_view.append({
            "number": i,
            "label": FLAGS[key]["label"],
            "solved": i in progress["flags_solved"],
            "active": i == progress["current_flag"],
            "locked": i > progress["current_flag"],
        })
    phase2_unlocked = 1 in progress["flags_solved"]
    lab_complete = len(progress["flags_solved"]) >= TOTAL_FLAGS
    return render_template(
        "dashboard.html",
        username=user["username"],
        flags=flags_view,
        current_flag=progress["current_flag"],
        phase1_running=phase1_running(),
        phase2_unlocked=phase2_unlocked,
        lab_complete=lab_complete,
        phase1_target_url=SETTINGS["phase1_target_url"],
        total_flags=TOTAL_FLAGS,
    )


@app.route("/lab/start", methods=["POST"])
@login_required
def lab_start():
    ok, message = start_phase1()
    return jsonify({"ok": ok, "message": message, "running": phase1_running()})


@app.route("/lab/stop", methods=["POST"])
@login_required
def lab_stop():
    ok, message = stop_phase1()
    return jsonify({"ok": ok, "message": message, "running": phase1_running()})


@app.route("/lab/status")
@login_required
def lab_status():
    return jsonify({"running": phase1_running()})


@app.route("/flag/submit", methods=["POST"])
@login_required
def submit_flag():
    user = current_user()
    progress = db.get_progress(user["id"])
    submitted = (request.get_json(silent=True) or {}).get("flag", "").strip()

    if progress["current_flag"] > TOTAL_FLAGS:
        return jsonify({"ok": False, "message": "All flags are already solved."})

    flag_number = progress["current_flag"]
    flag_key = FLAG_KEYS[flag_number - 1]
    expected_hash = FLAGS[flag_key]["sha256"]
    submitted_hash = hashlib.sha256(submitted.encode()).hexdigest()

    if not submitted or expected_hash.startswith("REPLACE_WITH"):
        return jsonify({"ok": False, "message": "This flag isn't configured yet in config/flags.json."})

    if submitted_hash == expected_hash:
        db.mark_flag_solved(user["id"], flag_number, TOTAL_FLAGS)
        new_progress = db.get_progress(user["id"])
        return jsonify({
            "ok": True,
            "message": f"Correct! Flag {flag_number} accepted.",
            "next_flag": new_progress["current_flag"],
            "phase2_unlocked": 1 in new_progress["flags_solved"],
            "lab_complete": len(new_progress["flags_solved"]) >= TOTAL_FLAGS,
        })
    return jsonify({"ok": False, "message": "That's not correct for this flag. Keep digging."})


@app.route("/lab/reset", methods=["POST"])
@login_required
def lab_reset():
    user = current_user()
    db.reset_progress(user["id"])
    return redirect(url_for("dashboard_home"))


# ---- phase 2 terminal (full-screen tab + websocket bridge over a pty) -----

@app.route("/terminal")
@login_required
def phase2_terminal():
    user = current_user()
    progress = db.get_progress(user["id"])
    phase2_unlocked = 1 in progress["flags_solved"]
    return render_template(
        "terminal.html",
        username=user["username"],
        phase2_unlocked=phase2_unlocked,
    )


def set_pty_size(fd, rows, cols):
    rows = max(1, min(int(rows), 500))
    cols = max(1, min(int(cols), 500))
    winsize = struct.pack("HHHH", rows, cols, 0, 0)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, winsize)


@sock.route("/ws/terminal")
def terminal_ws(ws):
    user = current_user()
    if not user:
        ws.close()
        return
    progress = db.get_progress(user["id"])
    if 1 not in progress["flags_solved"]:
        ws.send("\r\n[locked] Solve flag 1 first to unlock this terminal.\r\n")
        return
    if not PHASE2_SCRIPT.exists():
        ws.send(f"\r\n[error] {PHASE2_SCRIPT} not found. Place your phase 2 script there and restart the lab.\r\n")
        return

    pid, fd = pty.fork()
    if pid == 0:
        try:
            os.chdir(PHASE2_SCRIPT.parent)
            # Scopes nc listeners / reverse-shell delivery (aws_lab.broker) to
            # THIS student, so one user's "nc -lvnp" can never catch a shell
            # triggered from a different user's terminal tab.
            os.environ["AWS_LAB_USER_ID"] = str(user["id"])
            os.execvp(sys.executable, [sys.executable, str(PHASE2_SCRIPT)])
        except Exception as e:
            print(f"[terminal] exec failed: {e}")
            os._exit(1)

    stop_flag = threading.Event()

    def pump_output():
        while not stop_flag.is_set():
            try:
                r, _, _ = select.select([fd], [], [], 0.2)
            except OSError:
                break
            if fd in r:
                try:
                    data = os.read(fd, 4096)
                except OSError:
                    break
                if not data:
                    break
                try:
                    ws.send(data.decode(errors="replace"))
                except Exception:
                    break

    reader_thread = threading.Thread(target=pump_output, daemon=True)
    reader_thread.start()

    try:
        while True:
            message = ws.receive()
            if message is None:
                break
            if message.startswith("{"):
                try:
                    payload = json.loads(message)
                    if payload.get("type") == "resize":
                        set_pty_size(fd, payload.get("rows", 24), payload.get("cols", 80))
                        continue
                except ValueError:
                    pass
            try:
                os.write(fd, message.encode())
            except OSError:
                break
    finally:
        stop_flag.set()
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            os.close(fd)
        except OSError:
            pass


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=SETTINGS["dashboard_port"], debug=False)
