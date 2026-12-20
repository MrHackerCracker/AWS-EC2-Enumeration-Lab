"""The vulnerable internal tool on build-dev-01:8081 and the remote (jenkins) filesystem."""

import re

from aws_lab import broker
from aws_lab.config import D, G
from aws_lab.data.identities import FLAG4
from aws_lab.state import STATE, _BASE_TS


# =====================================================================
#  VULNERABLE INTERNAL TOOL on build-dev-01:8081  (simulated, made-up bug)
# =====================================================================
ANALYST_IP = "103.56.92.18"  # the player's own box's PUBLIC IP (thecyberhub) -
                              # build-dev-01 can only call back to a routable
                              # public address, not the analyst's 192.168.x.x LAN IP


def _parse_reverse_shell(cmd):
    """Recognise common reverse-shell one-liners and return (ip, port) if
    `cmd` is one, else None. Covers the /dev/tcp bash builtin, both orders
    of `nc ... -e ...`, and a raw python socket.connect(("ip", port))."""
    patterns = [
        r"/dev/tcp/(\d{1,3}(?:\.\d{1,3}){3})/(\d{1,5})",
        r"\bnc(?:\.traditional)?\b.*?-e\s*\S+.*?(\d{1,3}(?:\.\d{1,3}){3})\s+(\d{1,5})",
        r"\bnc(?:\.traditional)?\b\s+(\d{1,3}(?:\.\d{1,3}){3})\s+(\d{1,5}).*?-e",
        r"connect\(\(\s*['\"](\d{1,3}(?:\.\d{1,3}){3})['\"]\s*,\s*(\d{1,5})\s*\)\)",
    ]
    for pat in patterns:
        m = re.search(pat, cmd)
        if m:
            return m.group(1), int(m.group(2))
    return None


def internal_tool_response(path_qs):
    """Simulates a sloppy internal 'buildstatus' tool with a command-injection
    bug in its ?host= health-check parameter. Entirely fictional app/bug."""
    m = re.search(r"[?&]host=(.+)$", path_qs)
    if not m:
        return ("HTTP/1.1 200 OK\n\n<html><body><h1>build-dev-01 internal tool</h1>"
                "<p>Usage: /healthcheck?host=<target></p></body></html>\n")
    target = m.group(1)
    cmd = None
    for sep in (";", "|", "&&", "`"):
        if sep in target:
            cmd = target.split(sep, 1)[1].strip("` ")
            break
    if cmd is None:
        return f"HTTP/1.1 200 OK\n\nping: pinging {target} ... ok (simulated)\n"
    STATE["found_rce_vuln"] = True

    rs = _parse_reverse_shell(cmd)
    if rs:
        ip, port = rs
        if ip == ANALYST_IP:
            # This is a DIFFERENT terminal/process than whichever one is
            # running `nc -lvnp <port>` - the two only know about each
            # other through the broker, same as two real terminals only
            # know about each other through the actual network. We never
            # touch THIS process's STATE["nested"] here; the listening
            # terminal switches itself once it notices the delivery.
            if broker.is_listening(port):
                broker.push_shell(port, "build-dev-01", "10.1.0.40")
                return (
                    "HTTP/1.1 200 OK\n\n[healthcheck] ran ping (simulated)\n"
                    f"[reverse shell] sent to {ANALYST_IP}:{port} - check your listener\n"
                )
            reason = f"Connection refused: nothing is listening on port {port}"
        else:
            reason = f"No route to host {ip} from build-dev-01 (not reachable from this VPC)"
        return f"HTTP/1.1 200 OK\n\n[healthcheck] ran ping (simulated)\n[reverse shell] {reason}\n"

    out = REMOTE_RUN(cmd)
    return f"HTTP/1.1 200 OK\n\n[healthcheck] ran ping, tool also executed your injected command:\n{out}"


# tiny filesystem for the compromised box, used both by curl-RCE and rshell
REMOTE_FS = {
    "/root/flag.txt": FLAG4 + "\n",
    "/root/.bash_history": "git pull\nsudo systemctl restart build-agent\nrm -f /tmp/old_build.log\n",
    "/home/jenkins/README.txt": "internal build agent for dev-vpc. do not expose 8081 externally (ticket NET-2301, never fixed)\n",
    "/home/jenkins/.bashrc": "export PATH=/usr/local/bin:/usr/bin:/bin\nexport TZ=Asia/Kolkata\n",
    "/home/jenkins/.bash_history": "cd /opt/buildagent\npython3 healthcheck.py &\n",
    "/etc/hostname": "build-dev-01\n",
    "/etc/passwd": "root:x:0:0:root:/root:/bin/bash\njenkins:x:1000:1000:Jenkins Agent:/home/jenkins:/bin/bash\n",
    "/etc/hosts": "127.0.0.1\tlocalhost\n10.1.0.40\tbuild-dev-01.internal build-dev-01\n",
    "/etc/sudoers.d/jenkins": "# Jenkins service permissions\njenkins ALL=(ALL) NOPASSWD: /usr/bin/systemctl restart build-agent\n",
}


REMOTE_DIRS = {"/", "/root", "/home", "/home/jenkins", "/etc", "/etc/sudoers.d"}


REMOTE_MTIMES = {p: _BASE_TS for p in list(REMOTE_FS) + list(REMOTE_DIRS)}


def REMOTE_RUN(cmd):
    """Run one injected command on build-dev-01 as jenkins, through the same
    shell dispatcher the interactive rshell session uses (ls, cat, grep, find,
    ps, sudo, ... all behave the same way here as inside rshell, permission
    checks included). Imported locally to avoid a circular import: executor
    pulls in remote.py (through shell.net_tools), so remote.py can only reach
    back into executor once every module has finished loading."""
    from aws_lab.shell.executor import run_cmd

    prev_nested, prev_cwd, prev_root = STATE["nested"], STATE["cwd"], STATE.get("remote_root")
    STATE["nested"] = "build-dev-01"
    if prev_nested != "build-dev-01":
        STATE["cwd"] = "/home/jenkins"
        STATE["remote_root"] = False
    try:
        return run_cmd(cmd)
    finally:
        STATE["nested"], STATE["cwd"], STATE["remote_root"] = prev_nested, prev_cwd, prev_root
