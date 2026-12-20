"""Fabricated IAM users, roles and managed policies."""

from aws_lab.config import ACCOUNT, REGION, randhex


# =====================================================================
#  IAM  (users, roles, managed policies - read-only enumeration)
# =====================================================================
IAM_USERS = {
    "netops-admin": {
        "UserName": "netops-admin", "UserId": "AIDA" + randhex(16).upper(),
        "Arn": f"arn:aws:iam::{ACCOUNT}:user/netops-admin",
        "CreateDate": "2025-01-10T09:00:00+00:00", "Path": "/",
        "AttachedPolicies": [{"PolicyName": "AdministratorAccess", "PolicyArn": "arn:aws:iam::aws:policy/AdministratorAccess"}],
    },
    "svc-netaudit": {
        "UserName": "svc-netaudit", "UserId": "AIDAR8Y2CFP6NQX4WL9D",
        "Arn": f"arn:aws:iam::{ACCOUNT}:user/svc-netaudit",
        "CreateDate": "2026-09-30T00:00:00+00:00", "Path": "/",
        "AttachedPolicies": [{"PolicyName": "NetAuditAssumeRole", "PolicyArn": f"arn:aws:iam::{ACCOUNT}:policy/NetAuditAssumeRole"}],
    },
}


IAM_ROLES = {
    "NetworkAuditRole": {
        "RoleName": "NetworkAuditRole", "RoleId": "AROA" + randhex(16).upper(),
        "Arn": f"arn:aws:iam::{ACCOUNT}:role/NetworkAuditRole",
        "CreateDate": "2026-10-02T09:11:00+00:00", "Path": "/",
        "AssumeRolePolicyDocument": {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Principal": {"AWS": f"arn:aws:iam::{ACCOUNT}:user/svc-netaudit"}, "Action": "sts:AssumeRole"}]},
        "AttachedPolicies": [{"PolicyName": "NetworkAuditReadOnly", "PolicyArn": f"arn:aws:iam::{ACCOUNT}:policy/NetworkAuditReadOnly"}],
    },
    "ec2-webserver-logs-role": {
        "RoleName": "ec2-webserver-logs-role", "RoleId": "AROA" + randhex(16).upper(),
        "Arn": f"arn:aws:iam::{ACCOUNT}:role/ec2-webserver-logs-role",
        "CreateDate": "2026-09-14T08:40:00+00:00", "Path": "/",
        "AssumeRolePolicyDocument": {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]},
        "AttachedPolicies": [{"PolicyName": "WebserverLogsReadOnly", "PolicyArn": f"arn:aws:iam::{ACCOUNT}:policy/WebserverLogsReadOnly"}],
    },
}


IAM_POLICIES = {
    "arn:aws:iam::aws:policy/AdministratorAccess": {
        "PolicyName": "AdministratorAccess", "PolicyId": "ANPAIWMBCKSKIEE64ZLYK",
        "Arn": "arn:aws:iam::aws:policy/AdministratorAccess", "Path": "/",
        "DefaultVersionId": "v1", "CreateDate": "2015-02-06T18:39:46+00:00", "AttachmentCount": 1,
        "Document": {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]},
    },
    f"arn:aws:iam::{ACCOUNT}:policy/NetAuditAssumeRole": {
        "PolicyName": "NetAuditAssumeRole", "PolicyId": "ANPA" + randhex(16).upper(),
        "Arn": f"arn:aws:iam::{ACCOUNT}:policy/NetAuditAssumeRole", "Path": "/",
        "DefaultVersionId": "v1", "CreateDate": "2026-09-30T00:05:00+00:00", "AttachmentCount": 1,
        "Document": {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Action": "sts:AssumeRole", "Resource": f"arn:aws:iam::{ACCOUNT}:role/NetworkAuditRole"},
            {"Effect": "Allow", "Action": ["logs:DescribeLogGroups", "logs:DescribeLogStreams", "logs:GetLogEvents", "logs:FilterLogEvents"],
             "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/ec2/webserver-logs:*"}]},
    },
    f"arn:aws:iam::{ACCOUNT}:policy/NetworkAuditReadOnly": {
        "PolicyName": "NetworkAuditReadOnly", "PolicyId": "ANPA" + randhex(16).upper(),
        "Arn": f"arn:aws:iam::{ACCOUNT}:policy/NetworkAuditReadOnly", "Path": "/",
        "DefaultVersionId": "v1", "CreateDate": "2026-10-02T09:12:00+00:00", "AttachmentCount": 1,
        "Document": {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Action": "ec2:Describe*", "Resource": "*"},
            {"Effect": "Allow", "Action": ["logs:DescribeLogGroups", "logs:DescribeLogStreams", "logs:GetLogEvents", "logs:FilterLogEvents"],
             "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/cloudtrail/management-events:*"},
            {"Effect": "Allow", "Action": ["iam:ListUsers", "iam:GetUser", "iam:ListRoles", "iam:GetRole",
                                           "iam:ListAttachedUserPolicies", "iam:ListAttachedRolePolicies",
                                           "iam:ListPolicies", "iam:GetPolicy", "iam:GetPolicyVersion",
                                           "iam:ListRolePolicies", "iam:ListUserPolicies"], "Resource": "*"}]},
    },
    f"arn:aws:iam::{ACCOUNT}:policy/WebserverLogsReadOnly": {
        "PolicyName": "WebserverLogsReadOnly", "PolicyId": "ANPA" + randhex(16).upper(),
        "Arn": f"arn:aws:iam::{ACCOUNT}:policy/WebserverLogsReadOnly", "Path": "/",
        "DefaultVersionId": "v1", "CreateDate": "2026-09-14T08:41:00+00:00", "AttachmentCount": 1,
        "Document": {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Action": ["logs:DescribeLogGroups", "logs:DescribeLogStreams", "logs:GetLogEvents", "logs:FilterLogEvents"],
             "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/ec2/webserver-logs:*"}]},
    },
}
