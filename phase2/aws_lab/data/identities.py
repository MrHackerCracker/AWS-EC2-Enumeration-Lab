"""Flags and the credential chain (access keys, secrets, tokens)."""

from aws_lab.config import ACCOUNT


# =====================================================================
#  IDENTITIES / CREDENTIAL CHAIN
# =====================================================================
FLAG1 = "FLAG2{logs_sometimes_reveal_what_we_should_not_see}"


FLAG2 = "FLAG3{assumerole_session_tag_slip}"


# FLAG3 lives on sg-92cd6b3afd4b80347's (legacy-monitoring-sg) Tags above.
FLAG4 = "FLAG5{internal_tool_rce_pwned_build_dev_01}"


KEYS = {
    # cred #1: retrieved from EC2 IMDS - a role with no IAM permissions, scoped to CloudWatch Logs read.
    "ASIAQJ4K7N2PX9VLM3RT": {
        "kind": "role", "secret": "k3Jp9Vn+XqT2sLw8YbRc1UaFo4MjG7iNt0ZyHd5e",
        "session_token": ("FQoGZXIvYXdzEBYaDPo1UqKskXTsgmz1QyLCAdqnpf0bWnXslemon47dkmH3ov2x"
                           "P1vK6aT0pAVtxVgY94W2nT2FQWwLQ4vXszuUakPz3FtLNyEqcN8VZn2oVpXoLv71"
                           "0JxAcTfT3VrtDNcgvQnB9uHLrFvEomFqoZPp8ZK4cQMx0E8tF9Rk7G0ENbHyVWqL"
                           "cQsZtJ4cRv1KxGdP3LwYnBhMzSqTjX0ActgFvQnUeKr8YdLpN2hXb5MoVwCj=="),
        "user": "ec2-webserver-logs-role", "role": "ec2-webserver-logs-role", "session": "i-644e040574ac19383",
        "uid": "AROAQJ4K7N2PX9VLM3RT:i-644e040574ac19383",
        # NOTE: sts:GetCallerIdentity is intentionally not gated on "actions" -
        # in real AWS it always succeeds given a valid signature; see sts_caller().
        "actions": {
            "logs:DescribeLogGroups",
            "logs:DescribeLogStreams",
            "logs:GetLogEvents",
            "logs:FilterLogEvents",
        },
        "log_groups": {"/aws/ec2/webserver-logs"},
    },
    # leaked inside the misrouted CloudWatch log stream - a service account with a
    # little baseline read access of its own (consistent with a "netaudit" account
    # already being involved in shipping these logs), plus the ability to pivot
    # into a role with much broader access.
    "AKIAR8Y2CFP6NQX4WL9D": {
        "kind": "user", "secret": "Tn7Qd2Xs+Vk9LwRb3YeHc5UaMo1FjG8iPt4ZoRxD6",
        "user": "svc-netaudit", "uid": "AIDAR8Y2CFP6NQX4WL9D",
        "actions": {"sts:AssumeRole", "logs:DescribeLogGroups", "logs:DescribeLogStreams",
                    "logs:GetLogEvents", "logs:FilterLogEvents"},
        "log_groups": {"/aws/ec2/webserver-logs"},
        "assumable_roles": {"arn:aws:iam::%s:role/NetworkAuditRole" % ACCOUNT},
    },
}
