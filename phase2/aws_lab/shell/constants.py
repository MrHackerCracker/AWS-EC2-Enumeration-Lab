"""Command and AWS service/operation name lists (used by help, which, tab-completion)."""


# =====================================================================
#  LINUX SHELL LAYER
# =====================================================================
ALL_COMMANDS = [
    "ls", "cd", "pwd", "cat", "echo", "env", "export", "alias", "history",
    "grep", "head", "tail", "wc", "sort", "uniq", "cut", "tr", "rm", "touch",
    "mkdir", "cp", "mv", "find", "file", "stat", "du", "df", "tree", "base64",
    "md5sum", "sha256sum", "jq", "tee", "xargs", "which", "man", "id", "whoami",
    "hostname", "uname", "date", "uptime", "free", "ps", "ip", "ifconfig", "ping", "curl",
    "nmap", "rshell", "nc", "sudo", "su", "clear", "exit", "logout", "unset", "help", "aws",
]


AWS_SERVICES = ["sts", "logs", "ec2", "iam", "configure"]


AWS_OPERATIONS = {
    "sts": ["get-caller-identity", "assume-role"],
    "logs": ["describe-log-groups", "describe-log-streams", "get-log-events", "filter-log-events"],
    "ec2": [
        "describe-instances", "describe-vpcs", "describe-subnets",
        "describe-security-groups", "describe-route-tables",
        "describe-internet-gateways", "describe-nat-gateways",
        "describe-vpc-peering-connections",
        "describe-images", "describe-addresses", "describe-network-interfaces",
        "describe-network-acls", "describe-vpc-endpoints", "describe-regions",
        "describe-volumes", "describe-snapshots", "describe-snapshot-attribute",
    ],
    "iam": [
        "get-user", "list-users", "get-role", "list-roles",
        "list-attached-role-policies", "list-attached-user-policies",
        "list-policies", "get-policy", "get-policy-version",
        "list-role-policies", "list-user-policies",
    ],
    "configure": ["list", "get", "set"],
}
