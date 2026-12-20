"""STS operations."""

from aws_lab.aws.permissions import _ident_arn, has_action
from aws_lab.config import ACCOUNT, randhex, randtok
from aws_lab.data.identities import FLAG2, KEYS
from aws_lab.errors import AwsError
from aws_lab.utils import now_iso


# ----------------------------------------------------------------- sts
def sts_caller(i, a, p):
    # sts:GetCallerIdentity needs no IAM policy in real AWS - any valid,
    # correctly-signed request succeeds, so there is no allow() check here.
    return {"UserId": i["uid"], "Account": ACCOUNT, "Arn": _ident_arn(i)}


def sts_assume_role(i, a, p):
    ok = has_action(i, "sts:AssumeRole")
    role_arn = a.get("role-arn", "")
    if not ok or role_arn not in i.get("assumable_roles", set()):
        raise AwsError(
            "AccessDenied",
            f"User: {_ident_arn(i)} is not authorized to perform: sts:AssumeRole on resource: {role_arn}",
            "AssumeRole",
        )
    session = a.get("role-session-name", "session")
    role_name = role_arn.split("/")[-1]
    new_kid = "ASIA" + randhex(16).upper()
    new_secret = randtok(40)
    new_token = "FQoGZXIvYXdzEBYaD" + randtok(250) + "=="
    actions = {"ec2:Describe*"}   # matches the NetworkAuditReadOnly policy document
    log_groups = None
    if role_name == "NetworkAuditRole":
        actions |= {"logs:DescribeLogGroups", "logs:DescribeLogStreams",
                    "logs:GetLogEvents", "logs:FilterLogEvents",
                    "iam:ListUsers", "iam:GetUser", "iam:ListRoles", "iam:GetRole",
                    "iam:ListAttachedUserPolicies", "iam:ListAttachedRolePolicies",
                    "iam:ListPolicies", "iam:GetPolicy", "iam:GetPolicyVersion",
                    "iam:ListRolePolicies", "iam:ListUserPolicies"}
        log_groups = {"/aws/cloudtrail/management-events"}
    KEYS[new_kid] = {
        "kind": "assumed", "secret": new_secret, "session_token": new_token,
        "user": role_name, "role": role_name, "session": session,
        "uid": f"AROA{randhex(13).upper()}:{session}",
        "actions": actions,
        "log_groups": log_groups,
    }
    return {
        "Credentials": {"AccessKeyId": new_kid, "SecretAccessKey": new_secret,
                         "SessionToken": new_token, "Expiration": now_iso()},
        "AssumedRoleUser": {"AssumedRoleId": KEYS[new_kid]["uid"],
                             "Arn": f"arn:aws:sts::{ACCOUNT}:assumed-role/{role_name}/{session}",
                             "Tags": [{"Key": "session-flag", "Value": FLAG2}]},
    }
