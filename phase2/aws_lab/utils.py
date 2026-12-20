"""Tiny shared helpers."""

import json
import time


def camel(op):
    return "".join(p.capitalize() for p in op.split("-"))


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def j(x):
    return json.dumps(x, indent=4, default=str) + "\n"
