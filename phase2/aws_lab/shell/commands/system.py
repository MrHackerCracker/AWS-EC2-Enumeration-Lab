"""Command group: system info, env, alias, help and friends."""

import re
import time

from aws_lab.config import D, G, Y
from aws_lab.shell.constants import ALL_COMMANDS
from aws_lab.shell.filesystem import _tz_struct, active_fs_and_dirs
from aws_lab.shell.helpers import _expand_env_token, _split_flags_and_pos
from aws_lab.state import ANALYST_LOCAL_IP, ANALYST_PUBLIC_IP, ENV, STATE


def handle_system(cmd, args, stdin, nested):
    fsset, dset, mtimes = active_fs_and_dirs()
    if cmd in ("exit", "logout"):
        if nested and STATE.get("remote_root"):
            STATE["remote_root"] = False
            STATE["cwd"] = "/home/jenkins"
            return ""
        if nested:
            STATE["nested"] = None
            STATE["cwd"] = STATE.pop("_old_cwd", "/home/analyst")
            return f"{G}[+] session to build-dev-01 closed.{D}\n"
        raise SystemExit
    if cmd == "whoami":
        if nested:
            return "root\n" if STATE.get("remote_root") else "jenkins\n"
        return f"{ENV.get('USER', 'analyst')}\n"
    if cmd == "id":
        if nested:
            return ("uid=0(root) gid=0(root) groups=0(root)\n" if STATE.get("remote_root")
                    else "uid=1000(jenkins) gid=1000(jenkins) groups=1000(jenkins)\n")
        return f"uid=1000({ENV.get('USER', 'analyst')}) gid=1000({ENV.get('USER', 'analyst')}) groups=1000({ENV.get('USER', 'analyst')})\n"
    if cmd == "su":
        if not nested:
            return "su: Authentication failure\n"
        return "Password: \nsu: Authentication failure\n"
    if cmd == "sudo":
        if not nested:
            return (f"[sudo] password for {ENV.get('USER', 'analyst')}: \n"
                    f"{ENV.get('USER', 'analyst')} is not in the sudoers file.  This incident will be reported.\n")
        if not args:
            return "usage: sudo -h | -K | -k | -V\nusage: sudo -v [-ABknS] [-g group] [-h host] [-p prompt] [-u user]\n"
        if args[0] in ("-l", "-ll"):
            return ("Matching Defaults entries for jenkins on build-dev-01:\n"
                    "    env_reset, mail_badpass,\n"
                    "    secure_path=/usr/local/sbin\\:/usr/local/bin\\:/usr/sbin\\:/usr/bin\\:/sbin\\:/bin\n\n"
                    "User jenkins may run the following commands on build-dev-01:\n"
                    "    (ALL : ALL) NOPASSWD: ALL\n")
        if args[0] in ("su", "-i", "-s", "bash", "sh") or (args[0] == "-u" and len(args) > 1 and args[1] == "root"
                                                            and len(args) > 2 and args[2] in ("su", "-i", "bash", "sh")):
            STATE["remote_root"] = True
            STATE["cwd"] = "/root"
            return ""
        # sudo <single command>: run it with root privileges, then drop back
        prev_root = STATE.get("remote_root")
        STATE["remote_root"] = True
        try:
            from aws_lab.shell.executor import run_cmd  # local import: avoids a circular import
            return run_cmd(" ".join(args))
        finally:
            STATE["remote_root"] = prev_root
    if cmd == "hostname":
        host = "build-dev-01" if nested else "thecyberhub"
        if "-i" in args:
            return ("10.1.0.40\n" if nested else f"{ANALYST_LOCAL_IP}\n")
        return host + "\n"
    if cmd == "uname":
        flags, _, _ = _split_flags_and_pos(args)
        host = "build-dev-01" if nested else "thecyberhub"
        if not flags or ("s" in flags and len(flags) == 1):
            return "Linux\n"
        if "a" in flags:
            return f"Linux {host} 6.5.0-28-generic #29-Ubuntu SMP PREEMPT_DYNAMIC x86_64 GNU/Linux\n"
        parts = []
        if "s" in flags:
            parts.append("Linux")
        if "n" in flags:
            parts.append(host)
        if "r" in flags:
            parts.append("6.5.0-28-generic")
        if "m" in flags:
            parts.append("x86_64")
        return (" ".join(parts) if parts else "Linux") + "\n"
    if cmd == "date":
        tm, abbr = _tz_struct()
        return time.strftime(f"%a %b %d %H:%M:%S {abbr} %Y\n", tm)
    if cmd == "uptime":
        tm, _ = _tz_struct()
        return f" {time.strftime('%H:%M:%S', tm)} up 3 days,  2:14,  1 user,  load average: 0.08, 0.05, 0.01\n"
    if cmd == "free":
        flags, _, _ = _split_flags_and_pos(args)
        if "h" in flags:
            return ("               total        used        free      shared  buff/cache   available\n"
                    "Mem:           7.7Gi       1.1Gi       4.6Gi        12Mi       2.0Gi       6.3Gi\n"
                    "Swap:          2.0Gi          0B       2.0Gi\n")
        return ("              total        used        free      shared  buff/cache   available\n"
                "Mem:        8046032     1203456     4820112       12288     2122464     6598112\n"
                "Swap:       2097152           0     2097152\n")
    if cmd == "ps":
        if nested:
            return ("  PID TTY          TIME CMD\n"
                    "  412 ?        00:01:14 java -jar agent.jar\n"
                    "  518 ?        00:00:02 python3 healthcheck.py\n"
                    "  801 pts/0    00:00:00 sh\n"
                    "  802 pts/0    00:00:00 ps\n")
        return ("  PID TTY          TIME CMD\n"
                " 1021 pts/0    00:00:00 bash\n"
                " 1142 pts/0    00:00:00 ps\n")
    if cmd == "ip":
        sub = args[0] if args else ""
        if sub in ("a", "addr", "address"):
            if nested:
                return ("1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN\n"
                        "    inet 127.0.0.1/8 scope host lo\n"
                        "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 9001 qdisc fq_codel state UP\n"
                        "    inet 10.1.0.40/24 brd 10.1.0.255 scope global eth0\n")
            return ("1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN\n"
                    "    inet 127.0.0.1/8 scope host lo\n"
                    "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP\n"
                    f"    inet {ANALYST_LOCAL_IP}/24 brd 192.168.1.255 scope global eth0\n"
                    "3: eth1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP\n"
                    f"    inet {ANALYST_PUBLIC_IP}/32 scope global eth1\n")
        if sub in ("r", "route"):
            return (f"default via 192.168.1.1 dev eth0\n"
                     f"192.168.1.0/24 dev eth0 proto kernel scope link src {ANALYST_LOCAL_IP}\n"
                     f"{ANALYST_PUBLIC_IP}/32 dev eth1 proto kernel scope link src {ANALYST_PUBLIC_IP}\n")
        return "ip: supported subcommands: ip a | ip addr | ip r | ip route\n"
    if cmd == "ifconfig":
        if nested:
            return ("lo: flags=73<UP,LOOPBACK,RUNNING>  mtu 65536\n"
                     "        inet 127.0.0.1  netmask 255.0.0.0\n\n"
                     "eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 9001\n"
                     "        inet 10.1.0.40  netmask 255.255.255.0  broadcast 10.1.0.255\n")
        return ("lo: flags=73<UP,LOOPBACK,RUNNING>  mtu 65536\n"
                "        inet 127.0.0.1  netmask 255.0.0.0\n\n"
                "eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500\n"
                f"        inet {ANALYST_LOCAL_IP}  netmask 255.255.255.0  broadcast 192.168.1.255\n\n"
                "eth1: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500\n"
                f"        inet {ANALYST_PUBLIC_IP}  netmask 255.255.255.255\n")
    if cmd == "ping":
        _, opts, pos = _split_flags_and_pos(args, value_flags=("c", "W"))
        tgt = pos[0] if pos else None
        if not tgt:
            return "ping: usage error: Destination address required\n"
        try:
            count = int(opts.get("c", "2"))
        except ValueError:
            count = 2
        count = max(1, min(count, 20))
        lines = [f"PING {tgt} ({tgt}) 56(84) bytes of data."]
        for seq in range(1, count + 1):
            lines.append(f"64 bytes from {tgt}: icmp_seq={seq} ttl=63 time=0.4 ms")
        lines.append(f"--- {tgt} ping statistics ---")
        lines.append(f"{count} packets transmitted, {count} received, 0% packet loss, time {count * 10}ms\n")
        return "\n".join(lines)
    if cmd == "echo":
        flags, _, rest = _split_flags_and_pos(args)
        no_nl = "n" in flags
        esc = "e" in flags
        out_parts = []
        for a in rest:
            val = _expand_env_token(a) if a.startswith("$") else a
            if esc:
                val = val.replace("\\n", "\n").replace("\\t", "\t").replace("\\\\", "\\")
            out_parts.append(val)
        res = " ".join(out_parts)
        return res if no_nl else res + "\n"
    if cmd == "env":
        return "".join(f"{k}={v}\n" for k, v in ENV.items())
    if cmd == "history":
        return "".join(f"{n + 1:>4}  {h}\n" for n, h in enumerate(STATE["history"]))
    if cmd == "export":
        for a in args:
            if "=" in a:
                k, v = a.split("=", 1)
                ENV[k] = v
            elif a in ENV:
                ENV[a] = ENV[a]
        return ""
    if cmd == "unset":
        for a in args:
            ENV.pop(a, None)
        return ""
    if cmd == "alias":
        if not args:
            return "".join(f"alias {k}='{v}'\n" for k, v in STATE["aliases"].items())
        m = re.match(r"([A-Za-z0-9_-]+)=(.*)", " ".join(args))
        if m:
            STATE["aliases"][m.group(1)] = m.group(2).strip("'\"")
        return ""
    if cmd == "which":
        if not args:
            return ""
        known = set(ALL_COMMANDS)
        out = []
        for target in args:
            if target in STATE["aliases"]:
                out.append(f"{target}: aliased to {STATE['aliases'][target]}\n")
            elif nested and target in ("aws", "curl", "nmap", "rshell"):
                out.append(f"{target} not found\n")
            elif target in known:
                out.append(f"/usr/bin/{target}\n")
            else:
                out.append(f"{target} not found\n")
        return "".join(out)
    if cmd == "man":
        if not args:
            return "What manual page do you want?\n"
        topic = args[0]
        pages = {
            "ls": "ls(1) - list directory contents. Flags: -a (all incl. . and ..), -l (long), -1 (one per line), -d (dir entry).\n",
            "cd": "cd(1) - change working directory. Supports 'cd -' to return to previous directory.\n",
            "date": "date(1) - print or set system date/time using ENV['TZ'] (defaults to Asia/Kolkata / IST).\n",
            "grep": "grep(1) - search text using regex. Flags: -i (case-insensitive), -v (invert), -n (line numbers), -c (count).\n",
            "find": "find(1) - search files and directories. Supports -name <pattern> and -type <f|d>.\n",
            "aws": "aws(1) - simulated AWS CLI (sts, logs, ec2 describe-*, configure).\n",
        }
        return pages.get(topic, f"{topic}(1) - simulated shell command. Run '{topic} --help' or 'help' for overview.\n")
    if cmd == "clear":
        return "\033[2J\033[H"
    if cmd == "help":
        return (f"{Y}AWS Simulation Lab 1{D} builtins: ls cd pwd cat echo env export alias history grep head tail wc sort uniq cut tr\n"
                "rm touch mkdir cp mv find file stat du df tree base64 md5sum sha256sum jq tee xargs which man\n"
                "id whoami hostname uname date uptime free ps ip ifconfig ping curl nmap rshell clear exit\n"
                "aws: sts, logs, ec2 describe-*  (try: aws help)\n")
    return None
