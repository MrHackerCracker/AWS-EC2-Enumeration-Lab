"""Simulated curl, nmap and rshell."""

import re
import time

from aws_lab import broker
from aws_lab.config import D, G, M
from aws_lab.data.network import INSTANCES, SGS
from aws_lab.remote import internal_tool_response
from aws_lab.shell.filesystem import _tz_struct
from aws_lab.shell.helpers import _split_flags_and_pos
from aws_lab.state import STATE


def do_curl(args):
    flags, _, pos = _split_flags_and_pos(args, value_flags=("X", "d", "H", "o"))
    url = next((a for a in pos if a.startswith("http")), None)
    if not url:
        return "curl: try 'curl http://<ip>:<port>/path'\n"
    m = re.match(r"https?://([\d.]+):?(\d+)?(/.*)?", url)
    if not m:
        return f"curl: (6) Could not resolve host: {url}\n"
    ip, port, path = m.group(1), m.group(2) or ("443" if url.startswith("https://") else "80"), m.group(3) or "/"
    target = next((v for v in INSTANCES.values() if v["Pub"] == ip or v["Priv"] == ip), None)
    if not target:
        return f"curl: (7) Failed to connect to {ip} port {port}: Connection refused\n"
    sg = SGS[target["SGs"][0]]
    open_ports = {r["Port"] for r in sg["Inbound"] if r["Src"] == "0.0.0.0/0"}
    if int(port) not in open_ports and target["Name"] != "build-dev-01":
        return f"curl: (7) Failed to connect to {ip} port {port}: Connection refused\n"
    if target["Name"] == "build-dev-01" and int(port) == 8081:
        raw = internal_tool_response(path)
        if "s" in flags:
            return raw.split("\n\n", 1)[1] if "\n\n" in raw else raw
        return raw
    body = f"<html><body>{target['Name']} - nothing interesting here</body></html>\n"
    if "s" in flags:
        return body
    return f"HTTP/1.1 200 OK\n\n{body}"


def do_nmap(args):
    _, _, pos = _split_flags_and_pos(args, value_flags=("p",))
    ip = next((a for a in pos if re.match(r"^[\d.]+$", a)), None)
    if not ip:
        return "nmap: specify a target IP\n"
    target = next((v for v in INSTANCES.values() if v["Pub"] == ip or v["Priv"] == ip), None)
    if not target:
        return "Starting Nmap... \nNote: Host seems down.\n"
    sg = SGS[target["SGs"][0]]
    tm, _ = _tz_struct()
    lines = [
        f"Starting Nmap 7.94 ( https://nmap.org ) at {time.strftime('%Y-%m-%d %H:%M %Z', tm)}",
        f"Nmap scan report for {target['Name']} ({ip})",
        "Host is up.",
        "PORT     STATE SERVICE",
    ]
    for r in sg["Inbound"]:
        if r["Src"] == "0.0.0.0/0" or ip == target["Priv"]:
            svc = {22: "ssh", 443: "https", 8080: "http-alt", 8081: "http-alt", 9090: "http-alt"}.get(r["Port"], "unknown")
            lines.append(f"{r['Port']}/tcp   open  {svc}")
    lines.append("Nmap done: 1 IP address (1 host up) scanned in 1.2 seconds\n")
    return "\n".join(lines)


def do_nc(args):
    """A small, listener-focused subset of netcat: start a listener with
    `nc -lvnp <port>` and actually BLOCK, just like real netcat, until a
    callback is triggered by a curl injection run in ANOTHER terminal tab
    (see internal_tool_response in aws_lab.remote) - the two coordinate
    through aws_lab.broker, since each /terminal tab is its own OS process.
    Connecting out (`nc <host> <port>`) is modeled too, but there's nothing
    worth connecting to from the analyst's own box in this lab."""
    flags, opts, pos = _split_flags_and_pos(args, value_flags=("p",))
    port = opts.get("p") or (pos[-1] if "l" in flags and pos and pos[-1].isdigit() else None)
    if "l" in flags:
        if not port or not str(port).isdigit():
            return "usage: nc -l -p port [options] [hostname] [port]\n"
        port = int(port)
        broker.register_listener(port)
        print(f"Listening on 0.0.0.0 {port}", flush=True)
        try:
            while True:
                caught = broker.poll_shell(port)
                if caught:
                    source_host, source_ip = caught
                    STATE["nested"] = "build-dev-01"
                    STATE["_old_cwd"] = STATE["cwd"]
                    STATE["cwd"] = "/home/jenkins"
                    return (f"{G}[+] connection received on port {port} from "
                            f"{source_host} ({source_ip}) -- shell caught, session switched{D}\n")
                time.sleep(0.4)
        finally:
            # Runs whether we returned above or got interrupted by Ctrl+C
            # (repl.py's SIGINT handler raises CommandInterrupted, which
            # unwinds straight through this loop) - either way, stop
            # claiming to listen on a port nothing is reading from anymore.
            broker.unregister_listener(port)
    if len(pos) < 2:
        return "usage: nc [-options] hostname port[s] [port] ...\n"
    host, port = pos[0], pos[1]
    return f"nc: connect to {host} port {port} (tcp) failed: Connection refused\n"


def do_rshell(args):
    ip = args[0] if args else None
    target = next((v for v in INSTANCES.values() if v["Pub"] == ip or v["Priv"] == ip), None) if ip else None
    if not target or target["Name"] != "build-dev-01":
        return "rshell: no reachable listener on that host. Did you trigger the vuln first (curl .../healthcheck?host=...)?\n"
    if not STATE["found_rce_vuln"]:
        return "rshell: connection refused - no callback registered yet. Trigger the injection via curl first.\n"
    STATE["nested"] = "build-dev-01"
    STATE["_old_cwd"] = STATE["cwd"]
    STATE["cwd"] = "/home/jenkins"
    return (f"{M}[+] reverse shell received from build-dev-01 (10.1.0.40){D}\n"
            f"type 'exit' to drop the shell and return to your own machine.\n")
