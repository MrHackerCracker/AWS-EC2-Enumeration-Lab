"""Command-line parsing: continuation lines, splitting on ; && |, redirects, run_line."""

import shlex

from aws_lab.errors import CommandInterrupted
from aws_lab.shell.executor import run_cmd
from aws_lab.shell.filesystem import resolve, write_file
from aws_lab.shell.prompt import _read_prompt_line


def _has_trailing_unescaped_backslash(s):
    bs = 0
    for ch in reversed(s):
        if ch == "\\":
            bs += 1
        else:
            break
    return (bs % 2) == 1


def read_shell_line(prompt):
    line = _read_prompt_line(prompt)
    while _has_trailing_unescaped_backslash(line):
        cont = _read_prompt_line("> ")
        line = line[:-1] + " " + cont
    return line


def smart_split(line, seps):
    """Split line on any of seps, honoring quotes and backslash escapes."""
    parts, cur, quote, i = [], "", None, 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and quote != "'":
            if i + 1 < len(line):
                cur += ch + line[i + 1]
                i += 2
            else:
                i += 1
            continue
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            cur += ch
            i += 1
            continue
        hit = next((s for s in seps if line[i:i + len(s)] == s), None)
        if hit:
            parts.append(cur)
            cur = ""
            i += len(hit)
            continue
        cur += ch
        i += 1
    parts.append(cur)
    return parts


def _find_unescaped_redirect(line):
    quote = None
    i = 0
    match = None
    while i < len(line):
        ch = line[i]
        if ch == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            i += 1
            continue
        if ch == ">":
            op = ">>" if line[i:i + 2] == ">>" else ">"
            rest = line[i + len(op):].strip()
            if rest and not any(c in rest for c in (" ", "\t", "|", ";", "&")):
                match = (i, op, rest)
        i += 1
    return match


def run_line(line):
    redirect, mode = None, None
    redir_info = _find_unescaped_redirect(line)
    if redir_info:
        idx, mode, raw_target = redir_info
        try:
            parsed_tgt = shlex.split(raw_target, posix=True)
            redirect = parsed_tgt[0] if parsed_tgt else raw_target
        except ValueError:
            redirect = raw_target
        line = line[:idx]
    out = ""
    try:
        for part in smart_split(line, ["&&", ";"]):
            out = ""
            for seg in smart_split(part, ["|"]):
                out = run_cmd(seg.strip(), out)
    except CommandInterrupted as exc:
        partial = (out or "") + (exc.partial_out or "")
        return partial + "^C\n"
    if redirect:
        p = resolve(redirect)
        write_file(p, out, append=(mode == ">>"))
        return ""
    return out
