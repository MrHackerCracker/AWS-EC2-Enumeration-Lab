"""EC2 describe-* operations."""

import hashlib

from aws_lab.aws.permissions import allow_ec2
from aws_lab.config import ACCOUNT
from aws_lab.data.network import (
    ADDRESSES, IGWS, IMAGES, INSTANCES, NACLS, NATGWS, PEERINGS, REGIONS, ROUTE_TABLES, SGS,
    SNAPSHOTS, SUBNETS, VOLUMES, VPC_ENDPOINTS, VPCS,
)
from aws_lab.errors import AwsError


def _det(prefix, *parts, n=17):
    """Deterministic AWS-style id so the same command always prints the same ids."""
    return prefix + hashlib.sha1(":".join(parts).encode()).hexdigest()[:n]


# IMDS settings per instance: the SSRF-able hosts still allow IMDSv1 (HttpTokens=optional)
_IMDS_TOKENS = {"i-644e040574ac19383": "optional", "i-008aec4d2b11679f3": "optional"}


# ----------------------------------------------------------------- ec2 / vpc
def ec2_instances(i, a, p):
    allow_ec2(i, "ec2:DescribeInstances", "DescribeInstances")
    out = []
    for iid, inst in INSTANCES.items():
        sub = SUBNETS[inst["Subnet"]]
        net_iface = {
            "NetworkInterfaceId": inst["Eni"], "SubnetId": inst["Subnet"], "VpcId": sub["Vpc"],
            "PrivateIpAddress": inst["Priv"], "Status": "in-use", "SourceDestCheck": True,
            "Groups": [{"GroupId": s, "GroupName": SGS[s]["Name"]} for s in inst["SGs"]],
            "PrivateIpAddresses": [{"PrivateIpAddress": inst["Priv"], "Primary": True}],
        }
        if inst["Pub"]:
            net_iface["Association"] = {"PublicIp": inst["Pub"], "IpOwnerId": ACCOUNT}
        out.append({
            "InstanceId": iid, "InstanceType": inst["Type"], "ImageId": inst["Ami"],
            "State": {"Code": 16 if inst["State"] == "running" else 80, "Name": inst["State"]},
            "SubnetId": inst["Subnet"], "VpcId": sub["Vpc"],
            "PrivateIpAddress": inst["Priv"], "PublicIpAddress": inst["Pub"],
            "PrivateDnsName": f"ip-{inst['Priv'].replace('.', '-')}.ec2.internal",
            "PublicDnsName": (f"ec2-{inst['Pub'].replace('.', '-')}.compute-1.amazonaws.com" if inst["Pub"] else ""),
            "LaunchTime": inst["Launch"], "KeyName": inst["Key"], "Architecture": "x86_64",
            "Platform": None, "PlatformDetails": "Linux/UNIX", "VirtualizationType": "hvm",
            "RootDeviceType": "ebs", "RootDeviceName": "/dev/sda1", "EbsOptimized": True, "EnaSupport": True,
            "Hypervisor": "xen", "CpuOptions": {"CoreCount": 1, "ThreadsPerCore": 2},
            "Monitoring": {"State": "disabled"},
            "Placement": {"AvailabilityZone": sub["AZ"], "GroupName": "", "Tenancy": "default"},
            "SecurityGroups": [{"GroupId": s, "GroupName": SGS[s]["Name"]} for s in inst["SGs"]],
            "NetworkInterfaces": [net_iface],
            "BlockDeviceMappings": [{"DeviceName": "/dev/sda1", "Ebs": {
                "VolumeId": inst["Vol"], "Status": "attached", "AttachTime": inst["Launch"], "DeleteOnTermination": True}}],
            "IamInstanceProfile": {"Arn": f"arn:aws:iam::{ACCOUNT}:instance-profile/{inst['Profile']}",
                                    "Id": _det("AIPA", inst["Profile"], n=16).upper()},
            "MetadataOptions": {"State": "applied", "HttpTokens": _IMDS_TOKENS.get(iid, "required"),
                                "HttpPutResponseHopLimit": 2 if iid in _IMDS_TOKENS else 1,
                                "HttpEndpoint": "enabled", "HttpProtocolIpv6": "disabled",
                                "InstanceMetadataTags": "disabled"},
            "Tags": [{"Key": "Name", "Value": inst["Name"]}],
        })
    return {"Reservations": [{"ReservationId": _det("r-", o["InstanceId"]), "OwnerId": ACCOUNT, "Instances": [o]} for o in out]}


def ec2_vpcs(i, a, p):
    allow_ec2(i, "ec2:DescribeVpcs", "DescribeVpcs")
    return {"Vpcs": [{"VpcId": k, "CidrBlock": v["Cidr"], "State": "available", "OwnerId": ACCOUNT,
            "InstanceTenancy": "default", "IsDefault": False,
            "CidrBlockAssociationSet": [{"CidrBlock": v["Cidr"], "CidrBlockState": {"State": "associated"}}],
            "Tags": [{"Key": "Name", "Value": v["Name"]}] + v["Tags"]} for k, v in VPCS.items()]}


def ec2_subnets(i, a, p):
    allow_ec2(i, "ec2:DescribeSubnets", "DescribeSubnets")
    return {"Subnets": [{"SubnetId": k, "VpcId": v["Vpc"], "CidrBlock": v["Cidr"], "OwnerId": ACCOUNT,
            "AvailabilityZone": v["AZ"], "State": "available", "AvailableIpAddressCount": v["AvailIps"],
            "MapPublicIpOnLaunch": v["MapPublic"], "DefaultForAz": False,
            "Tags": [{"Key": "Name", "Value": v["Name"]}, {"Key": "tier", "Value": v["Tier"]}]}
            for k, v in SUBNETS.items()]}


def ec2_sgs(i, a, p):
    allow_ec2(i, "ec2:DescribeSecurityGroups", "DescribeSecurityGroups")
    out = []
    for gid, g in SGS.items():
        out.append({"GroupId": gid, "GroupName": g["Name"], "VpcId": g["Vpc"], "OwnerId": ACCOUNT, "Description": g["Desc"],
                    "IpPermissions": [{"IpProtocol": r["Proto"], "FromPort": r["Port"], "ToPort": r["Port"],
                                       "IpRanges": [{"CidrIp": r["Src"]}], "Ipv6Ranges": [],
                                       "PrefixListIds": [], "UserIdGroupPairs": []} for r in g["Inbound"]],
                    "IpPermissionsEgress": [{"IpProtocol": "-1", "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
                                              "Ipv6Ranges": [], "PrefixListIds": [], "UserIdGroupPairs": []}],
                    "Tags": g["Tags"]})
    return {"SecurityGroups": out}


def ec2_rts(i, a, p):
    allow_ec2(i, "ec2:DescribeRouteTables", "DescribeRouteTables")
    out = []
    for k, v in ROUTE_TABLES.items():
        assocs = [{"RouteTableAssociationId": _det("rtbassoc-", k, sid), "RouteTableId": k,
                   "SubnetId": sid, "Main": False} for sid in v["Assoc"]]
        if v["Main"]:
            assocs = [{"RouteTableAssociationId": _det("rtbassoc-", k, "main"), "RouteTableId": k, "Main": True}]
        out.append({"RouteTableId": k, "VpcId": v["Vpc"], "OwnerId": ACCOUNT, "Associations": assocs,
                    "Routes": [{"DestinationCidrBlock": r["Dest"],
                                "GatewayId": r["Target"] if r["Target"] in ("local",) or r["Target"].startswith("igw-") else None,
                                "NatGatewayId": r["Target"] if r["Target"].startswith("nat-") else None,
                                "VpcPeeringConnectionId": r["Target"] if r["Target"].startswith("pcx-") else None,
                                "State": "active", "Origin": "CreateRouteTable" if r["Target"] == "local" else "CreateRoute"}
                               for r in v["Routes"]]})
    return {"RouteTables": out}


def ec2_igws(i, a, p):
    allow_ec2(i, "ec2:DescribeInternetGateways", "DescribeInternetGateways")
    return {"InternetGateways": [{"InternetGatewayId": k, "OwnerId": ACCOUNT,
            "Attachments": [{"VpcId": v, "State": "available"}]} for k, v in IGWS.items()]}


def ec2_nats(i, a, p):
    allow_ec2(i, "ec2:DescribeNatGateways", "DescribeNatGateways")
    out = []
    for k, v in NATGWS.items():
        sub = SUBNETS[v["Subnet"]]
        priv = sub["Cidr"].split("/")[0].rsplit(".", 1)[0] + ".10"
        out.append({"NatGatewayId": k, "SubnetId": v["Subnet"], "VpcId": v["Vpc"], "State": "available",
            "ConnectivityType": "public", "CreateTime": "2026-01-15T06:00:00+00:00",
            "NatGatewayAddresses": [{"PublicIp": v["Ip"], "PrivateIp": priv,
                                     "AllocationId": "eipalloc-" + v["Eni"][4:21], "NetworkInterfaceId": v["Eni"]}]})
    return {"NatGateways": out}


def ec2_nacls(i, a, p):
    allow_ec2(i, "ec2:DescribeNetworkAcls", "DescribeNetworkAcls")
    out = []
    for k, v in NACLS.items():
        entries = [{"RuleNumber": e["Rule"], "Protocol": e["Proto"], "RuleAction": e["Action"],
                    "Egress": e["Egress"], "CidrBlock": e["Cidr"],
                    **({"PortRange": {"From": e["Port"][0], "To": e["Port"][1]}} if e["Port"] else {})}
                   for e in v["Entries"]]
        out.append({"NetworkAclId": k, "VpcId": v["Vpc"], "OwnerId": ACCOUNT, "IsDefault": v["Default"],
                    "Associations": [{"NetworkAclAssociationId": _det("aclassoc-", k, sid), "NetworkAclId": k,
                                       "SubnetId": sid} for sid in v["Assoc"]],
                    "Entries": entries, "Tags": []})
    return {"NetworkAcls": out}


def ec2_vpc_endpoints(i, a, p):
    allow_ec2(i, "ec2:DescribeVpcEndpoints", "DescribeVpcEndpoints")
    out = []
    for k, v in VPC_ENDPOINTS.items():
        out.append({"VpcEndpointId": k, "VpcEndpointType": v["Type"], "VpcId": v["Vpc"],
                    "ServiceName": v["Service"], "State": "available",
                    "SubnetIds": v["Subnets"], "RouteTableIds": v["RouteTables"],
                    "Groups": [], "PrivateDnsEnabled": v["Type"] == "Interface",
                    "CreationTimestamp": "2026-01-15T06:00:00+00:00", "Tags": []})
    return {"VpcEndpoints": out}


def ec2_peers(i, a, p):
    allow_ec2(i, "ec2:DescribeVpcPeeringConnections", "DescribeVpcPeeringConnections")
    out = []
    for k, v in PEERINGS.items():
        out.append({"VpcPeeringConnectionId": k, "Status": {"Code": v["Status"], "Message": "Active"},
                    "RequesterVpcInfo": {"VpcId": v["Requester"], "OwnerId": ACCOUNT, "CidrBlock": VPCS[v["Requester"]]["Cidr"]},
                    "AccepterVpcInfo": {"VpcId": v["Accepter"], "OwnerId": ACCOUNT, "CidrBlock": VPCS[v["Accepter"]]["Cidr"]}})
    return {"VpcPeeringConnections": out}



def _ids(flag_name, a, p):
    """Return the ids given to a multi-value flag (None if the flag was not used)."""
    if flag_name not in a:
        return None
    v = a[flag_name]
    if v is True:
        raise AwsError(
            "Usage",
            "usage: aws [options] <command> <subcommand> [<subcommand> ...] [parameters]\n"
            "To see help text, you can run:\n\n  aws help\n  aws <command> help\n"
            "  aws <command> <subcommand> help\n\n"
            f"aws: error: argument --{flag_name}: expected at least one argument",
        )
    return [v] + list(p)


def ec2_images(i, a, p):
    allow_ec2(i, "ec2:DescribeImages", "DescribeImages")
    wanted = _ids("image-ids", a, p)
    if wanted:
        missing = [x for x in wanted if x not in IMAGES]
        if missing:
            raise AwsError("InvalidAMIID.NotFound", f"The image id '[{', '.join(missing)}]' does not exist", "DescribeImages")
    out = []
    for ami, v in IMAGES.items():
        if wanted and ami not in wanted:
            continue
        out.append({
            "Architecture": "x86_64", "CreationDate": v["Created"], "ImageId": ami,
            "ImageLocation": f"{ACCOUNT}/{v['Name']}", "ImageType": "machine", "Public": False,
            "OwnerId": ACCOUNT, "PlatformDetails": "Linux/UNIX", "UsageOperation": "RunInstances",
            "State": "available",
            "BlockDeviceMappings": [{"DeviceName": "/dev/sda1", "Ebs": {
                "DeleteOnTermination": True, "SnapshotId": v["Snap"], "VolumeSize": 20,
                "VolumeType": "gp3", "Encrypted": False}}],
            "Description": v["Desc"], "EnaSupport": True, "Hypervisor": "xen", "Name": v["Name"],
            "RootDeviceName": "/dev/sda1", "RootDeviceType": "ebs", "SriovNetSupport": "simple",
            "VirtualizationType": "hvm", "DeprecationTime": None,
            "Tags": [{"Key": "Name", "Value": v["Name"]}],
        })
    return {"Images": out}


def ec2_regions(i, a, p):
    allow_ec2(i, "ec2:DescribeRegions", "DescribeRegions")
    return {"Regions": list(REGIONS)}


def ec2_volumes(i, a, p):
    allow_ec2(i, "ec2:DescribeVolumes", "DescribeVolumes")
    wanted = _ids("volume-ids", a, p)
    out = []
    for vid, v in VOLUMES.items():
        if wanted and vid not in wanted:
            continue
        attachments = []
        if v["Instance"]:
            inst = INSTANCES[v["Instance"]]
            attachments.append({"VolumeId": vid, "InstanceId": v["Instance"], "Device": v["Device"],
                                 "State": "attached", "AttachTime": inst["Launch"], "DeleteOnTermination": True})
        out.append({"VolumeId": vid, "Size": v["Size"], "State": "in-use" if v["Instance"] else "available",
                    "VolumeType": v["Type"], "AvailabilityZone": v["AZ"], "Iops": 3000, "Throughput": 125,
                    "CreateTime": (INSTANCES[v["Instance"]]["Launch"] if v["Instance"] else "2026-03-08T10:22:41+00:00"),
                    "Encrypted": False, "SnapshotId": v["Snap"],
                    "MultiAttachEnabled": False, "Attachments": attachments,
                    "Tags": [{"Key": "Name", "Value": v["Name"]}]})
    if wanted:
        missing = [x for x in wanted if x not in VOLUMES]
        if missing:
            raise AwsError("InvalidVolume.NotFound", f"The volume '{missing[0]}' does not exist", "DescribeVolumes")
    return {"Volumes": out}


def ec2_snapshots(i, a, p):
    allow_ec2(i, "ec2:DescribeSnapshots", "DescribeSnapshots")
    wanted = _ids("snapshot-ids", a, p)
    out = []
    for sid, v in SNAPSHOTS.items():
        if wanted and sid not in wanted:
            continue
        out.append({"SnapshotId": sid, "VolumeId": v["Vol"], "State": "completed", "Progress": "100%",
                    "StartTime": v["Start"], "OwnerId": ACCOUNT, "Description": v["Desc"],
                    "VolumeSize": v["Size"], "Encrypted": False, "Tags": []})
    if wanted:
        missing = [x for x in wanted if x not in SNAPSHOTS]
        if missing:
            raise AwsError("InvalidSnapshot.NotFound", f"The snapshot '{missing[0]}' does not exist", "DescribeSnapshots")
    return {"Snapshots": out}


def ec2_snapshot_attr(i, a, p):
    allow_ec2(i, "ec2:DescribeSnapshotAttribute", "DescribeSnapshotAttribute")
    sid = a.get("snapshot-id")
    attr = a.get("attribute")
    if not sid or not attr or sid is True or attr is True:
        raise AwsError(
            "Usage",
            "usage: aws ec2 describe-snapshot-attribute --snapshot-id <id> "
            "--attribute createVolumePermission|productCodes",
        )
    if sid not in SNAPSHOTS:
        raise AwsError("InvalidSnapshot.NotFound", f"The snapshot '{sid}' does not exist", "DescribeSnapshotAttribute")
    if attr not in ("createVolumePermission", "productCodes"):
        raise AwsError("InvalidParameterValue", f"Value ({attr}) for parameter attribute is invalid. "
                        "Unknown attribute found", "DescribeSnapshotAttribute")
    out = {"SnapshotId": sid}
    if attr == "createVolumePermission":
        out["CreateVolumePermissions"] = [{"Group": "all"}] if SNAPSHOTS[sid]["Public"] else []
    else:
        out["ProductCodes"] = []
    return out


def ec2_addresses(i, a, p):
    allow_ec2(i, "ec2:DescribeAddresses", "DescribeAddresses")
    out = []
    for alloc, v in ADDRESSES.items():
        inst = INSTANCES[v["Instance"]]
        out.append({
            "InstanceId": v["Instance"], "PublicIp": v["Ip"], "AllocationId": alloc,
            "AssociationId": v["Assoc"], "Domain": "vpc", "NetworkInterfaceId": inst["Eni"],
            "NetworkInterfaceOwnerId": ACCOUNT, "PrivateIpAddress": inst["Priv"],
            "Tags": [{"Key": "Name", "Value": v["Name"]}],
            "PublicIpv4Pool": "amazon", "NetworkBorderGroup": "us-east-1",
        })
    return {"Addresses": out}


def _mac(eni):
    h = eni[4:14]
    return "0a:" + ":".join(h[k:k + 2] for k in (0, 2, 4, 6, 8))


def ec2_enis(i, a, p):
    allow_ec2(i, "ec2:DescribeNetworkInterfaces", "DescribeNetworkInterfaces")
    wanted = _ids("network-interface-ids", a, p)
    pub2alloc = {v["Ip"]: k for k, v in ADDRESSES.items()}
    out = []
    for iid, inst in INSTANCES.items():
        sub = SUBNETS[inst["Subnet"]]
        eni = {
            "NetworkInterfaceId": inst["Eni"], "SubnetId": inst["Subnet"], "VpcId": sub["Vpc"],
            "AvailabilityZone": sub["AZ"], "Description": "Primary network interface", "OwnerId": ACCOUNT,
            "RequesterManaged": False, "Status": "in-use", "MacAddress": _mac(inst["Eni"]),
            "PrivateDnsName": f"ip-{inst['Priv'].replace('.', '-')}.ec2.internal",
            "PrivateIpAddress": inst["Priv"], "SourceDestCheck": True, "InterfaceType": "interface",
            "Groups": [{"GroupId": s, "GroupName": SGS[s]["Name"]} for s in inst["SGs"]],
            "PrivateIpAddresses": [{"Primary": True, "PrivateIpAddress": inst["Priv"],
                "PrivateDnsName": f"ip-{inst['Priv'].replace('.', '-')}.ec2.internal"}],
            "Attachment": {"AttachTime": inst["Launch"], "AttachmentId": "eni-attach-" + inst["Eni"][4:21],
                "DeleteOnTermination": True, "DeviceIndex": 0, "Status": "attached",
                "InstanceId": iid, "InstanceOwnerId": ACCOUNT},
            "TagSet": [],
        }
        if inst["Pub"]:
            eni["Association"] = {"AllocationId": pub2alloc.get(inst["Pub"]), "IpOwnerId": ACCOUNT,
                "PublicDnsName": f"ec2-{inst['Pub'].replace('.', '-')}.compute-1.amazonaws.com",
                "PublicIp": inst["Pub"]}
            if not eni["Association"]["AllocationId"]:
                del eni["Association"]["AllocationId"]
        out.append(eni)
    for nid, n in NATGWS.items():
        sub = SUBNETS[n["Subnet"]]
        priv = sub["Cidr"].split("/")[0].rsplit(".", 1)[0] + ".10"
        out.append({
            "NetworkInterfaceId": n["Eni"], "SubnetId": n["Subnet"], "VpcId": n["Vpc"],
            "AvailabilityZone": sub["AZ"], "Description": f"Interface for NAT Gateway {nid}", "OwnerId": ACCOUNT,
            "RequesterId": "amazon-aws", "RequesterManaged": True, "Status": "in-use", "MacAddress": _mac(n["Eni"]),
            "PrivateDnsName": f"ip-{priv.replace('.', '-')}.ec2.internal", "PrivateIpAddress": priv,
            "SourceDestCheck": False, "InterfaceType": "nat_gateway", "Groups": [],
            "PrivateIpAddresses": [{"Primary": True, "PrivateIpAddress": priv,
                "PrivateDnsName": f"ip-{priv.replace('.', '-')}.ec2.internal",
                "Association": {"IpOwnerId": "amazon-aws", "PublicIp": n["Ip"]}}],
            "Association": {"IpOwnerId": "amazon-aws", "PublicIp": n["Ip"]},
            "Attachment": {"AttachmentId": "eni-attach-" + n["Eni"][4:21], "DeleteOnTermination": False,
                "DeviceIndex": 1, "Status": "attached", "InstanceOwnerId": "amazon-aws"},
            "TagSet": [],
        })
    if wanted:
        missing = [x for x in wanted if x not in {o["NetworkInterfaceId"] for o in out}]
        if missing:
            raise AwsError("InvalidNetworkInterfaceID.NotFound",
                           f"The networkInterface ID '{missing[0]}' does not exist", "DescribeNetworkInterfaces")
        out = [o for o in out if o["NetworkInterfaceId"] in wanted]
    return {"NetworkInterfaces": out}
