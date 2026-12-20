"""Command group: aws, curl, nmap, rshell."""

from aws_lab.aws.cli import run_aws
from aws_lab.shell.filesystem import active_fs_and_dirs
from aws_lab.shell.net_tools import do_curl, do_nc, do_nmap, do_rshell


def handle_network(cmd, args, stdin, nested):
    fsset, dset, mtimes = active_fs_and_dirs()
    if cmd == "aws":
        return run_aws(args)
    if cmd == "curl":
        return do_curl(args)
    if cmd == "nmap":
        return do_nmap(args)
    if cmd == "rshell":
        return do_rshell(args)
    if cmd == "nc":
        return do_nc(args)
    return None
