"""Core builtins: ls, cd, cat and the grep/head/tail/wc/sort/uniq/cut/tr filters."""

import posixpath
import re
import time

from aws_lab.shell.filesystem import active_fs_and_dirs, format_ls_time, remote_permission_denied, resolve
from aws_lab.shell.helpers import _split_flags_and_pos
from aws_lab.state import ENV, STATE


def sh_ls(args):
    flags, _, paths = _split_flags_and_pos(args)
    show_all = "a" in flags
    long_fmt = "l" in flags
    one_per_line = "1" in flags
    dir_only = "d" in flags
    targets = paths or [STATE["cwd"]]

    fsset, dset, mtimes = active_fs_and_dirs()
    owner = ("root" if STATE.get("remote_root") else "jenkins") if STATE["nested"] else ENV["USER"]
    now = time.time()

    def fmt_entry(label, full_path, is_dir, size):
        if long_fmt:
            mode = "drwxr-xr-x" if is_dir else "-rw-r--r--"
            nlink = "2" if is_dir else "1"
            sz = 4096 if is_dir else size
            ts = format_ls_time(mtimes.get(full_path, now))
            return f"{mode} {nlink:>2} {owner:<8} {owner:<8} {sz:>6} {ts} {label}\n"
        suffix = "/" if (is_dir and label not in (".", "..") and not label.endswith("/")) else ""
        return label + suffix

    blocks = []
    for raw in targets:
        t = resolve(raw)
        denied = remote_permission_denied(t)
        if denied and t not in fsset:
            blocks.append(f"ls: cannot open directory '{raw}': {denied}\n")
            continue
        if t in fsset:
            if denied:
                blocks.append(f"ls: cannot access '{raw}': {denied}\n")
                continue
            entry = fmt_entry(raw if dir_only else posixpath.basename(t), t, False, len(fsset[t]))
            blocks.append(entry if long_fmt else entry + "\n")
            continue
        if t not in dset:
            blocks.append(f"ls: cannot access '{raw}': No such file or directory\n")
            continue
        if dir_only:
            entry = fmt_entry(raw, t, True, 4096)
            blocks.append(entry if long_fmt else entry + "\n")
            continue

        child_names = sorted({
            posixpath.basename(p)
            for p in list(fsset) + list(dset)
            if p != t and posixpath.dirname(p) == t
            and (show_all or not posixpath.basename(p).startswith("."))
        })

        if long_fmt:
            lines = []
            if show_all:
                parent = posixpath.dirname(t) or "/"
                lines.append(fmt_entry(".", t, True, 4096))
                lines.append(fmt_entry("..", parent, True, 4096))
            for n in child_names:
                full = posixpath.join(t, n)
                is_d = full in dset
                lines.append(fmt_entry(n, full, is_d, len(fsset.get(full, ""))))
            blocks.append((f"{raw}:\n" if len(targets) > 1 else "") + "".join(lines))
        else:
            items = []
            if show_all:
                items.extend([".", ".."])
            for n in child_names:
                full = posixpath.join(t, n)
                items.append(n + "/" if full in dset else n)
            sep = "\n" if one_per_line else "  "
            body = sep.join(items) + ("\n" if items else "")
            blocks.append((f"{raw}:\n" if len(targets) > 1 else "") + body)

    return "\n".join(b.rstrip("\n") for b in blocks if b) + ("\n" if any(blocks) else "")


def sh_cd(args):
    fsset, dset, _ = active_fs_and_dirs()
    if not args:
        target_raw = ENV["HOME"]
        t = resolve(target_raw)
    elif args[0] == "-":
        t = STATE["oldpwd"]
        target_raw = t
    else:
        target_raw = args[0]
        t = resolve(target_raw)

    if t in fsset:
        return f"bash: cd: {target_raw}: Not a directory\n"
    if t not in dset:
        return f"bash: cd: {target_raw}: No such file or directory\n"
    denied = remote_permission_denied(t)
    if denied:
        return f"bash: cd: {target_raw}: {denied}\n"
    STATE["oldpwd"] = STATE["cwd"]
    STATE["cwd"] = t
    if args and args[0] == "-":
        return t + "\n"
    return ""


def sh_cat(args, stdin):
    flags, _, files = _split_flags_and_pos(args)
    number_lines = "n" in flags
    fsset, dset, _ = active_fs_and_dirs()

    chunks = []
    if not files:
        chunks.append(stdin)
    else:
        for f in files:
            if f == "-":
                chunks.append(stdin)
                continue
            p = resolve(f)
            denied = remote_permission_denied(p)
            if denied:
                chunks.append(f"cat: {f}: {denied}\n")
            elif p in dset:
                chunks.append(f"cat: {f}: Is a directory\n")
            elif p in fsset:
                chunks.append(fsset[p])
            else:
                chunks.append(f"cat: {f}: No such file or directory\n")

    text = "".join(chunks)
    if number_lines and text:
        out_lines = []
        for idx, line in enumerate(text.splitlines(keepends=True), 1):
            out_lines.append(f"{idx:>6}\t{line}")
        return "".join(out_lines)
    return text


def _read_text_input(files, stdin):
    fsset, dset, _ = active_fs_and_dirs()
    if not files:
        return stdin
    parts = []
    for f in files:
        if f == "-":
            parts.append(stdin)
        else:
            p = resolve(f)
            if p in dset:
                parts.append(f"cat: {f}: Is a directory\n")
            elif p in fsset:
                parts.append(fsset[p])
            else:
                parts.append(f"cat: {f}: No such file or directory\n")
    return "".join(parts)


def sh_filter(cmd, args, stdin):
    if cmd == "grep":
        flags, _, rest = _split_flags_and_pos(args)
        if not rest:
            return stdin
        pat = rest[0]
        files = rest[1:]
        ic = "i" in flags
        inv = "v" in flags
        show_num = "n" in flags
        count_only = "c" in flags
        try:
            rx = re.compile(pat, re.I if ic else 0)
        except re.error as e:
            return f"grep: invalid regex '{pat}': {e}\n"
        src_text = _read_text_input(files, stdin)
        matched = []
        for idx, l in enumerate(src_text.splitlines(keepends=True), 1):
            hit = (rx.search(l) is not None) != inv
            if hit:
                matched.append(f"{idx}:{l}" if show_num else l)
        if count_only:
            return f"{len(matched)}\n"
        return "".join(matched)

    if cmd in ("head", "tail"):
        flags, opts, files = _split_flags_and_pos(args, value_flags=("n",))
        n = 10
        if "n" in opts:
            try:
                n = int(opts["n"])
            except ValueError:
                return f"{cmd}: invalid number of lines: '{opts['n']}'\n"
        else:
            for fl in list(flags):
                if fl.isdigit():
                    n = int(fl)
        src_text = _read_text_input(files, stdin)
        lines = src_text.splitlines(keepends=True)
        if cmd == "head":
            return "".join(lines[:n])
        return "".join(lines[-n:] if n > 0 else [])

    if cmd == "wc":
        flags, _, files = _split_flags_and_pos(args)
        src_text = _read_text_input(files, stdin)
        lines = src_text.splitlines()
        words = src_text.split()
        chars = len(src_text.encode())
        if "l" in flags and len(flags) == 1:
            return f"{len(lines)}\n"
        if "w" in flags and len(flags) == 1:
            return f"{len(words)}\n"
        if "c" in flags and len(flags) == 1:
            return f"{chars}\n"
        return f"{len(lines):>7} {len(words):>7} {chars:>7}\n"

    if cmd == "sort":
        flags, _, files = _split_flags_and_pos(args)
        src_text = _read_text_input(files, stdin)
        lines = src_text.splitlines(keepends=True)
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        rev = "r" in flags
        uniq_only = "u" in flags
        numeric = "n" in flags
        if numeric:
            def _num_key(s):
                m = re.match(r"\s*[-+]?\d+(?:\.\d+)?", s)
                return float(m.group(0)) if m else 0.0
            lines.sort(key=_num_key, reverse=rev)
        else:
            lines.sort(reverse=rev)
        if uniq_only:
            dedup = []
            seen = set()
            for l in lines:
                if l not in seen:
                    seen.add(l)
                    dedup.append(l)
            lines = dedup
        return "".join(lines)

    if cmd == "uniq":
        flags, _, files = _split_flags_and_pos(args)
        src_text = _read_text_input(files, stdin)
        lines = src_text.splitlines(keepends=True)
        count_mode = "c" in flags
        grouped = []
        for l in lines:
            if not l.endswith("\n"):
                l += "\n"
            if grouped and grouped[-1][0] == l:
                grouped[-1][1] += 1
            else:
                grouped.append([l, 1])
        if count_mode:
            return "".join(f"{cnt:>7} {line}" for line, cnt in grouped)
        return "".join(line for line, _ in grouped)

    if cmd == "cut":
        _, opts, files = _split_flags_and_pos(args, value_flags=("d", "f"))
        delim = opts.get("d", "\t")
        fspec = opts.get("f", "1")
        try:
            idxs = [int(x) - 1 for x in fspec.split(",") if x.strip().isdigit() and int(x.strip()) >= 1]
        except ValueError:
            idxs = [0]
        if not idxs:
            idxs = [0]
        src_text = _read_text_input(files, stdin)
        out_lines = []
        for l in src_text.splitlines():
            cols = l.split(delim)
            picked = [cols[i] for i in idxs if i < len(cols)]
            out_lines.append(delim.join(picked) + "\n")
        return "".join(out_lines)

    if cmd == "tr":
        flags, _, rest = _split_flags_and_pos(args)
        if "d" in flags and rest:
            return stdin.translate(str.maketrans("", "", rest[0]))
        if len(rest) >= 2:
            s1, s2 = rest[0], rest[1]
            if not s2:
                return stdin
            mapped = s2.ljust(len(s1), s2[-1]) if len(s2) < len(s1) else s2[:len(s1)]
            return stdin.translate(str.maketrans(s1, mapped))
        return stdin

    return stdin
