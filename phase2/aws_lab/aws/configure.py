"""`aws configure` plus syncing ~/.aws files."""

from aws_lab.data.identities import KEYS
from aws_lab.shell.filesystem import write_file
from aws_lab.shell.prompt import _read_prompt_line
from aws_lab.state import STATE


def _sync_aws_files():
    c = STATE["creds"] or {}
    cred_lines = ["[default]"]
    if c.get("id"):
        cred_lines.append(f"aws_access_key_id = {c['id']}")
    if c.get("secret"):
        cred_lines.append(f"aws_secret_access_key = {c['secret']}")
    if c.get("token"):
        cred_lines.append(f"aws_session_token = {c['token']}")
    cfg_lines = [
        "[default]",
        f"region = {STATE['region']}",
        f"output = {STATE.get('output', 'json')}",
    ]
    write_file("/home/analyst/.aws/credentials", "\n".join(cred_lines) + "\n")
    write_file("/home/analyst/.aws/config", "\n".join(cfg_lines) + "\n")


# --------------------------------------------------------------- aws dispatcher
def _is_role_key(kid):
    if not kid:
        return False
    info = KEYS.get(kid)
    if info:
        return info.get("kind") in ("role", "assumed") or bool(info.get("session_token"))
    return kid.upper().startswith("ASIA")


def aws_configure(args):
    if args and args[0] == "list":
        c = STATE["creds"] or {}
        mask = lambda s: ("*" * 16 + s[-4:]) if s else "<not set>"
        lines = [
            f"   access_key     {mask(c.get('id'))}",
            f"   secret_key     {mask(c.get('secret'))}",
        ]
        if c.get("token") or _is_role_key(c.get("id")):
            lines.append(f"   session_token  {'set' if c.get('token') else '<not set>'}")
        lines.append(f"       region     {STATE['region']}")
        lines.append(f"       output     {STATE.get('output', 'json')}")
        return "\n".join(lines) + "\n"

    if args and args[0] == "get" and len(args) >= 2:
        key = args[1]
        c = STATE["creds"] or {}
        mapping = {
            "aws_access_key_id": c.get("id"),
            "aws_secret_access_key": c.get("secret"),
            "aws_session_token": c.get("token"),
            "region": STATE["region"],
            "output": STATE.get("output", "json"),
        }
        val = mapping.get(key)
        return (val + "\n") if val else ""

    if args and args[0] == "set" and len(args) >= 3:
        key, val = args[1], args[2]
        STATE["creds"] = STATE["creds"] or {}
        if key == "aws_access_key_id":
            STATE["creds"]["id"] = val
            if not _is_role_key(val):
                STATE["creds"].pop("token", None)
        elif key == "aws_secret_access_key":
            STATE["creds"]["secret"] = val
        elif key == "aws_session_token":
            STATE["creds"]["token"] = val
        elif key == "region":
            STATE["region"] = val
        elif key == "output":
            STATE["output"] = val
        _sync_aws_files()
        return ""

    c = STATE["creds"] or {}
    mask = lambda s: ("*" * 16 + s[-4:]) if s else "None"
    cur_output = STATE.get("output") or "None"

    kid = _read_prompt_line(f"AWS Access Key ID [{mask(c.get('id'))}]: ").strip() or c.get("id")
    sec = _read_prompt_line(f"AWS Secret Access Key [{mask(c.get('secret'))}]: ").strip() or c.get("secret")

    if _is_role_key(kid):
        tok = _read_prompt_line(f"AWS Session Token [{mask(c.get('token'))}]: ").strip() or c.get("token")
    else:
        tok = None

    reg = _read_prompt_line(f"Default region name [{STATE['region']}]: ").strip() or STATE["region"]
    out_fmt_in = _read_prompt_line(f"Default output format [{cur_output}]: ").strip()
    out_fmt = out_fmt_in or (STATE.get("output") or "json")

    STATE["creds"] = {"id": kid, "secret": sec, "token": tok}
    STATE["region"] = reg
    STATE["output"] = out_fmt
    _sync_aws_files()
    return ""
