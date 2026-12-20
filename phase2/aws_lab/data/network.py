"""Fabricated VPC / subnet / SG / EC2 topology."""


# =====================================================================
#  NETWORK TOPOLOGY  (IDs are fixed, AWS-format hex strings - not real AWS resources)
# =====================================================================
VPCS = {
    "vpc-9bd8a076677585d18": {"Name": "prod-vpc", "Cidr": "10.0.0.0/16",
        "Tags": [{"Key": "Environment", "Value": "production"}, {"Key": "ManagedBy", "Value": "terraform"}, {"Key": "CostCenter", "Value": "CC-1042"}]},
    "vpc-cd8d87d4e336c9115": {"Name": "dev-vpc", "Cidr": "10.1.0.0/16",
        "Tags": [{"Key": "Environment", "Value": "development"}, {"Key": "ManagedBy", "Value": "terraform"}, {"Key": "CostCenter", "Value": "CC-1055"}]},
    "vpc-036a6b29c45f8368c": {"Name": "shared-services-vpc", "Cidr": "10.2.0.0/16",
        "Tags": [{"Key": "Environment", "Value": "shared"}, {"Key": "ManagedBy", "Value": "terraform"}, {"Key": "CostCenter", "Value": "CC-1000"}]},
}


SUBNETS = {
    "subnet-514bbe4968eaa1828": {"Vpc": "vpc-9bd8a076677585d18", "Cidr": "10.0.0.0/24", "AZ": "us-east-1a", "Tier": "public", "Name": "prod-public-1a", "AvailIps": 248, "MapPublic": True},
    "subnet-35776e36d2cc6287a": {"Vpc": "vpc-9bd8a076677585d18", "Cidr": "10.0.1.0/24", "AZ": "us-east-1b", "Tier": "public", "Name": "prod-public-1b", "AvailIps": 249, "MapPublic": True},
    "subnet-c0b8def71d3a3ecc8": {"Vpc": "vpc-9bd8a076677585d18", "Cidr": "10.0.2.0/24", "AZ": "us-east-1a", "Tier": "private", "Name": "prod-app-1a", "AvailIps": 211, "MapPublic": False},
    "subnet-13733458a560d3e01": {"Vpc": "vpc-9bd8a076677585d18", "Cidr": "10.0.3.0/24", "AZ": "us-east-1b", "Tier": "private", "Name": "prod-app-1b", "AvailIps": 219, "MapPublic": False},
    "subnet-13ff8b86ba1c57439": {"Vpc": "vpc-9bd8a076677585d18", "Cidr": "10.0.4.0/24", "AZ": "us-east-1a", "Tier": "db", "Name": "prod-db-1a", "AvailIps": 243, "MapPublic": False},

    "subnet-6e2dbbd0240bd93c7": {"Vpc": "vpc-cd8d87d4e336c9115", "Cidr": "10.1.0.0/24", "AZ": "us-east-1a", "Tier": "public", "Name": "dev-public-1a", "AvailIps": 240, "MapPublic": True},
    "subnet-c7e13c8fee825c1ab": {"Vpc": "vpc-cd8d87d4e336c9115", "Cidr": "10.1.1.0/24", "AZ": "us-east-1b", "Tier": "public", "Name": "dev-public-1b", "AvailIps": 251, "MapPublic": True},
    "subnet-851337bfb8f90a8aa": {"Vpc": "vpc-cd8d87d4e336c9115", "Cidr": "10.1.2.0/24", "AZ": "us-east-1a", "Tier": "private", "Name": "dev-app-1a", "AvailIps": 253, "MapPublic": False},
    "subnet-9796c138a6826c3fc": {"Vpc": "vpc-cd8d87d4e336c9115", "Cidr": "10.1.3.0/24", "AZ": "us-east-1b", "Tier": "private", "Name": "dev-app-1b", "AvailIps": 254, "MapPublic": False},
    "subnet-082fae4b4d560ea2c": {"Vpc": "vpc-cd8d87d4e336c9115", "Cidr": "10.1.4.0/24", "AZ": "us-east-1a", "Tier": "tools", "Name": "dev-build-tools-1a", "AvailIps": 236, "MapPublic": False},

    "subnet-c5cfbd1d0d2218c36": {"Vpc": "vpc-036a6b29c45f8368c", "Cidr": "10.2.0.0/24", "AZ": "us-east-1a", "Tier": "public", "Name": "shared-public-1a", "AvailIps": 250, "MapPublic": True},
    "subnet-eb7990649686263e1": {"Vpc": "vpc-036a6b29c45f8368c", "Cidr": "10.2.1.0/24", "AZ": "us-east-1a", "Tier": "private", "Name": "shared-monitoring-1a", "AvailIps": 245, "MapPublic": False},
    "subnet-15b1b2e98c9899965": {"Vpc": "vpc-036a6b29c45f8368c", "Cidr": "10.2.2.0/24", "AZ": "us-east-1b", "Tier": "private", "Name": "shared-dns-1b", "AvailIps": 252, "MapPublic": False},
    "subnet-fc0914a3091875460": {"Vpc": "vpc-036a6b29c45f8368c", "Cidr": "10.2.3.0/24", "AZ": "us-east-1a", "Tier": "mgmt", "Name": "shared-mgmt-1a", "AvailIps": 247, "MapPublic": False},
    "subnet-e93ac098c99da2a86": {"Vpc": "vpc-036a6b29c45f8368c", "Cidr": "10.2.4.0/24", "AZ": "us-east-1b", "Tier": "spare", "Name": "shared-spare-1b", "AvailIps": 251, "MapPublic": False},
}


IGWS = {"igw-0459bfb3c7b393115": "vpc-9bd8a076677585d18", "igw-4b53a6fb22d5f4421": "vpc-cd8d87d4e336c9115", "igw-a5be0e56ca499b663": "vpc-036a6b29c45f8368c"}


NATGWS = {
    "nat-11ff188a975adfa39": {"Subnet": "subnet-514bbe4968eaa1828", "Vpc": "vpc-9bd8a076677585d18", "Ip": "54.210.118.201", "Eni": "eni-7a2c9108d4e55b301"},
    "nat-a54ec52ebe0f6c6b8": {"Subnet": "subnet-6e2dbbd0240bd93c7", "Vpc": "vpc-cd8d87d4e336c9115", "Ip": "54.210.84.47", "Eni": "eni-2f88d6e014c7a9b52"},
    "nat-9e10c877ae4a932ba": {"Subnet": "subnet-c5cfbd1d0d2218c36", "Vpc": "vpc-036a6b29c45f8368c", "Ip": "54.210.206.19", "Eni": "eni-b904ad57e13f682c0"},
}


PEERINGS = {
    "pcx-b93e9df0473e41e3d": {"Requester": "vpc-9bd8a076677585d18", "Accepter": "vpc-036a6b29c45f8368c", "Status": "active"},
    "pcx-e599e297301e7c4ce": {"Requester": "vpc-cd8d87d4e336c9115", "Accepter": "vpc-036a6b29c45f8368c", "Status": "active"},
}


ROUTE_TABLES = {
    "rtb-ac03ce042339c9541": {"Vpc": "vpc-9bd8a076677585d18", "Main": False, "Assoc": ["subnet-514bbe4968eaa1828", "subnet-35776e36d2cc6287a"],
        "Routes": [{"Dest": "10.0.0.0/16", "Target": "local"}, {"Dest": "0.0.0.0/0", "Target": "igw-0459bfb3c7b393115"}]},
    "rtb-ea3ccc2f4a31cef06": {"Vpc": "vpc-9bd8a076677585d18", "Main": True, "Assoc": ["subnet-c0b8def71d3a3ecc8", "subnet-13733458a560d3e01", "subnet-13ff8b86ba1c57439"],
        "Routes": [{"Dest": "10.0.0.0/16", "Target": "local"}, {"Dest": "0.0.0.0/0", "Target": "nat-11ff188a975adfa39"}, {"Dest": "10.2.0.0/16", "Target": "pcx-b93e9df0473e41e3d"}]},
    "rtb-8c51cfd663eebcc40": {"Vpc": "vpc-cd8d87d4e336c9115", "Main": False, "Assoc": ["subnet-6e2dbbd0240bd93c7", "subnet-c7e13c8fee825c1ab"],
        "Routes": [{"Dest": "10.1.0.0/16", "Target": "local"}, {"Dest": "0.0.0.0/0", "Target": "igw-4b53a6fb22d5f4421"}]},
    "rtb-943b4dc6a47683690": {"Vpc": "vpc-cd8d87d4e336c9115", "Main": True, "Assoc": ["subnet-851337bfb8f90a8aa", "subnet-9796c138a6826c3fc", "subnet-082fae4b4d560ea2c"],
        "Routes": [{"Dest": "10.1.0.0/16", "Target": "local"}, {"Dest": "0.0.0.0/0", "Target": "nat-a54ec52ebe0f6c6b8"}, {"Dest": "10.2.0.0/16", "Target": "pcx-e599e297301e7c4ce"}]},
    "rtb-286b03935502fc6a5": {"Vpc": "vpc-036a6b29c45f8368c", "Main": True, "Assoc": ["subnet-c5cfbd1d0d2218c36", "subnet-eb7990649686263e1", "subnet-15b1b2e98c9899965", "subnet-fc0914a3091875460", "subnet-e93ac098c99da2a86"],
        "Routes": [{"Dest": "10.2.0.0/16", "Target": "local"}, {"Dest": "0.0.0.0/0", "Target": "igw-a5be0e56ca499b663"},
                   {"Dest": "10.0.0.0/16", "Target": "pcx-b93e9df0473e41e3d"}, {"Dest": "10.1.0.0/16", "Target": "pcx-e599e297301e7c4ce"}]},
}


SGS = {
    "sg-586f885ea71d4dcb5": {"Name": "bastion-sg", "Vpc": "vpc-036a6b29c45f8368c", "Desc": "SSH bastion - corporate VPN ranges only",
        "Inbound": [{"Proto": "tcp", "Port": 22, "Src": "203.0.113.0/24"}], "Tags": [{"Key": "Name", "Value": "bastion-sg"}]},
    "sg-bc788097ac4a86884": {"Name": "web-prod-sg", "Vpc": "vpc-9bd8a076677585d18", "Desc": "ALB-fronted public web tier",
        "Inbound": [{"Proto": "tcp", "Port": 443, "Src": "0.0.0.0/0"}, {"Proto": "tcp", "Port": 22, "Src": "10.2.0.0/16"}], "Tags": [{"Key": "Name", "Value": "web-prod-sg"}]},
    "sg-8d4cc54125bd3943a": {"Name": "api-prod-sg", "Vpc": "vpc-9bd8a076677585d18", "Desc": "internal REST api tier, vpc-local only",
        "Inbound": [{"Proto": "tcp", "Port": 8080, "Src": "10.0.0.0/16"}], "Tags": [{"Key": "Name", "Value": "api-prod-sg"}]},
    "sg-c141d5d659e85971d": {"Name": "build-dev-sg", "Vpc": "vpc-cd8d87d4e336c9115", "Desc": "Jenkins build agent for dev pipeline",
        "Inbound": [{"Proto": "tcp", "Port": 22, "Src": "10.1.0.0/16"}, {"Proto": "tcp", "Port": 8081, "Src": "0.0.0.0/0"}], "Tags": [{"Key": "Name", "Value": "build-dev-sg"}, {"Key": "Team", "Value": "platform-eng"}]},
    "sg-92cd6b3afd4b80347": {"Name": "legacy-monitoring-sg", "Vpc": "vpc-036a6b29c45f8368c", "Desc": "DO NOT DELETE - temp sg from Q1 2025 Nagios->Prometheus migration, review ticket NET-2291",
        "Inbound": [{"Proto": "tcp", "Port": 9090, "Src": "10.2.1.0/24"}],
        "Tags": [{"Key": "Name", "Value": "legacy-monitoring-sg"}, {"Key": "owner", "Value": "netops"}, {"Key": "flag", "Value": "FLAG4{sg_tags_are_not_a_safe_place}"}]},
}


INSTANCES = {
    "i-df7c3b2b2b4419010": {"Name": "bastion-01", "Type": "t3.micro", "Ami": "ami-0c7217cdde317cfec", "State": "running",
        "Subnet": "subnet-c5cfbd1d0d2218c36", "Priv": "10.2.0.15", "Pub": "34.201.10.11", "SGs": ["sg-586f885ea71d4dcb5"],
        "Profile": "bastion-instance-profile", "Vol": "vol-db0871fbf177f0a82", "Eni": "eni-8acf9b7096453c8a2",
        "Launch": "2026-10-02T14:12:05+00:00", "Key": "acme-ops-key"},
    "i-644e040574ac19383": {"Name": "web-prod-01", "Type": "t3.medium", "Ami": "ami-0735c191cf914754d", "State": "running",
        "Subnet": "subnet-514bbe4968eaa1828", "Priv": "10.0.0.20", "Pub": "34.201.20.22", "SGs": ["sg-bc788097ac4a86884"],
        "Profile": "web-prod-instance-profile", "Vol": "vol-c67d3017977d95c24", "Eni": "eni-b7eeab73ef004294c",
        "Launch": "2026-09-14T08:41:52+00:00", "Key": "acme-prod-key"},
    "i-50aa045bfd6124259": {"Name": "api-prod-01", "Type": "t3.medium", "Ami": "ami-0735c191cf914754d", "State": "running",
        "Subnet": "subnet-c0b8def71d3a3ecc8", "Priv": "10.0.2.30", "Pub": None, "SGs": ["sg-8d4cc54125bd3943a"],
        "Profile": "api-prod-instance-profile", "Vol": "vol-9cdf8f9ba3ec13a41", "Eni": "eni-f4bfc3ced0cf1d193",
        "Launch": "2026-09-14T08:44:19+00:00", "Key": "acme-prod-key"},
    "i-008aec4d2b11679f3": {"Name": "build-dev-01", "Type": "t3.large", "Ami": "ami-0a0e5d9c7acc336f1", "State": "running",
        "Subnet": "subnet-6e2dbbd0240bd93c7", "Priv": "10.1.0.40", "Pub": "34.201.40.44", "SGs": ["sg-c141d5d659e85971d"],
        "Profile": "build-dev-instance-profile", "Vol": "vol-372e3af771868f52c", "Eni": "eni-47dd561ec98e7c3c5",
        "Launch": "2026-05-30T11:02:37+00:00", "Key": "acme-dev-key"},
}

# =====================================================================
#  AMIs and Elastic IPs  (fixed IDs, fabricated)
# =====================================================================
IMAGES = {
    "ami-0c7217cdde317cfec": {"Name": "acme-bastion-ubuntu-22.04-2026.09.01", "Desc": "Hardened Ubuntu 22.04 bastion base image",
        "Created": "2026-09-01T03:12:44.000Z", "Snap": "snap-0b1d6e2f7a9c4d813"},
    "ami-0735c191cf914754d": {"Name": "acme-app-al2023-2026.08.20", "Desc": "Amazon Linux 2023 application base image",
        "Created": "2026-08-20T05:31:09.000Z", "Snap": "snap-04f7a9c1e3d85b620"},
    "ami-0a0e5d9c7acc336f1": {"Name": "acme-build-ubuntu-20.04-2025.11.10", "Desc": "Ubuntu 20.04 CI/build image (legacy)",
        "Created": "2025-11-10T09:47:21.000Z", "Snap": "snap-0e92c5d7a1b3f4608"},
}

ADDRESSES = {
    "eipalloc-04c9f1d27b8e3a560": {"Ip": "34.201.10.11", "Instance": "i-df7c3b2b2b4419010",
        "Assoc": "eipassoc-0d3a7e91c5b2f4680", "Name": "bastion-eip"},
    "eipalloc-0b7e2a95d1c4f3862": {"Ip": "34.201.20.22", "Instance": "i-644e040574ac19383",
        "Assoc": "eipassoc-03f8c6a2e9d7b1540", "Name": "web-prod-eip"},
    "eipalloc-0e51d8c3a7f9b2064": {"Ip": "34.201.40.44", "Instance": "i-008aec4d2b11679f3",
        "Assoc": "eipassoc-09a4b7d3c1e5f2860", "Name": "build-dev-eip"},
}


# =====================================================================
#  Network ACLs and VPC endpoints  (fixed IDs, fabricated)
# =====================================================================
NACLS = {
    "acl-0a1b2c3d4e5f67890": {"Vpc": "vpc-9bd8a076677585d18", "Default": True,
        "Assoc": ["subnet-514bbe4968eaa1828", "subnet-35776e36d2cc6287a", "subnet-c0b8def71d3a3ecc8",
                  "subnet-13733458a560d3e01", "subnet-13ff8b86ba1c57439"],
        "Entries": [
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
        ]},
    "acl-1b2c3d4e5f6789012": {"Vpc": "vpc-cd8d87d4e336c9115", "Default": True,
        "Assoc": ["subnet-6e2dbbd0240bd93c7", "subnet-c7e13c8fee825c1ab", "subnet-851337bfb8f90a8aa",
                  "subnet-9796c138a6826c3fc"],
        "Entries": [
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
        ]},
    "acl-2c3d4e5f67890123a": {"Vpc": "vpc-036a6b29c45f8368c", "Default": True,
        "Assoc": ["subnet-c5cfbd1d0d2218c36", "subnet-eb7990649686263e1", "subnet-15b1b2e98c9899965",
                  "subnet-fc0914a3091875460", "subnet-e93ac098c99da2a86"],
        "Entries": [
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
        ]},
    # the hardened, non-default NACL on the dev build-tools subnet
    "acl-3d4e5f6789012345b": {"Vpc": "vpc-cd8d87d4e336c9115", "Default": False,
        "Assoc": ["subnet-082fae4b4d560ea2c"],
        "Entries": [
            {"Rule": 100, "Proto": "tcp", "Action": "allow", "Egress": False, "Cidr": "0.0.0.0/0", "Port": (8081, 8081)},
            {"Rule": 110, "Proto": "tcp", "Action": "allow", "Egress": False, "Cidr": "10.1.0.0/16", "Port": (22, 22)},
            {"Rule": 120, "Proto": "tcp", "Action": "allow", "Egress": False, "Cidr": "0.0.0.0/0", "Port": (1024, 65535)},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": False, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 100, "Proto": "-1", "Action": "allow", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
            {"Rule": 32767, "Proto": "-1", "Action": "deny", "Egress": True, "Cidr": "0.0.0.0/0", "Port": None},
        ]},
}


VPC_ENDPOINTS = {
    "vpce-0d1e2f3a4b5c6d7e8": {"Vpc": "vpc-036a6b29c45f8368c", "Service": "com.amazonaws.us-east-1.s3",
        "Type": "Gateway", "Subnets": [], "RouteTables": ["rtb-286b03935502fc6a5"]},
    "vpce-1e2f3a4b5c6d7e8f9": {"Vpc": "vpc-9bd8a076677585d18", "Service": "com.amazonaws.us-east-1.ssm",
        "Type": "Interface", "Subnets": ["subnet-c0b8def71d3a3ecc8", "subnet-13733458a560d3e01"], "RouteTables": []},
    "vpce-2f3a4b5c6d7e8f9a0": {"Vpc": "vpc-9bd8a076677585d18", "Service": "com.amazonaws.us-east-1.logs",
        "Type": "Interface", "Subnets": ["subnet-c0b8def71d3a3ecc8"], "RouteTables": []},
}


# =====================================================================
#  Regions, EBS volumes and snapshots  (fixed IDs, fabricated)
# =====================================================================
REGIONS = [
    {"RegionName": "us-east-1", "Endpoint": "ec2.us-east-1.amazonaws.com", "OptInStatus": "opt-in-not-required"},
    {"RegionName": "us-east-2", "Endpoint": "ec2.us-east-2.amazonaws.com", "OptInStatus": "opt-in-not-required"},
    {"RegionName": "us-west-1", "Endpoint": "ec2.us-west-1.amazonaws.com", "OptInStatus": "opt-in-not-required"},
    {"RegionName": "us-west-2", "Endpoint": "ec2.us-west-2.amazonaws.com", "OptInStatus": "opt-in-not-required"},
    {"RegionName": "eu-west-1", "Endpoint": "ec2.eu-west-1.amazonaws.com", "OptInStatus": "opt-in-not-required"},
    {"RegionName": "ap-south-1", "Endpoint": "ec2.ap-south-1.amazonaws.com", "OptInStatus": "opt-in-not-required"},
]


# one EBS volume per running instance (same id as INSTANCES[...]["Vol"]), plus
# one orphaned, unattached volume left behind by a decommissioned host - a
# classic "leftover data" finding for a network/storage audit.
VOLUMES = {
    "vol-db0871fbf177f0a82": {"Instance": "i-df7c3b2b2b4419010", "Device": "/dev/sda1", "Size": 20,
        "AZ": "us-east-1a", "Type": "gp3", "Snap": "", "Name": "bastion-01-root"},
    "vol-c67d3017977d95c24": {"Instance": "i-644e040574ac19383", "Device": "/dev/sda1", "Size": 20,
        "AZ": "us-east-1a", "Type": "gp3", "Snap": "", "Name": "web-prod-01-root"},
    "vol-9cdf8f9ba3ec13a41": {"Instance": "i-50aa045bfd6124259", "Device": "/dev/sda1", "Size": 20,
        "AZ": "us-east-1a", "Type": "gp3", "Snap": "", "Name": "api-prod-01-root"},
    "vol-372e3af771868f52c": {"Instance": "i-008aec4d2b11679f3", "Device": "/dev/sda1", "Size": 20,
        "AZ": "us-east-1a", "Type": "gp3", "Snap": "", "Name": "build-dev-01-root"},
    "vol-7a44e0fd43ac9f128": {"Instance": None, "Device": None, "Size": 50,
        "AZ": "us-east-1a", "Type": "gp3", "Snap": "", "Name": "web-prod-01-old-backup-DO-NOT-DELETE"},
}


# snapshots: the three AMI-bake root snapshots already referenced by IMAGES,
# plus two manual backups of live volumes. snap-0f3a7c91e5b2d4680 is
# (mis)configured with public restore permission - find it with
# describe-snapshot-attribute.
SNAPSHOTS = {
    "snap-0b1d6e2f7a9c4d813": {"Vol": "vol-0ffb1a2c3d4e5f601", "Size": 20, "Public": False,
        "Desc": "Created by CreateImage(ami-0c7217cdde317cfec) for acme-bastion-ubuntu-22.04-2026.09.01",
        "Start": "2026-09-01T03:10:00.000Z"},
    "snap-04f7a9c1e3d85b620": {"Vol": "vol-1aab2c3d4e5f60712", "Size": 20, "Public": False,
        "Desc": "Created by CreateImage(ami-0735c191cf914754d) for acme-app-al2023-2026.08.20",
        "Start": "2026-08-20T05:28:00.000Z"},
    "snap-0e92c5d7a1b3f4608": {"Vol": "vol-2bbc3d4e5f607123a", "Size": 20, "Public": False,
        "Desc": "Created by CreateImage(ami-0a0e5d9c7acc336f1) for acme-build-ubuntu-20.04-2025.11.10",
        "Start": "2025-11-10T09:44:00.000Z"},
    "snap-0f3a7c91e5b2d4680": {"Vol": "vol-372e3af771868f52c", "Size": 20, "Public": True,
        "Desc": "manual pre-upgrade backup - build-dev-01",
        "Start": "2026-11-02T02:00:00.000Z"},
    "snap-0a8d2e5c7b3f19064": {"Vol": "vol-c67d3017977d95c24", "Size": 20, "Public": False,
        "Desc": "nightly backup - web-prod-01",
        "Start": "2026-12-18T03:00:00.000Z"},
}
