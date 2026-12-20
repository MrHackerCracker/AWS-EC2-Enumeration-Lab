"""Single-command execution: alias expansion, tokenising and dispatch to command groups."""

import shlex

from aws_lab.shell.commands.files import handle_files
from aws_lab.shell.commands.network import handle_network
from aws_lab.shell.commands.system import handle_system
from aws_lab.shell.commands.text import handle_text
from aws_lab.shell.filesystem import active_fs_and_dirs
from aws_lab.shell.helpers import _split_flags_and_pos
from aws_lab.state import ENV, STATE


def handle_pipes(cmd, args, stdin, nested):
    fsset, dset, mtimes = active_fs_and_dirs()
    if cmd == "xargs":
        _, opts, rest = _split_flags_and_pos(args, value_flags=("I", "n"))
        items = stdin.split()
        if not items:
            return ""
        if "I" in opts:
            token = opts["I"]
            tmpl = " ".join(rest) if rest else "echo"
            out = []
            for it in items:
                out.append(run_cmd(tmpl.replace(token, shlex.quote(it))))
            return "".join(out)
        prefix = " ".join(rest) if rest else "echo"
        if "n" in opts:
            try:
                batch_sz = max(1, int(opts["n"]))
            except ValueError:
                batch_sz = len(items)
            out = []
            for idx in range(0, len(items), batch_sz):
                chunk = " ".join(shlex.quote(x) for x in items[idx:idx + batch_sz])
                out.append(run_cmd(f"{prefix} {chunk}"))
            return "".join(out)
        return run_cmd(f"{prefix} " + " ".join(shlex.quote(x) for x in items))
    return None


def run_cmd(seg, stdin=""):
    seg = seg.strip()
    for name, val in STATE["aliases"].items():
        if seg == name or seg.startswith(name + " "):
            seg = val + seg[len(name):]
            break
    try:
        toks = shlex.split(seg, posix=True)
    except ValueError as e:
        return f"bash: {e}\n"
    if not toks:
        return ""
    cmd, args = toks[0], toks[1:]
    nested = STATE["nested"]
    if nested and cmd in ("aws", "curl", "nmap", "rshell", "nc"):
        return f"bash: {cmd}: command not found\n"
    if "=" in cmd and cmd.split("=", 1)[0].isidentifier() and not args:
        k, v = cmd.split("=", 1)
        ENV[k] = v
        return ""
    out = handle_network(cmd, args, stdin, nested)
    if out is not None:
        return out
    out = handle_system(cmd, args, stdin, nested)
    if out is not None:
        return out
    out = handle_files(cmd, args, stdin, nested)
    if out is not None:
        return out
    out = handle_text(cmd, args, stdin, nested)
    if out is not None:
        return out
    out = handle_pipes(cmd, args, stdin, nested)
    if out is not None:
        return out
    return f"bash: {cmd}: command not found\n"
