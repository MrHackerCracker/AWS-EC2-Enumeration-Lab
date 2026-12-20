"""IAM read-only operations."""

import json

from aws_lab.aws.permissions import allow_iam
from aws_lab.data.iam import IAM_POLICIES, IAM_ROLES, IAM_USERS
from aws_lab.errors import AwsError


# ----------------------------------------------------------------- iam
def iam_get_user(i, a, p):
    allow_iam(i, "iam:GetUser", "GetUser")
    uname = a.get("user-name")
    if not uname:
        if i["kind"] != "user":
            raise AwsError("ValidationError", "Must specify userName when calling with non-User credentials", "GetUser")
        uname = i["user"]
    u = IAM_USERS.get(uname)
    if not u:
        raise AwsError("NoSuchEntity", f"The user with name {uname} cannot be found.", "GetUser")
    return {"User": {"UserName": u["UserName"], "UserId": u["UserId"], "Arn": u["Arn"],
                      "Path": u["Path"], "CreateDate": u["CreateDate"]}}


def iam_list_users(i, a, p):
    allow_iam(i, "iam:ListUsers", "ListUsers")
    return {"Users": [{"UserName": u["UserName"], "UserId": u["UserId"], "Arn": u["Arn"],
                        "Path": u["Path"], "CreateDate": u["CreateDate"]} for u in IAM_USERS.values()]}


def iam_get_role(i, a, p):
    allow_iam(i, "iam:GetRole", "GetRole")
    rname = a.get("role-name")
    if not rname:
        raise AwsError("Usage", "aws: error: the following arguments are required: --role-name")
    r = IAM_ROLES.get(rname)
    if not r:
        raise AwsError("NoSuchEntity", f"The role with name {rname} cannot be found.", "GetRole")
    return {"Role": {"RoleName": r["RoleName"], "RoleId": r["RoleId"], "Arn": r["Arn"], "Path": r["Path"],
                      "CreateDate": r["CreateDate"],
                      "AssumeRolePolicyDocument": json.dumps(r["AssumeRolePolicyDocument"])}}


def iam_list_roles(i, a, p):
    allow_iam(i, "iam:ListRoles", "ListRoles")
    return {"Roles": [{"RoleName": r["RoleName"], "RoleId": r["RoleId"], "Arn": r["Arn"], "Path": r["Path"],
                        "CreateDate": r["CreateDate"]} for r in IAM_ROLES.values()]}


def iam_list_attached_role_policies(i, a, p):
    allow_iam(i, "iam:ListAttachedRolePolicies", "ListAttachedRolePolicies")
    rname = a.get("role-name")
    if not rname:
        raise AwsError("Usage", "aws: error: the following arguments are required: --role-name")
    r = IAM_ROLES.get(rname)
    if not r:
        raise AwsError("NoSuchEntity", f"The role with name {rname} cannot be found.", "ListAttachedRolePolicies")
    return {"AttachedPolicies": r["AttachedPolicies"]}


def iam_list_attached_user_policies(i, a, p):
    allow_iam(i, "iam:ListAttachedUserPolicies", "ListAttachedUserPolicies")
    uname = a.get("user-name")
    if not uname:
        raise AwsError("Usage", "aws: error: the following arguments are required: --user-name")
    u = IAM_USERS.get(uname)
    if not u:
        raise AwsError("NoSuchEntity", f"The user with name {uname} cannot be found.", "ListAttachedUserPolicies")
    return {"AttachedPolicies": u["AttachedPolicies"]}


def iam_list_policies(i, a, p):
    allow_iam(i, "iam:ListPolicies", "ListPolicies")
    return {"Policies": [{"PolicyName": pol["PolicyName"], "PolicyId": pol["PolicyId"], "Arn": pol["Arn"],
                           "Path": pol["Path"], "DefaultVersionId": pol["DefaultVersionId"],
                           "AttachmentCount": pol["AttachmentCount"], "CreateDate": pol["CreateDate"]}
                          for pol in IAM_POLICIES.values()]}


def iam_get_policy(i, a, p):
    allow_iam(i, "iam:GetPolicy", "GetPolicy")
    arn = a.get("policy-arn")
    if not arn:
        raise AwsError("Usage", "aws: error: the following arguments are required: --policy-arn")
    pol = IAM_POLICIES.get(arn)
    if not pol:
        raise AwsError("NoSuchEntity", f"Policy {arn} does not exist.", "GetPolicy")
    return {"Policy": {"PolicyName": pol["PolicyName"], "PolicyId": pol["PolicyId"], "Arn": pol["Arn"],
                        "Path": pol["Path"], "DefaultVersionId": pol["DefaultVersionId"],
                        "AttachmentCount": pol["AttachmentCount"], "CreateDate": pol["CreateDate"]}}


def iam_get_policy_version(i, a, p):
    allow_iam(i, "iam:GetPolicyVersion", "GetPolicyVersion")
    arn = a.get("policy-arn")
    vid = a.get("version-id")
    if not arn or not vid:
        raise AwsError("Usage", "aws: error: the following arguments are required: --policy-arn, --version-id")
    pol = IAM_POLICIES.get(arn)
    if not pol:
        raise AwsError("NoSuchEntity", f"Policy {arn} does not exist.", "GetPolicyVersion")
    if vid != pol["DefaultVersionId"]:
        raise AwsError("NoSuchEntity", f"Policy {arn} version {vid} does not exist.", "GetPolicyVersion")
    return {"PolicyVersion": {"Document": pol["Document"], "VersionId": pol["DefaultVersionId"],
                               "IsDefaultVersion": True, "CreateDate": pol["CreateDate"]}}


def iam_list_role_policies(i, a, p):
    allow_iam(i, "iam:ListRolePolicies", "ListRolePolicies")
    rname = a.get("role-name")
    if not rname or rname not in IAM_ROLES:
        raise AwsError("NoSuchEntity", f"The role with name {rname} cannot be found.", "ListRolePolicies")
    return {"PolicyNames": []}  # no inline policies modeled - everything here is attached managed policies


def iam_list_user_policies(i, a, p):
    allow_iam(i, "iam:ListUserPolicies", "ListUserPolicies")
    uname = a.get("user-name")
    if not uname or uname not in IAM_USERS:
        raise AwsError("NoSuchEntity", f"The user with name {uname} cannot be found.", "ListUserPolicies")
    return {"PolicyNames": []}
