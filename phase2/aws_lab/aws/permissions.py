"""Identity resolution and per-service allow/deny checks."""

from fnmatch import fnmatchcase

from aws_lab.config import ACCOUNT, REGION
from aws_lab.data.identities import KEYS
from aws_lab.errors import AwsError
from aws_lab.state import ENV, STATE


# ----------------------------------------------------------------- auth/perms
def has_action(ident, action):
    """True if the identity's actions allow `action` (supports '*' and 'ec2:Describe*')."""
    acts = ident["actions"]
    if acts == "*":
        return True
    return any(fnmatchcase(action, pat) for pat in acts)


def current_ident(op):
    kid = ENV.get("AWS_ACCESS_KEY_ID") or (STATE["creds"] or {}).get("id")
    sec = ENV.get("AWS_SECRET_ACCESS_KEY") or (STATE["creds"] or {}).get("secret")
    if not kid or not sec:
        raise AwsError("NoCreds", 'Unable to locate credentials. You can configure credentials by running "aws configure".')
    k = KEYS.get(kid)
    if not k:
        raise AwsError("InvalidClientTokenId", "The security token included in the request is invalid.", op)
    if k["secret"] != sec:
        raise AwsError("SignatureDoesNotMatch", "The request signature we calculated does not match the signature you provided.", op)
    if k.get("session_token"):
        tok = ENV.get("AWS_SESSION_TOKEN") or (STATE["creds"] or {}).get("token")
        if tok != k["session_token"]:
            raise AwsError("InvalidToken", "The security token included in the request is expired or invalid.", op)
    return k


def _ident_arn(ident):
    if ident["kind"] in ("assumed", "role"):
        return f"arn:aws:sts::{ACCOUNT}:assumed-role/{ident['role']}/{ident['session']}"
    return f"arn:aws:iam::{ACCOUNT}:user/{ident['user']}"


def allow_logs(ident, action, op, log_group=None):
    """CloudWatch Logs permission check. Real AWS AccessDeniedException messages
    end with 'because no identity-based policy allows the <action> action.'"""
    allowed = has_action(ident, action)
    has_resource = True
    if allowed and log_group and ident.get("log_groups") not in (None, "*"):
        has_resource = log_group in ident["log_groups"]
    if allowed and has_resource:
        return
    arn = _ident_arn(ident)
    res = f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:{log_group}:*" if log_group else "*"
    raise AwsError(
        "AccessDeniedException",
        f"User: {arn} is not authorized to perform: {action} on resource: {res} "
        f"because no identity-based policy allows the {action} action",
        op,
    )


def allow_ec2(ident, action, op):
    """EC2 permission check. Real EC2 'describe-*' denials are a generic
    UnauthorizedOperation with no ARN/action detail in the message."""
    ok = has_action(ident, action)
    if not ok:
        raise AwsError("UnauthorizedOperation", "You are not authorized to perform this operation.", op)


def allow_iam(ident, action, op):
    """IAM permission check. Real IAM AccessDenied messages follow the same
    detailed format as CloudWatch Logs: '...because no identity-based policy
    allows the <action> action.'"""
    ok = has_action(ident, action)
    if not ok:
        arn = _ident_arn(ident)
        raise AwsError(
            "AccessDenied",
            f"User: {arn} is not authorized to perform: {action} on resource: * "
            f"because no identity-based policy allows the {action} action",
            op,
        )
