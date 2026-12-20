from datetime import datetime, timedelta

# ------------------------------------------------------------------------
# Ports
# ------------------------------------------------------------------------
WEB_PORT = 8080   # the Bloom & Co. flower shop
IMDS_PORT = 80    # the mock metadata service (needs sudo/admin — see README)

# ------------------------------------------------------------------------
# Correlated "AWS account" & EC2 instance details (web-prod-01)
# ------------------------------------------------------------------------
ACCOUNT_ID = "491027385611"
REGION = "us-east-1"
AVAILABILITY_ZONE = "us-east-1a"
AVAILABILITY_ZONE_ID = "use1-az2"

VPC_ID = "vpc-9bd8a076677585d18"
VPC_CIDR = "10.0.0.0/16"
SUBNET_ID = "subnet-514bbe4968eaa1828"
SUBNET_CIDR = "10.0.0.20/24"
ENI_ID = "eni-b7eeab73ef004294c"
MAC_ADDRESS = "02:42:ac:11:00:14"
SG_ID = "sg-bc788097ac4a86884"
SG_NAME = "web-prod-sg"

INSTANCE_NAME = "web-prod-01"
INSTANCE_ID = "i-644e040574ac19383"
INSTANCE_TYPE = "t3.medium"
AMI_ID = "ami-0735c191cf914754d"
PRIVATE_IP = "10.0.0.20"
PUBLIC_IP = "34.201.20.22"
KEY_NAME = "acme-prod-key"
RESERVATION_ID = "r-0644e040574ac19383"

ROLE_NAME = "ec2-webserver-logs-role"
INSTANCE_PROFILE_NAME = "web-prod-instance-profile"
INSTANCE_PROFILE_ID = "AIPAQJ4K7N2PX9VLM3RT"
ACCESS_KEY_ID = "ASIAQJ4K7N2PX9VLM3RT"
SECRET_ACCESS_KEY = "k3Jp9Vn+XqT2sLw8YbRc1UaFo4MjG7iNt0ZyHd5e"
SESSION_TOKEN = (
    "FQoGZXIvYXdzEBYaDPo1UqKskXTsgmz1QyLCAdqnpf0bWnXslemon47dkmH3ov2x"
    "P1vK6aT0pAVtxVgY94W2nT2FQWwLQ4vXszuUakPz3FtLNyEqcN8VZn2oVpXoLv71"
    "0JxAcTfT3VrtDNcgvQnB9uHLrFvEomFqoZPp8ZK4cQMx0E8tF9Rk7G0ENbHyVWqL"
    "cQsZtJ4cRv1KxGdP3LwYnBhMzSqTjX0ActgFvQnUeKr8YdLpN2hXb5MoVwCj=="
)

_LAB_STARTED_AT = datetime.utcnow()
_AWS_TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"
CREDENTIALS_LAST_UPDATED = (_LAB_STARTED_AT - timedelta(hours=1)).strftime(_AWS_TIME_FMT)
CREDENTIALS_EXPIRATION = (_LAB_STARTED_AT + timedelta(hours=5)).strftime(_AWS_TIME_FMT)

FAKE_CREDENTIALS = {
    "Code": "Success",
    "LastUpdated": CREDENTIALS_LAST_UPDATED,
    "Type": "AWS-HMAC",
    "AccessKeyId": ACCESS_KEY_ID,
    "SecretAccessKey": SECRET_ACCESS_KEY,
    "Token": SESSION_TOKEN,
    "Flag" : "Flag1{SSRF_To_EC2_IMDS_Can_Give_Easy_Access}",
    "Expiration": CREDENTIALS_EXPIRATION,
}

INSTANCE_IDENTITY_DOCUMENT = {
    "accountId": ACCOUNT_ID,
    "architecture": "x86_64",
    "availabilityZone": AVAILABILITY_ZONE,
    "region": REGION,
    "instanceId": INSTANCE_ID,
    "instanceType": INSTANCE_TYPE,
    "imageId": AMI_ID,
    "privateIp": PRIVATE_IP,
    "version": "2017-09-30",
    "pendingTime": "2026-09-14T08:41:52Z",
    "billingProducts": None,
    "kernelId": None,
    "ramdiskId": None,
    "marketplaceProductCodes": None,
}
