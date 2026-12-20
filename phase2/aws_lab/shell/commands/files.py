"""Command group: filesystem commands."""

import fnmatch
import posixpath
import time

from aws_lab.shell.builtins import sh_cat, sh_cd, sh_ls
from aws_lab.shell.filesystem import _tz_struct, active_fs_and_dirs, make_dir, resolve, write_file
from aws_lab.shell.helpers import _human_size, _split_flags_and_pos
from aws_lab.state import STATE


def handle_files(cmd, args, stdin, nested):
    fsset, dset, mtimes = active_fs_and_dirs()
    if cmd == "ls":
        return sh_ls(args)
    if cmd == "cd":
        return sh_cd(args)
    if cmd == "pwd":
        return STATE["cwd"] + "\n"
    if cmd == "cat":
        return sh_cat(args, stdin)
    if cmd == "rm":
        flags, _, targets = _split_flags_and_pos(args)
        recursive = "r" in flags or "R" in flags
        force = "f" in flags
        out = []
        for a in targets:
            p = resolve(a)
            if p == "/":
                out.append("rm: cannot remove '/': Permission denied\n")
                continue
            if p in fsset:
                fsset.pop(p, None)
                mtimes.pop(p, None)
            elif p in dset:
                if not recursive:
                    out.append(f"rm: cannot remove '{a}': Is a directory\n")
                    continue
                for fp in [k for k in fsset if k.startswith(p + "/")]:
                    fsset.pop(fp, None)
                    mtimes.pop(fp, None)
                for dp in [d for d in dset if d == p or d.startswith(p + "/")]:
                    dset.discard(dp)
                    mtimes.pop(dp, None)
            elif not force:
                out.append(f"rm: cannot remove '{a}': No such file or directory\n")
        return "".join(out)
    if cmd == "touch":
        flags, _, targets = _split_flags_and_pos(args)
        no_create = "c" in flags
        now = time.time()
        out = []
        for a in targets:
            p = resolve(a)
            if p in dset:
                mtimes[p] = now
                continue
            if p in fsset:
                mtimes[p] = now
                continue
            if no_create:
                continue
            parent = posixpath.dirname(p)
            if parent and parent != "/" and parent not in dset:
                out.append(f"touch: cannot touch '{a}': No such file or directory\n")
                continue
            fsset[p] = ""
            mtimes[p] = now
            if parent:
                mtimes[parent] = now
        return "".join(out)
    if cmd == "mkdir":
        flags, _, targets = _split_flags_and_pos(args)
        parents_ok = "p" in flags
        out = []
        for a in targets:
            p = resolve(a)
            if p in dset or p in fsset:
                if not parents_ok:
                    out.append(f"mkdir: cannot create directory '{a}': File exists\n")
                continue
            parent = posixpath.dirname(p)
            if not parents_ok and parent and parent != "/" and parent not in dset:
                out.append(f"mkdir: cannot create directory '{a}': No such file or directory\n")
                continue
            make_dir(p)
        return "".join(out)
    if cmd in ("cp", "mv"):
        flags, _, targets = _split_flags_and_pos(args)
        recursive = "r" in flags or "R" in flags
        if len(targets) < 2:
            return f"{cmd}: missing destination file operand\n"
        srcs, raw_dst = targets[:-1], targets[-1]
        dst_path = resolve(raw_dst)
        if len(srcs) > 1 and dst_path not in dset:
            return f"{cmd}: target '{raw_dst}' is not a directory\n"
        out = []
        for s_raw in srcs:
            s = resolve(s_raw)
            if s in fsset:
                d = posixpath.join(dst_path, posixpath.basename(s)) if dst_path in dset else dst_path
                write_file(d, fsset[s])
                if cmd == "mv" and d != s:
                    fsset.pop(s, None)
                    mtimes.pop(s, None)
            elif s in dset:
                if not recursive and cmd == "cp":
                    out.append(f"cp: -r not specified; omitting directory '{s_raw}'\n")
                    continue
                d_root = posixpath.join(dst_path, posixpath.basename(s)) if dst_path in dset else dst_path
                make_dir(d_root)
                for sub_d in sorted(d for d in dset if d.startswith(s + "/")):
                    rel = sub_d[len(s) + 1:]
                    make_dir(posixpath.join(d_root, rel))
                for sub_f in sorted(f for f in fsset if f.startswith(s + "/")):
                    rel = sub_f[len(s) + 1:]
                    write_file(posixpath.join(d_root, rel), fsset[sub_f])
                if cmd == "mv" and d_root != s:
                    for fp in [k for k in fsset if k.startswith(s + "/")]:
                        fsset.pop(fp, None)
                        mtimes.pop(fp, None)
                    for dp in [d for d in dset if d == s or d.startswith(s + "/")]:
                        dset.discard(dp)
                        mtimes.pop(dp, None)
            else:
                out.append(f"{cmd}: cannot stat '{s_raw}': No such file or directory\n")
        return "".join(out)
    if cmd == "find":
        pos = [a for a in args if not a.startswith("-")]
        base = resolve(pos[0]) if pos else STATE["cwd"]
        name_pat = None
        type_filter = None
        i = 0
        while i < len(args):
            if args[i] == "-name" and i + 1 < len(args):
                name_pat = args[i + 1]
                i += 2
            elif args[i] == "-type" and i + 1 < len(args):
                type_filter = args[i + 1]
                i += 2
            else:
                i += 1
        candidates = []
        if base in dset:
            candidates.append((base, "d"))
            candidates.extend((d, "d") for d in sorted(dset) if d != base and d.startswith(base.rstrip("/") + "/"))
            candidates.extend((f, "f") for f in sorted(fsset) if f.startswith(base.rstrip("/") + "/"))
        elif base in fsset:
            candidates.append((base, "f"))
        else:
            return f"find: '{pos[0] if pos else base}': No such file or directory\n"
        out = []
        for p_item, kind_item in candidates:
            if type_filter and kind_item != type_filter:
                continue
            if name_pat and not fnmatch.fnmatchcase(posixpath.basename(p_item), name_pat):
                continue
            out.append(p_item + "\n")
        return "".join(out)
    if cmd == "file":
        if not args:
            return "file: missing file operand\n"
        out = []
        for a in args:
            p = resolve(a)
            if p in dset:
                out.append(f"{a}: directory\n")
            elif p in fsset:
                data = fsset[p]
                if not data:
                    out.append(f"{a}: empty\n")
                elif b"\x00" in data.encode("utf-8", errors="ignore"):
                    out.append(f"{a}: data\n")
                else:
                    out.append(f"{a}: ASCII text\n")
            else:
                out.append(f"{a}: cannot open '{a}' (No such file or directory)\n")
        return "".join(out)
    if cmd == "stat":
        if not args:
            return "stat: missing operand\n"
        out = []
        for a in args:
            p = resolve(a)
            tm, abbr = _tz_struct(mtimes.get(p, time.time()))
            ts = time.strftime(f"%Y-%m-%d %H:%M:%S {abbr}", tm)
            if p in dset:
                out.append(f"  File: {a}\n  Size: 4096\t Blocks: 8\t IO Block: 4096 directory\nModify: {ts}\n")
            elif p in fsset:
                sz = len(fsset[p].encode())
                blks = max(1, (sz + 511) // 512)
                out.append(f"  File: {a}\n  Size: {sz}\t Blocks: {blks}\t IO Block: 4096 regular file\nModify: {ts}\n")
            else:
                out.append(f"stat: cannot statx '{a}': No such file or directory\n")
        return "".join(out)
    if cmd == "du":
        flags, _, targets = _split_flags_and_pos(args)
        summary = "s" in flags
        human = "h" in flags
        fmt_sz = _human_size if human else lambda x: str(max(4, (x + 1023) // 1024 * 4))
        out = []
        for raw in (targets or ["."]):
            p = resolve(raw)
            if p in fsset:
                sz = len(fsset[p].encode())
                out.append(f"{fmt_sz(sz)}\t{raw}\n")
            elif p in dset:
                sub_dirs = [p] + sorted(d for d in dset if d.startswith(p.rstrip("/") + "/"))
                if summary:
                    total_bytes = sum(len(v.encode()) for k, v in fsset.items() if k == p or k.startswith(p.rstrip("/") + "/")) + 4096 * len(sub_dirs)
                    out.append(f"{fmt_sz(total_bytes)}\t{raw}\n")
                else:
                    for sd in reversed(sub_dirs):
                        sd_bytes = sum(len(v.encode()) for k, v in fsset.items() if posixpath.dirname(k) == sd) + 4096
                        label = raw if sd == p else sd
                        out.append(f"{fmt_sz(sd_bytes)}\t{label}\n")
            else:
                out.append(f"du: cannot access '{raw}': No such file or directory\n")
        return "".join(out)
    if cmd == "df":
        flags, _, _ = _split_flags_and_pos(args)
        if "h" in flags:
            return ("Filesystem      Size  Used Avail Use% Mounted on\n"
                    "/dev/xvda1      7.8G  2.4G  5.1G  32% /\n")
        return ("Filesystem     1K-blocks   Used Available Use% Mounted on\n"
                "/dev/xvda1       8123456 2456789   5321234  32% /\n")
    if cmd == "tree":
        pos = [a for a in args if not a.startswith("-")]
        root = resolve(pos[0]) if pos else STATE["cwd"]
        if root not in dset:
            return f"{pos[0] if pos else root} [error opening dir]\n"
        lines = [pos[0] if pos else root]
        entries = sorted(
            [(d, True) for d in dset if d != root and d.startswith(root.rstrip("/") + "/")]
            + [(f, False) for f in fsset if f.startswith(root.rstrip("/") + "/")],
            key=lambda x: x[0]
        )
        for entry_path, is_d in entries:
            rel = entry_path[len(root.rstrip("/")) + 1:]
            depth = rel.count("/")
            name = posixpath.basename(entry_path) + ("/" if is_d else "")
            lines.append(("│   " * depth) + "├── " + name)
        return "\n".join(lines) + "\n"
    if cmd == "tee":
        flags, _, files = _split_flags_and_pos(args)
        append_mode = "a" in flags
        for f in files:
            write_file(resolve(f), stdin, append=append_mode)
        return stdin
    return None

