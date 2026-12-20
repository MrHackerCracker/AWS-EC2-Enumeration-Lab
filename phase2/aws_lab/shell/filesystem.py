"""Fake filesystem helpers: active fs selection, path resolution, file writes, ls timestamps."""

import os
import posixpath
import time
from datetime import datetime, timedelta, timezone

from aws_lab.remote import REMOTE_DIRS, REMOTE_FS, REMOTE_MTIMES
from aws_lab.state import DIRS, ENV, FS, MTIMES, STATE


def _tz_struct(ts=None):
    tz_name = ENV.get("TZ", "Asia/Kolkata")
    if ts is None:
        ts = time.time()
    if hasattr(time, "tzset"):
        old_tz = os.environ.get("TZ")
        os.environ["TZ"] = tz_name
        try:
            time.tzset()
            tm = time.localtime(ts)
            abbr = time.strftime("%Z", tm) or ("IST" if tz_name in ("Asia/Kolkata", "IST") else tz_name)
            return tm, abbr
        finally:
            if old_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old_tz
            time.tzset()
    if tz_name in ("Asia/Kolkata", "IST"):
        dt = datetime.fromtimestamp(ts, tz=timezone(timedelta(hours=5, minutes=30)))
        return dt.timetuple(), "IST"
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return dt.timetuple(), "UTC"


def active_fs_and_dirs():
    if STATE["nested"] is None:
        return FS, DIRS, MTIMES
    return REMOTE_FS, REMOTE_DIRS, REMOTE_MTIMES


def dirs():
    _, dset, _ = active_fs_and_dirs()
    return dset


def ensure_parent_dirs(path, dset, mtimes):
    now = time.time()
    p = posixpath.dirname(path)
    while p and p != "/":
        if p not in dset:
            dset.add(p)
            mtimes.setdefault(p, now)
        p = posixpath.dirname(p)


def write_file(path, content, append=False):
    fsset, dset, mtimes = active_fs_and_dirs()
    ensure_parent_dirs(path, dset, mtimes)
    fsset[path] = (fsset.get(path, "") if append else "") + content
    now = time.time()
    mtimes[path] = now
    mtimes[posixpath.dirname(path)] = now


def make_dir(path):
    _, dset, mtimes = active_fs_and_dirs()
    ensure_parent_dirs(path, dset, mtimes)
    now = time.time()
    if path not in dset:
        dset.add(path)
        mtimes[path] = now
    mtimes[posixpath.dirname(path)] = now


def format_ls_time(ts):
    val = ts or time.time()
    tm, _ = _tz_struct(val)
    if abs(time.time() - val) < 15552000:
        return time.strftime("%b %d %H:%M", tm)
    return time.strftime("%b %d  %Y", tm)


def resolve(path):
    if not path:
        return STATE["cwd"]
    if path.startswith("~"):
        path = ENV["HOME"] + path[1:]
    if not path.startswith("/"):
        path = posixpath.join(STATE["cwd"], path)
    return posixpath.normpath(path)

# Paths on build-dev-01 that only root may read/enter, once the player has
# escalated via the sudo misconfiguration (see shell/commands/system.py).
_REMOTE_ROOT_ONLY_DIRS = ("/root", "/etc/sudoers.d")
_REMOTE_ROOT_ONLY_FILES = {"/etc/shadow"}


def remote_permission_denied(path):
    """Return 'Permission denied' if `path` is root-owned on build-dev-01 and
    the session hasn't escalated to root yet, else None (also None on the
    analyst's own box, which has no such restriction)."""
    if STATE["nested"] != "build-dev-01" or STATE.get("remote_root"):
        return None
    if path in _REMOTE_ROOT_ONLY_FILES:
        return "Permission denied"
    if any(path == d or path.startswith(d + "/") for d in _REMOTE_ROOT_ONLY_DIRS):
        return "Permission denied"
    return None
