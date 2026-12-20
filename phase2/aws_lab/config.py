"""Global constants, ANSI colours and small random helpers."""

import random
import string


try:
    import readline
except ImportError:
    readline = None
try:
    import jmespath
except ImportError:
    jmespath = None


ACCOUNT = "491027385611"


REGION = "us-east-1"


G, C, Y, R, M, D = "\033[1;32m", "\033[1;36m", "\033[1;33m", "\033[1;31m", "\033[1;35m", "\033[0m"


RL_START = "\001" if readline else ""


RL_END = "\002" if readline else ""


def randhex(n):
    return "".join(random.choice("0123456789abcdef") for _ in range(n))


def randtok(n):
    alpha = string.ascii_letters + string.digits + "+/"
    return "".join(random.choice(alpha) for _ in range(n))
