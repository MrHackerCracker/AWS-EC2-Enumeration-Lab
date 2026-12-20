"""Command group: text/hash/json commands."""

import base64 as b64
import hashlib
import json

from aws_lab.shell.builtins import _read_text_input, sh_filter
from aws_lab.shell.filesystem import active_fs_and_dirs, resolve
from aws_lab.shell.helpers import _split_flags_and_pos


def handle_text(cmd, args, stdin, nested):
    fsset, dset, mtimes = active_fs_and_dirs()
    if cmd in ("grep", "head", "tail", "wc", "sort", "uniq", "cut", "tr"):
        return sh_filter(cmd, args, stdin)
    if cmd == "base64":
        flags, _, files = _split_flags_and_pos(args)
        src_text = _read_text_input(files, stdin)
        if "d" in flags:
            try:
                return b64.b64decode(src_text.strip()).decode("utf-8", errors="replace")
            except Exception as e:
                return f"base64: invalid input: {e}\n"
        return b64.b64encode(src_text.encode()).decode() + "\n"
    if cmd == "md5sum":
        _, _, files = _split_flags_and_pos(args)
        if not files:
            return hashlib.md5(stdin.encode()).hexdigest() + "  -\n"
        out = []
        for f in files:
            p = resolve(f)
            if p in fsset:
                out.append(hashlib.md5(fsset[p].encode()).hexdigest() + f"  {f}\n")
            else:
                out.append(f"md5sum: {f}: No such file or directory\n")
        return "".join(out)
    if cmd == "sha256sum":
        _, _, files = _split_flags_and_pos(args)
        if not files:
            return hashlib.sha256(stdin.encode()).hexdigest() + "  -\n"
        out = []
        for f in files:
            p = resolve(f)
            if p in fsset:
                out.append(hashlib.sha256(fsset[p].encode()).hexdigest() + f"  {f}\n")
            else:
                out.append(f"sha256sum: {f}: No such file or directory\n")
        return "".join(out)
    if cmd == "jq":
        _, _, rest = _split_flags_and_pos(args)
        filt = "."
        files = []
        for item in rest:
            if item.startswith(".") and not files:
                filt = item
            else:
                files.append(item)
        src_text = _read_text_input(files, stdin)
        try:
            parsed = json.loads(src_text)
        except Exception as e:
            return f"jq: parse error: {e}\n"
        cur_val = parsed
        if filt != ".":
            for key in filt.lstrip(".").split("."):
                if not key:
                    continue
                if isinstance(cur_val, dict) and key in cur_val:
                    cur_val = cur_val[key]
                else:
                    cur_val = None
                    break
        if isinstance(cur_val, str):
            return json.dumps(cur_val) + "\n"
        return json.dumps(cur_val, indent=2, default=str) + "\n"
    return None

