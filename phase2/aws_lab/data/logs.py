"""Fabricated CloudWatch Logs groups, streams and events."""

import json

from aws_lab.config import ACCOUNT, REGION, randhex
from aws_lab.data.identities import FLAG1


# assumed-role sessions get minted into KEYS at runtime (see sts_assume_role)

LOG_GROUPS = {
    "/aws/ec2/webserver-logs": {
        "arn": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/ec2/webserver-logs:*",
        "creationTime": 1767600000000,
        "retentionInDays": 30,
        "storedBytes": 24576,
        "streams": {
            "web-prod-01/nginx-access": {
                "creationTime": 1767600120000,
                "firstEventTimestamp": 1796979600000,
                "lastEventTimestamp": 1796980200000,
                "events": [
                    {"timestamp": 1796979600000, "message": "2026-12-11T09:00:00Z 10.0.0.20 GET /healthz 200 1.4ms"},
                    {"timestamp": 1796979840000, "message": "2026-12-11T09:04:00Z 10.0.0.20 GET /api/v1/status 200 3.9ms"},
                    {"timestamp": 1796980200000, "message": "2026-12-11T09:10:00Z 10.0.0.20 POST /api/v1/webhook 202 8.1ms"},
                ],
            },
            "aws-cli-config-audit": {
                "creationTime": 1767603600000,
                "firstEventTimestamp": 1796979000000,
                "lastEventTimestamp": 1796980740000,
                "events": [
                    {"timestamp": 1796979000000, "message": "2026-12-11T08:50:00Z logshipper[1104]: fluent-bit tailing /var/log/nginx/access.log and /var/log/aws-cli-auth.log -> /aws/ec2/webserver-logs"},
                    {"timestamp": 1796979060000, "message": "2026-12-11T08:51:00Z aws-cli-auth: profile=default region=us-east-1 output=json status=loaded"},
                    {"timestamp": 1796979120000, "message": "2026-12-11T08:52:00Z aws-cli-auth: sts get-caller-identity invoked from 10.0.0.20 (exit=0)"},
                    {"timestamp": 1796979180000, "message": "2026-12-11T08:53:00Z aws-cli-auth: failed auth attempt key=AKIAJ9M4P2T7R5X8K1LN source_ip=10.0.0.20 err=InvalidClientTokenId"},
                    {"timestamp": 1796979240000, "message": "2026-12-11T08:54:00Z aws-cli-auth: failed auth attempt key=AKIAJ9M4P2T7R5X8K1LN source_ip=10.0.0.20 err=InvalidClientTokenId"},
                    {"timestamp": 1796979300000, "message": "2026-12-11T08:55:00Z aws-cli-auth: config check ~/.aws/credentials modified_ago=14d permissions=0600"},
                    {"timestamp": 1796979360000, "message": "2026-12-11T08:56:00Z logshipper[1104]: batch flushed 42 records to CloudWatch Logs (0 retries)"},
                    {"timestamp": 1796979420000, "message": "2026-12-11T08:57:00Z aws-cli-auth: failed auth attempt key=ASIAW3K8L1N6Q9P2V4YR source_ip=10.0.0.20 err=ExpiredToken"},
                    {"timestamp": 1796979480000, "message": "2026-12-11T08:58:00Z aws-cli-auth: profile=ops-readonly region=us-east-1 sts get-caller-identity ok"},
                    {"timestamp": 1796979540000, "message": "2026-12-11T08:59:00Z aws-cli-auth: failed auth attempt key=AKIAQ5D2H8J4F6M9N1ZT source_ip=10.0.0.20 err=SignatureDoesNotMatch"},
                    {"timestamp": 1796979600000, "message": "2026-12-11T09:00:00Z nginx-edge: 10.0.0.20 \"GET /healthz HTTP/1.1\" 200 112 1.1ms"},
                    {"timestamp": 1796979660000, "message": "2026-12-11T09:01:00Z aws-cli-auth: failed auth attempt key=AKIAQ5D2H8J4F6M9N1ZT source_ip=10.0.0.20 err=SignatureDoesNotMatch"},
                    {"timestamp": 1796979720000, "message": "2026-12-11T09:02:00Z aws-cli-auth: failed auth attempt key=AKIAQ5D2H8J4F6M9N1ZT source_ip=10.0.0.20 err=SignatureDoesNotMatch"},
                    {"timestamp": 1796979780000, "message": "2026-12-11T09:03:00Z aws-cli-auth: env check AWS_DEFAULT_REGION=us-east-1 AWS_CA_BUNDLE=unset"},
                    {"timestamp": 1796979840000, "message": "2026-12-11T09:04:00Z aws-cli-auth: rotate-reminder key=AKIAV7B3C9E1G5H2J8KP age_days=88"},
                    {"timestamp": 1796979900000, "message": "2026-12-11T09:05:00Z logshipper[1104]: heartbeat ok stream=aws-cli-config-audit"},
                    {"timestamp": 1796979960000, "message": "2026-12-11T09:06:00Z aws-cli-auth: failed auth attempt key=AKIAR8Y2CFP6NQX4WL9D source_ip=10.0.0.20 err=SignatureDoesNotMatch"},
                    {"timestamp": 1796980020000, "message": "2026-12-11T09:07:00Z aws-cli-auth: failed auth attempt key=AKIAR8Y2CFP6NQX4WL9D source_ip=10.0.0.20 err=SignatureDoesNotMatch"},
                    {"timestamp": 1796980080000, "message": "2026-12-11T09:08:00Z aws-cli-auth: note=old_debug_log_retained see_archive=" + FLAG1},
                    {"timestamp": 1796980140000, "message": "2026-12-11T09:09:00Z aws-cli-auth: failed auth attempt key=AKIAR8Y2CFP6NQX4WL9D source_ip=10.0.0.20 err=SignatureDoesNotMatch"},
                    {"timestamp": 1796980200000, "message": "2026-12-11T09:10:00Z aws-cli-auth: cmd=aws --debug sts get-caller-identity --profile netaudit-temp"},
                    {"timestamp": 1796980260000, "message": "2026-12-11T09:11:00Z aws-cli-auth: cmd=aws configure set aws_access_key_id AKIAR8Y2CFP6NQX4WL9D --profile netaudit-temp"},
                    {"timestamp": 1796980320000, "message": "2026-12-11T09:12:00Z aws-cli-auth: cmd=aws configure set aws_secret_access_key Tn7Qd2Xs+Vk9LwRb3YeHc5UaMo1FjG8iPt4ZoRxD6 --profile netaudit-temp"},
                    # (v1 had a bogus "InvalidClientTokenId" line here right after the secret was set -
                    #  that error code means the key ID itself is unknown, which can't happen once the
                    #  correct key has been configured. Removed; the retry below now follows directly.)
                    {"timestamp": 1796980440000, "message": "2026-12-11T09:14:00Z aws-cli-auth: retry ok after credential update key=AKIAR8Y2CFP6NQX4WL9D user=svc-netaudit"},
                    {"timestamp": 1796980500000, "message": "2026-12-11T09:15:00Z aws-cli-auth: role-hint arn:aws:iam::491027385611:role/NetworkAuditRole"},
                    {"timestamp": 1796980560000, "message": "2026-12-11T09:16:00Z nginx-edge: 10.0.0.20 \"GET /metrics HTTP/1.1\" 200 640 2.0ms"},
                    {"timestamp": 1796980620000, "message": "2026-12-11T09:17:00Z logshipper[1104]: batch flushed 29 records to CloudWatch Logs (0 retries)"},
                    {"timestamp": 1796980680000, "message": "2026-12-11T09:18:00Z aws-cli-auth: profile=netaudit-temp region=us-east-1 status=active"},
                    {"timestamp": 1796980740000, "message": "2026-12-11T09:19:00Z aws-cli-auth: heartbeat ok host=web-prod-01.internal"},
                ],
            },
        },
    },
    # A believable setup: CloudTrail management events shipped into CloudWatch Logs via a
    # subscription filter (a very common real-world pattern). Only readable once you've
    # assumed NetworkAuditRole - that role exists specifically to read this trail.
    "/aws/cloudtrail/management-events": {
        "arn": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/cloudtrail/management-events:*",
        "creationTime": 1759392000000,
        "retentionInDays": 90,
        "storedBytes": 8192,
        "streams": {
            "491027385611_CloudTrail_us-east-1": {
                "creationTime": 1759392060000,
                "firstEventTimestamp": 1759392660000,
                "lastEventTimestamp": 1796947200000,
                "events": [
                    {"timestamp": 1759392660000, "message": json.dumps({
                        "eventVersion": "1.08", "eventTime": "2026-10-02T09:11:00Z",
                        "eventSource": "iam.amazonaws.com", "eventName": "CreateRole",
                        "awsRegion": "us-east-1", "sourceIPAddress": "203.0.113.44",
                        "userIdentity": {"type": "IAMUser", "arn": f"arn:aws:iam::{ACCOUNT}:user/netops-admin", "userName": "netops-admin"},
                        "requestParameters": {"roleName": "NetworkAuditRole",
                            "assumeRolePolicyDocument": json.dumps({"Version": "2012-10-17", "Statement": [
                                {"Effect": "Allow", "Principal": {"AWS": f"arn:aws:iam::{ACCOUNT}:user/svc-netaudit"},
                                 "Action": "sts:AssumeRole"}]})},
                        "responseElements": {"role": {"roleName": "NetworkAuditRole",
                            "arn": f"arn:aws:iam::{ACCOUNT}:role/NetworkAuditRole"}},
                        "eventID": "4f2a7e10-" + randhex(4) + "-" + randhex(4) + "-" + randhex(4) + "-" + randhex(12)})},
                    {"timestamp": 1759392720000, "message": json.dumps({
                        "eventVersion": "1.08", "eventTime": "2026-10-02T09:12:00Z",
                        "eventSource": "iam.amazonaws.com", "eventName": "AttachRolePolicy",
                        "awsRegion": "us-east-1", "sourceIPAddress": "203.0.113.44",
                        "userIdentity": {"type": "IAMUser", "arn": f"arn:aws:iam::{ACCOUNT}:user/netops-admin", "userName": "netops-admin"},
                        "requestParameters": {"roleName": "NetworkAuditRole", "policyArn": f"arn:aws:iam::{ACCOUNT}:policy/NetworkAuditReadOnly"},
                        "responseElements": None,
                        "eventID": "7b1c9d22-" + randhex(4) + "-" + randhex(4) + "-" + randhex(4) + "-" + randhex(12)})},
                    {"timestamp": 1792180931000, "message": json.dumps({
                        "eventVersion": "1.08", "eventTime": "2026-11-20T07:02:11Z",
                        "eventSource": "sts.amazonaws.com", "eventName": "AssumeRole",
                        "awsRegion": "us-east-1", "sourceIPAddress": "10.2.1.9",
                        "userIdentity": {"type": "IAMUser", "arn": f"arn:aws:iam::{ACCOUNT}:user/svc-netaudit", "userName": "svc-netaudit"},
                        "requestParameters": {"roleArn": f"arn:aws:iam::{ACCOUNT}:role/NetworkAuditRole", "roleSessionName": "monthly-net-audit"},
                        "responseElements": {"assumedRoleUser": {"arn": f"arn:aws:sts::{ACCOUNT}:assumed-role/NetworkAuditRole/monthly-net-audit"}},
                        "eventID": "9ad31f08-" + randhex(4) + "-" + randhex(4) + "-" + randhex(4) + "-" + randhex(12)})},
                    {"timestamp": 1796947200000, "message": json.dumps({
                        "eventVersion": "1.08", "eventTime": "2026-12-10T22:00:00Z",
                        "eventSource": "ec2.amazonaws.com", "eventName": "DescribeSecurityGroups",
                        "awsRegion": "us-east-1", "sourceIPAddress": "10.2.1.9",
                        "userIdentity": {"type": "AssumedRole", "arn": f"arn:aws:sts::{ACCOUNT}:assumed-role/NetworkAuditRole/monthly-net-audit"},
                        "requestParameters": {}, "responseElements": None,
                        "eventID": "c40e8a91-" + randhex(4) + "-" + randhex(4) + "-" + randhex(4) + "-" + randhex(12)})},
                ],
            },
        },
    },
}
