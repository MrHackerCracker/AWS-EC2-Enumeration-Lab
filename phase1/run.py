"""
================================================================================
 Lab Part 1: SSRF -> EC2 IAM Role Credential Theft
================================================================================
 This is the ONLY file you need to run. It imports the two services from
 their own modules and starts both at once:

   config.py      - shared ports & fake AWS data
   imds_mock.py   - the mock EC2 metadata service      -> http://127.0.0.1:80
   flowershop.py  - the "Bloom & Co." website           -> http://127.0.0.1:8080
   run.py         - (this file) starts both together

 Somewhere on the website is ONE genuinely exploitable SSRF. Everything
 else that looks like it might take a URL either doesn't fetch anything
 server-side, or does so safely. Find it, then redirect it at the
 metadata service to pull out the IAM role credentials.

     pip install flask requests
     sudo python3 run.py        # sudo/admin needed because of port 80

 (No sudo needed if you change IMDS_PORT in config.py to something like 1338.)
================================================================================
"""

import socket
import sys
import threading
import time

import config
from imds_mock import imds
from flowershop import web


def _port_is_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def run_imds():
    imds.run(host="0.0.0.0", port=config.IMDS_PORT, debug=False, use_reloader=False)


def run_web():
    web.run(host="0.0.0.0", port=config.WEB_PORT, debug=False, use_reloader=False)


BANNER = f"""
================================================================================
  LAB IS UP
================================================================================
  Bloom & Co. website : http://127.0.0.1:{config.WEB_PORT}/
  Mock IMDS (direct)  : http://127.0.0.1:{config.IMDS_PORT}/latest/meta-data/

  Somewhere on the website a feature makes a server-side request to a URL
  you control. Find it, then redirect it at the metadata service above to
  extract the IAM role credentials.

  Watch this console — every hit on the mock IMDS prints a line below,
  so you'll know the moment your payload lands.
  Ctrl+C to stop both services.
================================================================================
"""


if __name__ == "__main__":
    if config.IMDS_PORT < 1024 and not sys.platform.startswith("win"):
        print(f"[!] Binding port {config.IMDS_PORT} requires root/admin privileges "
              f"(run with sudo), unless you change IMDS_PORT in config.py.")

    for name, port in (("website", config.WEB_PORT), ("IMDS", config.IMDS_PORT)):
        if not _port_is_free(port):
            print(f"[!] Port {port} ({name}) looks like it's already in use — "
                  f"stop whatever's using it or change the port in config.py.")

    t = threading.Thread(target=run_imds, daemon=True)
    t.start()
    time.sleep(0.5)
    print(BANNER, flush=True)
    run_web()
