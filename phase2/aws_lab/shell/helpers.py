"""Small helpers shared by shell commands (flag parsing, sizes, $VAR expansion)."""

from aws_lab.state import ENV


def _split_flags_and_pos(args, value_flags=()):
    flags = set()
    opts = {}
    pos = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            pos.extend(args[i + 1:])
            break
        if a.startswith("-") and len(a) > 1 and not a.startswith("--"):
            j_idx = 1
            while j_idx < len(a):
                ch = a[j_idx]
                if ch in value_flags:
                    if j_idx + 1 < len(a):
                        opts[ch] = a[j_idx + 1:]
                        break
                    elif i + 1 < len(args):
                        opts[ch] = args[i + 1]
                        i += 1
                        break
                else:
                    flags.add(ch)
                j_idx += 1
        elif a.startswith("--"):
            flags.add(a[2:])
        else:
            pos.append(a)
        i += 1
    return flags, opts, pos


def _human_size(n):
    units = ["B", "K", "M", "G", "T"]
    val = float(n)
    for u in units:
        if val < 1024 or u == units[-1]:
            return f"{int(val)}{u}" if u == "B" else f"{val:.1f}{u}"
        val /= 1024.0


def _expand_env_token(tok):
    if not tok.startswith("$"):
        return tok
    expr = tok[1:]
    if expr.startswith("{") and expr.endswith("}"):
        expr = expr[1:-1]
    return ENV.get(expr, "")
