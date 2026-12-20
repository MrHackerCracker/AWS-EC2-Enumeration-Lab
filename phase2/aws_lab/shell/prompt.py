"""Prompt rendering and raw line reading."""

import sys

from aws_lab.config import C, D, G, R, RL_END, RL_START, readline
from aws_lab.state import ENV, STATE


def _prompt_str():
    if STATE["nested"]:
        root = STATE.get("remote_root")
        base, home, sym = ("root@build-dev-01", "/root", "#") if root else ("jenkins@build-dev-01", "/home/jenkins", "$")
        color = R if root else G
    else:
        base, home, sym, color = f"{ENV['USER']}@thecyberhub", ENV["HOME"], "$", G
    cwd = STATE["cwd"]
    if cwd == home or cwd.startswith(home + "/"):
        cwd = "~" + cwd[len(home):]
    return f"{RL_START}{color}{RL_END}{base}{RL_START}{D}:{C}{RL_END}{cwd}{RL_START}{D}{RL_END}{sym} "


def _read_prompt_line(prompt_text):
    if readline is not None and sys.stdin.isatty():
        return input(prompt_text)
    sys.stdout.write(prompt_text)
    sys.stdout.flush()
    raw = sys.stdin.readline()
    if raw == "":
        raise EOFError
    return raw.rstrip("\r\n")
