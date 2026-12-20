"""Mutable shared state: session STATE, environment, and the local fake filesystem."""

import time

from aws_lab.config import REGION

ANALYST_LOCAL_IP = "192.168.1.50"    # the analyst's own LAN-side address (eth0)
ANALYST_PUBLIC_IP = "103.56.92.18"   # same box as seen from the internet - must
                                      # match remote.ANALYST_IP for the reverse
                                      # shell callback to be recognised


STATE = {
    "cwd": "/home/analyst",
    "oldpwd": "/home/analyst",
    "region": REGION,
    "output": "json",
    "creds": None,
    "history": [],
    "nested": None,
    "found_rce_vuln": False,
    "remote_root": False,
    "aliases": {},
    "executing": False,
}


ENV = {"HOME": "/home/analyst", "USER": "analyst", "SHELL": "/bin/bash", "TZ": "Asia/Kolkata"}


FS = {
    "/home/analyst/.bash_history":
        "ls -la\naws configure list\n",
    "/home/analyst/.bashrc":
        "# ~/.bashrc: executed by bash(1) for non-login shells.\n"
        "export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\n"
        "export TZ=Asia/Kolkata\n"
        "alias ll='ls -la'\n",
    "/home/analyst/.profile":
        "# ~/.profile: executed by the command interpreter for login shells.\n"
        "if [ -f \"$HOME/.bashrc\" ]; then\n"
        "    . \"$HOME/.bashrc\"\n"
        "fi\n",
    "/etc/passwd":
        "root:x:0:0:root:/root:/bin/bash\n"
        "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
        "nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin\n"
        "analyst:x:1000:1000:Security Analyst:/home/analyst:/bin/bash\n",
    "/etc/group":
        "root:x:0:\n"
        "adm:x:4:analyst\n"
        "sudo:x:27:analyst\n"
        "analyst:x:1000:\n",
    "/etc/hosts":
        "127.0.0.1\tlocalhost\n"
        "192.168.1.50\tthecyberhub\n"
        "10.2.0.15\tbastion-01.internal bastion-01\n"
        "10.0.0.20\tweb-prod-01.internal web-prod-01\n"
        "10.0.2.30\tapi-prod-01.internal api-prod-01\n"
        "10.1.0.40\tbuild-dev-01.internal build-dev-01\n",
    "/etc/os-release":
        "PRETTY_NAME=\"Ubuntu 24.04.1 LTS\"\n"
        "NAME=\"Ubuntu\"\n"
        "VERSION_ID=\"24.04\"\n"
        "VERSION=\"24.04.1 LTS (Noble Numbat)\"\n"
        "ID=ubuntu\n"
        "ID_LIKE=debian\n",
    "/etc/resolv.conf":
        "nameserver 10.2.2.53\n"
        "nameserver 169.254.169.253\n"
        "search ec2.internal\n",
}


DIRS = {"/", "/home", "/home/analyst", "/etc"}


_BASE_TS = time.time()


MTIMES = {p: _BASE_TS for p in list(FS) + list(DIRS)}
