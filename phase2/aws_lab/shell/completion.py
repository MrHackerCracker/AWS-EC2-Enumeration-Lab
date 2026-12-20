"""Readline tab-completion and bash history syncing."""

import posixpath
import time

from aws_lab.config import readline
from aws_lab.shell.constants import ALL_COMMANDS, AWS_OPERATIONS, AWS_SERVICES
from aws_lab.shell.filesystem import active_fs_and_dirs, ensure_parent_dirs
from aws_lab.state import ENV, STATE


def _complete_path(prefix):
    fsset, dset, _ = active_fs_and_dirs()
    home = ENV["HOME"]
    tilde_mode = prefix.startswith("~")
    if tilde_mode:
        expanded_prefix = home + prefix[1:]
    elif prefix.startswith("/"):
        expanded_prefix = prefix
    else:
        expanded_prefix = posixpath.join(STATE["cwd"], prefix)

    if expanded_prefix.endswith("/") or prefix == "":
        parent_dir = posixpath.normpath(expanded_prefix) if expanded_prefix else STATE["cwd"]
        base_frag = ""
    else:
        parent_dir = posixpath.dirname(expanded_prefix)
        base_frag = posixpath.basename(expanded_prefix)

    candidates = []
    for entry in sorted(set(fsset) | dset):
        if entry == "/" or posixpath.dirname(entry) != parent_dir:
            continue
        name = posixpath.basename(entry)
        if not name.startswith(base_frag):
            continue
        is_dir = entry in dset
        if tilde_mode:
            if entry == home:
                disp = "~/"
            elif entry.startswith(home + "/"):
                disp = "~" + entry[len(home):] + ("/" if is_dir else "")
            else:
                disp = entry + ("/" if is_dir else "")
        elif prefix.startswith("/"):
            disp = entry + ("/" if is_dir else "")
        else:
            rel_base = posixpath.dirname(prefix)
            if rel_base and rel_base != ".":
                disp = posixpath.join(rel_base, name) + ("/" if is_dir else "")
            else:
                disp = name + ("/" if is_dir else "")
        candidates.append(disp)
    return candidates


def _tab_completer(text, state):
    if readline is None or len(text) > 120:
        return None
    buf = readline.get_line_buffer()
    if len(buf) > 256:
        return None
    stripped_before = buf[:readline.get_begidx()].lstrip()

    if not stripped_before:
        pool = list(ALL_COMMANDS) + list(STATE["aliases"].keys())
        matches = [c + " " for c in sorted(set(pool)) if c.startswith(text)]
    else:
        parts = stripped_before.split()
        lead_cmd = parts[0]
        if lead_cmd == "aws":
            if len(parts) == 1:
                matches = [s + " " for s in AWS_SERVICES if s.startswith(text)]
            elif len(parts) == 2 and parts[1] in AWS_OPERATIONS:
                matches = [op + " " for op in AWS_OPERATIONS[parts[1]] if op.startswith(text)]
            else:
                matches = _complete_path(text)
        else:
            matches = _complete_path(text)

    if state < len(matches):
        return matches[state]
    return None


def setup_autocomplete():
    if readline is None:
        return
    readline.set_completer(_tab_completer)
    readline.set_completer_delims(" \t\n\"'`@$><=;|&(")
    if "libedit" in (readline.__doc__ or "").lower():
        readline.parse_and_bind("bind ^I rl_complete")
    else:
        readline.parse_and_bind("tab: complete")


def sync_bash_history(line):
    STATE["history"].append(line)
    hist_path = "/home/jenkins/.bash_history" if STATE["nested"] else posixpath.join(ENV["HOME"], ".bash_history")
    fsset, dset, mtimes = active_fs_and_dirs()
    ensure_parent_dirs(hist_path, dset, mtimes)
    fsset[hist_path] = fsset.get(hist_path, "") + line + "\n"
    mtimes[hist_path] = time.time()
