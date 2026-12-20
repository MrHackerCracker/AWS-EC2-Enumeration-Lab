"""Interactive loop, SIGINT handling and main()."""

import signal
import sys

from aws_lab.config import D, G, R
from aws_lab.errors import CommandInterrupted
from aws_lab.shell.completion import setup_autocomplete, sync_bash_history
from aws_lab.shell.parser import read_shell_line, run_line
from aws_lab.shell.prompt import _prompt_str
from aws_lab.state import STATE


def sigint_handler(sig, frame):
    if STATE.get("executing"):
        raise CommandInterrupted()
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGINT, sigint_handler)
    setup_autocomplete()
    print(f"{G}=== aws_simulation_lab_1.py :: AWS Network Pentest Simulation ==={D}")
    print("Everything here (keys, accounts, hosts, vulns) is fabricated for lab practice. Nothing touches real AWS.")
    print("Type 'help' for commands. Hint: 'aws configure' with the role creds you pulled from the IMDS in phase 1.\n")
    while True:
        try:
            line = read_shell_line(_prompt_str())
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print("^C")
            continue
        if not line.strip():
            continue
        sync_bash_history(line)
        STATE["executing"] = True
        try:
            out = run_line(line)
        except SystemExit:
            STATE["executing"] = False
            break
        except KeyboardInterrupt:
            out = "^C\n"
        except Exception as e:
            out = f"{R}internal error: {e}{D}\n"
        finally:
            STATE["executing"] = False
        sys.stdout.write(out)
    print("logout")
