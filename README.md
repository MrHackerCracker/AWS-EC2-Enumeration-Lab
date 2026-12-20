# Cloud Pentest Lab

A self-contained, **fully local** cloud penetration-testing lab. Nothing in it touches real AWS or the real internet: every account, key, VPC, instance and vulnerability is fabricated and lives on your own machine.

The lab has two phases, a web dashboard that ties them together, and five flags to capture along the way.

| Phase | What it is | How you interact with it |
|---|---|---|
| **Phase 1** | A vulnerable web application plus a mock EC2 metadata service | Your browser and a proxy such as Burp Suite |
| **Phase 2** | A simulated Linux shell with a simulated AWS CLI and a fabricated multi-VPC environment | A terminal embedded in the dashboard (unlocked by solving Phase 1) |
| **Dashboard** | Login, progress tracking, flag submission and gating, start/stop controls, terminal bridge | `http://127.0.0.1:7000` |

> **This repository contains no walkthrough.** The guide below only covers installing, configuring and running the lab. Figuring out the rest is the exercise.

---

## Table of contents

1. [Safety notice](#1-safety-notice)
2. [Requirements](#2-requirements)
3. [Project layout](#3-project-layout)
4. [Installation](#4-installation)
5. [Network setup (metadata address and port 80)](#5-network-setup-metadata-address-and-port-80)
6. [Configuration](#6-configuration)
7. [Running the lab](#7-running-the-lab)
8. [Using the dashboard](#8-using-the-dashboard)
9. [Ports and processes at a glance](#9-ports-and-processes-at-a-glance)
10. [Resetting, stopping and cleaning up](#10-resetting-stopping-and-cleaning-up)
11. [Running the pieces separately (development)](#11-running-the-pieces-separately-development)
12. [Troubleshooting](#12-troubleshooting)
13. [Publishing your own copy to GitHub](#13-publishing-your-own-copy-to-github)
14. [FAQ](#14-faq)
15. [Disclaimer and license](#15-disclaimer-and-license)

---

## 1. Safety notice

- The lab contains **deliberately vulnerable code**. Run it on a personal machine or, better, inside a virtual machine. Do not run it on a production server or a shared network.
- The dashboard binds to `127.0.0.1` only. The Phase 1 web app and mock metadata service bind to `0.0.0.0` (all interfaces) so they behave like real hosts. If you are on an untrusted network, either run the lab in a VM with host-only or NAT networking, or block ports `80` and `8080` from outside with your firewall.
- All credentials, account IDs and hostnames inside the lab are fake. Do not reuse them anywhere real.
- Only use the techniques you learn here against systems you own or have written permission to test.

---

## 2. Requirements

| Item | Requirement |
|---|---|
| Operating system | **Linux** or **macOS**. The terminal bridge uses `pty`, `fcntl` and `termios`, which are not available on native Windows. Windows users: use **WSL2** (Ubuntu recommended) or a Linux VM. |
| Python | 3.10 or newer (developed and tested on 3.12) |
| pip | Any recent version |
| Git | To clone the repository |
| Browser | Any modern browser (the terminal tab uses WebSockets) |
| Proxy tool | Burp Suite (Community is fine), OWASP ZAP, or similar. Needed for Phase 1. |
| Privileges | `sudo` or an alternative for binding port 80 (see [section 5](#5-network-setup-metadata-address-and-port-80)) |

Python packages (installed from `requirements.txt`):

```
flask
flask-sock
requests
werkzeug
jmespath
```

`jmespath` powers the `--query` option in the simulated AWS CLI. Without it, `--query` prints a warning instead of filtering.

---

## 3. Project layout

```
cloud-pentest-lab/
├── lab.py                     <- start here: launches the dashboard
├── requirements.txt
├── README.md
├── CHANGES.md                 <- changelog for the current build
├── config/
│   ├── settings.json          <- dashboard port, Phase 1 target URL
│   └── flags.json             <- SHA-256 hashes of the five flags
├── dashboard/                 <- login, progress, flag gating, terminal bridge
│   ├── app.py
│   ├── db.py                  <- SQLite helper (creates dashboard/lab.db)
│   ├── static/
│   └── templates/
├── phase1/                    <- web app + mock metadata service
│   ├── run.py                 <- entry point the dashboard starts
│   ├── config.py              <- ports and fake account details
│   ├── flowershop.py
│   └── imds_mock.py
└── phase2/                    <- simulated shell and AWS CLI
    ├── aws_simulation_lab_1.py  <- entry point the dashboard attaches to the terminal
    └── aws_lab/               <- the simulation package (shell, aws cli, data, services)
```

---

## 4. Installation

### 4.1 Clone the repository

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 4.2 Create a virtual environment

Using a virtual environment keeps the lab's dependencies away from your system Python.

```bash
python3 -m venv venv
source venv/bin/activate
```

On Debian/Ubuntu, if the command fails, install the venv module first:

```bash
sudo apt update && sudo apt install -y python3-venv python3-pip
```

Your prompt should now start with `(venv)`.

### 4.3 Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4.4 Verify the install

```bash
python3 -c "import flask, flask_sock, requests, werkzeug, jmespath; print('dependencies OK')"
```

You should see `dependencies OK`.

You can also check that the Phase 2 simulation starts on its own:

```bash
cd phase2
python3 aws_simulation_lab_1.py
```

You should get a shell prompt (`analyst@thecyberhub:~$`). Type `exit` to leave, then `cd ..` to go back to the project root.

---

## 5. Network setup (metadata address and port 80)

Phase 1 includes a mock version of the EC2 instance metadata service. To behave like the real thing it is meant to answer on the well-known link-local address **`169.254.169.254`**, port **80**. There are two small pieces of host setup: the address, and port 80.

### 5.1 Add the metadata address to your loopback interface

**Linux**

```bash
sudo ip addr add 169.254.169.254/32 dev lo
```

**macOS**

```bash
sudo ifconfig lo0 alias 169.254.169.254
```

Check it worked:

```bash
ip addr show lo | grep 169.254      # Linux
ifconfig lo0 | grep 169.254         # macOS
```

> **This does not survive a reboot.** Re-run the command after restarting, or make it persistent (for example with a systemd unit or a netplan/NetworkManager entry on Linux). The lab will still start without it, but the metadata address will not respond.

To remove it later:

```bash
sudo ip addr del 169.254.169.254/32 dev lo      # Linux
sudo ifconfig lo0 -alias 169.254.169.254        # macOS
```

### 5.2 Make port 80 available to the mock metadata service

Port 80 is a privileged port, and the dashboard starts Phase 1 as a normal child process of whoever ran `lab.py`. Pick **one** of these options.

#### Option A: run the lab as root (simplest)

```bash
sudo ./venv/bin/python lab.py
```

Use the full path to the venv's Python, because plain `sudo python3` would use the system interpreter and miss your installed packages. Downsides: files the lab creates (`dashboard/lab.db`, `phase2/broker.db`) end up owned by root. If you later run without `sudo`, fix ownership with `sudo chown -R $USER:$USER .`.

#### Option B: keep the lab unprivileged and redirect port 80 (Linux)

1. Change the metadata port in `phase1/config.py`:

   ```python
   IMDS_PORT = 1338    # was 80
   ```

2. Redirect traffic aimed at the metadata address on port 80 to that port:

   ```bash
   sudo iptables -t nat -A OUTPUT -d 169.254.169.254 -p tcp --dport 80 -j REDIRECT --to-ports 1338
   ```

3. Run the lab normally without sudo: `python3 lab.py`.

To remove the rule later:

```bash
sudo iptables -t nat -D OUTPUT -d 169.254.169.254 -p tcp --dport 80 -j REDIRECT --to-ports 1338
```

The rule is lost on reboot unless you persist it (for example with `iptables-persistent`). On systems that use `nftables` only, translate the rule accordingly.

#### Option C: allow Python to bind low ports (Linux, use with care)

```bash
sudo setcap 'cap_net_bind_service=+ep' "$(readlink -f ./venv/bin/python3)"
```

This lets that specific interpreter bind ports below 1024 for every program that uses it. It is acceptable inside a throwaway VM. Prefer Option A or B on a daily-driver machine.

#### macOS note

On recent macOS versions, binding port 80 as a normal user is allowed on some releases, but not reliably. If `Start lab` fails with a permission error, use Option A.

---

## 6. Configuration

### 6.1 `config/settings.json`

```json
{
  "phase1_target_url": "http://127.0.0.1:8080/",
  "dashboard_port": 7000
}
```

| Key | Meaning |
|---|---|
| `phase1_target_url` | The link the dashboard shows for the Phase 1 target. It must match the web app's port (`WEB_PORT` in `phase1/config.py`, default `8080`). The dashboard only displays this link; it does not proxy anything. |
| `dashboard_port` | Port the dashboard listens on (always on `127.0.0.1`). |

### 6.2 `phase1/config.py`

| Setting | Default | Meaning |
|---|---|---|
| `WEB_PORT` | `8080` | Port of the Phase 1 web application |
| `IMDS_PORT` | `80` | Port of the mock metadata service |

If you change `WEB_PORT`, update `phase1_target_url` in `settings.json` to match.

### 6.3 `config/flags.json`

This file stores a **SHA-256 hash** of each flag, never the flag text, so the dashboard can validate submissions without exposing answers. It ships pre-filled and matches the flags in the code.

You only need to touch it if you **change a flag** in the source. To regenerate a hash:

```bash
python3 -c "import hashlib,sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest())" 'FLAG{your-new-flag}'
```

Paste the result into the matching `sha256` field. Flags are compared exactly, so watch for stray spaces and quote characters.

### 6.4 Environment variables

| Variable | Purpose |
|---|---|
| `LAB_SECRET_KEY` | Secret used to sign dashboard session cookies. If unset, a built-in default is used. Set your own if anyone else can reach your machine. |

```bash
export LAB_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
```

---

## 7. Running the lab

From the project root, with the virtual environment active:

```bash
python3 lab.py            # or: sudo ./venv/bin/python lab.py   (see section 5.2, option A)
```

Expected output:

```
Starting dashboard on http://127.0.0.1:7000
Ctrl+C to stop.
```

If a required file is missing or a flag hash is still a placeholder, `lab.py` prints a "Setup notes" list first. These are warnings, and the dashboard still starts.

Then:

1. Open **http://127.0.0.1:7000** in your browser.
2. Click **Register** and create an account.
3. Log in and click **Start lab**. This launches Phase 1 (web app and mock metadata service).
4. Point your proxy and browser at the Phase 1 target URL shown on the dashboard.

Phase 1's own console output (including its start-up errors) appears in the terminal where you ran `lab.py`.

---

## 8. Using the dashboard

| Area | What it does |
|---|---|
| **Register / Login** | Local accounts stored in a SQLite file (`dashboard/lab.db`). Nothing leaves your machine. |
| **Start lab / Stop lab** | Starts or stops the Phase 1 processes. Stop sends a terminate signal, then a kill if the process does not exit. |
| **Flag inputs** | Five flags, revealed one at a time. Each field appears only after the previous flag is solved. Submissions are checked against the hashes in `config/flags.json`. |
| **Terminal panel** | Unlocked after Flag 1. Opens a full-screen terminal tab connected over a WebSocket to the Phase 2 simulation. Each tab gets its own fresh simulated session. |
| **Reset progress** | Clears your captured flags without touching running processes. |

Terminal tips:

- `help` lists the available shell commands and the AWS CLI services.
- `Tab` completes commands and AWS operations; the up arrow recalls history.
- `exit` or `Ctrl+D` ends the session. Closing the browser tab ends it too.
- Session state, including any credentials you configure, lives in memory only and is wiped when the terminal closes.

---

## 9. Ports and processes at a glance

| Component | Address | Started by | Notes |
|---|---|---|---|
| Dashboard | `127.0.0.1:7000` | `lab.py` | Change in `config/settings.json` |
| Phase 1 web app | `0.0.0.0:8080` | Dashboard (**Start lab**) | Change `WEB_PORT` in `phase1/config.py` |
| Mock metadata service | `0.0.0.0:80` | Dashboard (**Start lab**) | Reached at `169.254.169.254` after [section 5](#5-network-setup-metadata-address-and-port-80) |
| Phase 2 simulation | none (stdin/stdout via a pty) | Dashboard (terminal tab) | One process per open terminal; ends when the socket closes |

---

## 10. Resetting, stopping and cleaning up

**Stop everything cleanly**

- Click **Stop lab** in the dashboard, then press `Ctrl+C` in the terminal running `lab.py`.

**Reset your progress**

- Use **Reset progress** on the dashboard, or delete the databases while the lab is stopped:

  ```bash
  rm -f dashboard/lab.db phase2/broker.db phase2/broker.db-shm phase2/broker.db-wal
  ```

  They are recreated automatically on the next start. Deleting `dashboard/lab.db` removes all registered accounts.

**Remove the network changes**

- Delete the loopback address and, if you used Option B, the `iptables` rule. The removal commands are in [section 5](#5-network-setup-metadata-address-and-port-80).

**Uninstall completely**

```bash
deactivate                    # leave the virtual environment
cd .. && rm -rf <your-repo-name>
```

---

## 11. Running the pieces separately (development)

Handy while hacking on the lab. Note that these paths **bypass the dashboard's flag gating**.

```bash
# Phase 1 only (both services, from the phase1 folder)
cd phase1 && python3 run.py            # add sudo if IMDS_PORT is 80

# Phase 2 only (the simulated shell)
cd phase2 && python3 aws_simulation_lab_1.py
```

You can also run the Phase 1 services individually with `python3 flowershop.py` and `python3 imds_mock.py`.

To add features to Phase 2, see the module map in `phase2/README.md`. In short: shell commands go in `phase2/aws_lab/shell/commands/`, and AWS operations are written in `phase2/aws_lab/aws/services/` and registered in `HANDLERS` in `phase2/aws_lab/aws/cli.py`.

---

## 12. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'flask'` (or another package) | Virtual environment not active, or you used `sudo python3` | Run `source venv/bin/activate`; with sudo, use `sudo ./venv/bin/python lab.py` |
| **Start lab** says `run.py exited immediately` | Port 80 or 8080 is unavailable or not permitted | Read the error in the `lab.py` terminal. Free the port, or use a [section 5.2](#52-make-port-80-available-to-the-mock-metadata-service) option |
| `PermissionError: [Errno 13]` on port 80 | Not running with privileges | Use option A, B or C in section 5.2 |
| `OSError: [Errno 98] Address already in use` | Another program (or a previous lab run) holds the port | Find it with `sudo ss -ltnp \| grep -E ':(80\|8080\|7000)\b'`, stop it, then retry |
| Dashboard port already in use | Another service on 7000 | Change `dashboard_port` in `config/settings.json` |
| Phase 1 site loads but the metadata address does not answer | Loopback alias missing (common after a reboot) or port redirect missing | Re-run the commands in [section 5.1](#51-add-the-metadata-address-to-your-loopback-interface) and check with `ip addr show lo` |
| Metadata address answers in `curl` but not through your proxy | Proxy is sending requests to the wrong interface, or bypass rules exclude link-local addresses | Check your proxy's upstream and "do not proxy" settings |
| Terminal tab is blank or shows a connection error | WebSocket blocked, or Phase 2 script missing or crashed | Make sure `phase2/aws_simulation_lab_1.py` exists; run it by hand ([section 11](#11-running-the-pieces-separately-development)) to see any Python error; avoid browser extensions that block WebSockets |
| `ImportError: No module named 'pty'` / `termios` | Running on native Windows | Use WSL2 or a Linux VM |
| `aws ... --query` prints `pip install jmespath` | `jmespath` is missing | `pip install jmespath` inside the virtual environment |
| Flags are rejected even though they look right | Hash in `config/flags.json` does not match, or extra whitespace | Re-generate the hash ([section 6.3](#63-configflagsjson)); copy the flag exactly |
| Terminal output shows odd characters or wrong width | Terminal size not negotiated | Resize the browser window or reopen the terminal tab |
| `sqlite3.OperationalError: unable to open database file` or "readonly database" | Database files owned by root from an earlier `sudo` run | `sudo chown -R $USER:$USER .` or delete the `.db` files while the lab is stopped |
| Dashboard is slow to start after `Ctrl+C` | Phase 1 child processes still running | Click **Stop lab** first, or `pkill -f phase1/run.py` |

Still stuck? Open an issue and include your OS, Python version (`python3 --version`), the full terminal output from `lab.py`, and what you tried.

---

## 13. Publishing your own copy to GitHub

If you fork or publish this lab, read this first.

### 13.1 The answers live in the source

The flags, fake credentials and vulnerable code paths are **plain text in the repository**, so anyone who can read the code can spoil the lab. Before you publish:

- Prefer a **private** repository if you are using this for a class, a workshop or a paid course.
- If the repo must be public, change every flag to a value of your own and regenerate `config/flags.json`. Changing flags on a public fork also lets you detect copied answers.
- Delete the "what's actually going on" spoiler section in `phase1/README.md` and the placeholder `phase1/PLACE_YOUR_FILES_HERE.txt`, or move them to a separate branch for instructors.
- Keep Phase 1's `README.md` challenge text vague if you want players to discover things themselves.

### 13.2 Recommended `.gitignore`

```gitignore
# Python
__pycache__/
*.pyc
venv/
.venv/

# Lab runtime data (accounts, progress, simulated listeners)
dashboard/lab.db
phase2/broker.db
phase2/broker.db-shm
phase2/broker.db-wal

# Editors / OS
.vscode/
.idea/
.DS_Store
```

### 13.3 First push

```bash
git init
git add .
git commit -m "Initial commit: cloud pentest lab"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

Before pushing, run `git status` and confirm that no `.db` files, virtual environments or personal notes are staged.

### 13.4 Suggested repository settings

- Add topics such as `cloud-security`, `pentesting`, `aws`, `ctf`, `ssrf`, `lab`.
- Add a `LICENSE` file (MIT is a common choice for educational labs).
- Turn on Issues so learners can report setup problems.
- Add a short note at the top of the repo description: "Local lab. All data fabricated. No real AWS involved."

---

## 14. FAQ

**Does this need an AWS account or internet access?**
No. Everything runs locally. The only network traffic is between your browser, your proxy and the lab's own processes on your machine.

**Can I run it in Docker?**
There is no official Docker setup yet. A container would need port 80 inside the container and the `169.254.169.254` address on its loopback, so it is doable, but not covered here. Contributions are welcome.

**Can multiple people use one instance?**
Accounts and progress are per user, but the simulated environment itself is shared in Phase 1, and the dashboard is bound to localhost. For a classroom, give each learner their own VM or container.

**Do I have to use Burp Suite?**
Any intercepting proxy works. The point is being able to see and edit the traffic your browser generates.

**Why did the metadata address stop working after a reboot?**
The loopback alias and any `iptables` rule are runtime settings. Re-apply them, or make them persistent.

**Where is my progress stored?**
In `dashboard/lab.db` (accounts and captured flags). Simulated Phase 2 state is in memory and resets with every terminal session.

---

## 15. Disclaimer and license

This project is for **education and authorized security training only**. The authors are not responsible for misuse. All systems, names, IDs, keys and vulnerabilities in the lab are fictional.

License: add your chosen license here (for example, MIT).
