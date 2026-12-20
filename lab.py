#!/usr/bin/env python3
"""
Run this to start the lab: python3 lab.py

Starts the dashboard only. The dashboard itself starts/stops phase 1
(flower shop + mock IMDS) when you click "Start lab", and opens the phase 2
terminal once flag 1 is solved.

Before running:
  1. (Optional) Add 169.254.169.254 to your loopback interface, plus a
     redirect to the mock IMDS port, if you want the realistic metadata IP.
  2. pip install -r requirements.txt
  3. (Optional) Check "phase1_target_url" in config/settings.json matches
     the WEB_PORT in phase1/config.py.
"""

import subprocess
import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
DASHBOARD_APP = BASE_DIR / "dashboard" / "app.py"

with open(BASE_DIR / "config" / "settings.json") as f:
    SETTINGS = json.load(f)


def check_setup():
    warnings = []
    phase1_script = BASE_DIR / "phase1" / "run.py"
    if not phase1_script.exists():
        warnings.append(
            f"  - {phase1_script} not found yet. The dashboard will still load; "
            f"\"Start lab\" will show an error until you add it."
        )
    phase2_script = BASE_DIR / "phase2" / "aws_simulation_lab_1.py"
    if not phase2_script.exists():
        warnings.append(
            f"  - {phase2_script} not found yet. Phase 1 will still work; "
            f"the phase 2 terminal will show an error until you add it."
        )
    with open(BASE_DIR / "config" / "flags.json") as f:
        flags = json.load(f)
    unset = [k for k, v in flags.items() if k.startswith("flag_") and v["sha256"].startswith("REPLACE_WITH")]
    if unset:
        warnings.append(
            f"  - {len(unset)} flag(s) in config/flags.json still need their real SHA-256 hash: "
            f"{', '.join(unset)}."
        )
    return warnings


def main():
    warnings = check_setup()
    if warnings:
        print("Setup notes (the lab will still start):")
        for w in warnings:
            print(w)
        print()

    port = SETTINGS["dashboard_port"]
    print(f"Starting dashboard on http://127.0.0.1:{port}")
    print("Ctrl+C to stop.\n")
    try:
        subprocess.run([sys.executable, str(DASHBOARD_APP)])
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
