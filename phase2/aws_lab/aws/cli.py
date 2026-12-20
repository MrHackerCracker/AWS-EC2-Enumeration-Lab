"""aws CLI argument parsing and operation dispatch (HANDLERS)."""

from aws_lab.aws.configure import aws_configure
from aws_lab.aws.output import render_output
from aws_lab.aws.permissions import current_ident
from aws_lab.aws.services.ec2 import (
    ec2_igws,
    ec2_instances,
    ec2_nacls,
    ec2_nats,
    ec2_peers,
    ec2_regions,
    ec2_rts,
    ec2_sgs,
    ec2_snapshot_attr,
    ec2_snapshots,
    ec2_subnets,
    ec2_volumes,
    ec2_vpcs,
    ec2_vpc_endpoints,
    ec2_addresses,
    ec2_enis,
    ec2_images,
)
from aws_lab.aws.services.iam import (
    iam_get_policy,
    iam_get_policy_version,
    iam_get_role,
    iam_get_user,
    iam_list_attached_role_policies,
    iam_list_attached_user_policies,
    iam_list_policies,
    iam_list_role_policies,
    iam_list_roles,
    iam_list_user_policies,
    iam_list_users,
)
from aws_lab.aws.services.logs import (
    logs_describe_groups,
    logs_describe_streams,
    logs_filter_events,
    logs_get_events,
)
from aws_lab.aws.services.sts import sts_assume_role, sts_caller
from aws_lab.data.network import REGIONS
from aws_lab.config import jmespath
from aws_lab.errors import AwsError
from aws_lab.state import STATE
from aws_lab.utils import camel, j


HANDLERS = {
    ("sts", "get-caller-identity"): sts_caller,
    ("sts", "assume-role"): sts_assume_role,
    ("logs", "describe-log-groups"): logs_describe_groups,
    ("logs", "describe-log-streams"): logs_describe_streams,
    ("logs", "get-log-events"): logs_get_events,
    ("logs", "filter-log-events"): logs_filter_events,
    ("ec2", "describe-instances"): ec2_instances,
    ("ec2", "describe-vpcs"): ec2_vpcs,
    ("ec2", "describe-subnets"): ec2_subnets,
    ("ec2", "describe-security-groups"): ec2_sgs,
    ("ec2", "describe-route-tables"): ec2_rts,
    ("ec2", "describe-internet-gateways"): ec2_igws,
    ("ec2", "describe-nat-gateways"): ec2_nats,
    ("ec2", "describe-vpc-peering-connections"): ec2_peers,
    ("ec2", "describe-images"): ec2_images,
    ("ec2", "describe-addresses"): ec2_addresses,
    ("ec2", "describe-network-interfaces"): ec2_enis,
    ("ec2", "describe-network-acls"): ec2_nacls,
    ("ec2", "describe-vpc-endpoints"): ec2_vpc_endpoints,
    ("ec2", "describe-regions"): ec2_regions,
    ("ec2", "describe-volumes"): ec2_volumes,
    ("ec2", "describe-snapshots"): ec2_snapshots,
    ("ec2", "describe-snapshot-attribute"): ec2_snapshot_attr,
    ("iam", "get-user"): iam_get_user,
    ("iam", "list-users"): iam_list_users,
    ("iam", "get-role"): iam_get_role,
    ("iam", "list-roles"): iam_list_roles,
    ("iam", "list-attached-role-policies"): iam_list_attached_role_policies,
    ("iam", "list-attached-user-policies"): iam_list_attached_user_policies,
    ("iam", "list-policies"): iam_list_policies,
    ("iam", "get-policy"): iam_get_policy,
    ("iam", "get-policy-version"): iam_get_policy_version,
    ("iam", "list-role-policies"): iam_list_role_policies,
    ("iam", "list-user-policies"): iam_list_user_policies,
}


SERVICES = ("sts", "logs", "ec2", "iam", "configure")

# global options that take a value (so their value is not mistaken for the service/operation)
_GLOBAL_VALUE_FLAGS = {"region", "profile", "output", "query", "endpoint-url", "ca-bundle",
                       "cli-read-timeout", "cli-connect-timeout", "color"}

_USAGE_HDR = ("usage: aws [options] <command> <subcommand> [<subcommand> ...] [parameters]\n"
              "To see help text, you can run:\n\n  aws help\n  aws <command> help\n"
              "  aws <command> <subcommand> help\n\n")


def parse_args(tokens):
    """Flags -> value (a str, or a list when several values follow one flag); positionals are
    only the strays that follow no flag. Supports --flag value and --flag=value."""
    flags, pos, cur, k = {}, [], None, 0
    while k < len(tokens):
        t = tokens[k]
        if t.startswith("--") and len(t) > 2:
            name, eq, val = t[2:].partition("=")
            cur = name
            flags[name] = val if eq else True
            if eq:
                cur = None
        elif cur is not None:
            if flags[cur] is True:
                flags[cur] = t
            else:
                pos.append(t)      # extra values for a multi-value flag (--instance-ids a b c)
        else:
            pos.append(t)
        k += 1
    return flags, pos


def _split_service_op(tokens):
    """Pull the first two real positionals (service, operation) out of the token list, skipping
    global options and their values (e.g. `aws --region us-east-1 ec2 describe-instances`)."""
    found, rest, k = [], [], 0
    while k < len(tokens):
        t = tokens[k]
        if t.startswith("--"):
            rest.append(t)
            name = t[2:].split("=", 1)[0]
            if "=" not in t and name in _GLOBAL_VALUE_FLAGS and k + 1 < len(tokens):
                rest.append(tokens[k + 1])
                k += 1
        elif len(found) < 2:
            found.append(t)
        else:
            rest.append(t)
        k += 1
    return found, rest


def _strip_none(x):
    """Real AWS responses omit null fields."""
    if isinstance(x, dict):
        return {k: _strip_none(v) for k, v in x.items() if v is not None}
    if isinstance(x, list):
        return [_strip_none(v) for v in x]
    return x


# --- id / --filters support (applied once here instead of in every handler) -------------------
# op -> (list key, id key, id flag, not-found error code, noun)
_ID_FILTERS = {
    "describe-vpcs": ("Vpcs", "VpcId", "vpc-ids", "InvalidVpcID.NotFound", "vpc ID"),
    "describe-subnets": ("Subnets", "SubnetId", "subnet-ids", "InvalidSubnetID.NotFound", "subnet ID"),
    "describe-security-groups": ("SecurityGroups", "GroupId", "group-ids", "InvalidGroup.NotFound", "security group ID"),
    "describe-route-tables": ("RouteTables", "RouteTableId", "route-table-ids", "InvalidRouteTableID.NotFound", "route table ID"),
    "describe-internet-gateways": ("InternetGateways", "InternetGatewayId", "internet-gateway-ids", "InvalidInternetGatewayID.NotFound", "internetGateway ID"),
    "describe-nat-gateways": ("NatGateways", "NatGatewayId", "nat-gateway-ids", "NatGatewayNotFound", "NAT gateway"),
    "describe-network-acls": ("NetworkAcls", "NetworkAclId", "network-acl-ids", "InvalidNetworkAclID.NotFound", "networkAcl ID"),
    "describe-addresses": ("Addresses", "AllocationId", "allocation-ids", "InvalidAllocationID.NotFound", "allocation ID"),
}
_FILTER_KEYS = {  # filter name -> resource field
    "vpc-id": "VpcId", "subnet-id": "SubnetId", "group-id": "GroupId", "group-name": "GroupName",
    "instance-id": "InstanceId", "instance-type": "InstanceType", "image-id": "ImageId",
    "cidr-block": "CidrBlock", "cidr": "CidrBlock", "availability-zone": "AvailabilityZone",
    "private-ip-address": "PrivateIpAddress", "ip-address": "PublicIpAddress",
    "key-name": "KeyName", "state": "State", "volume-id": "VolumeId", "snapshot-id": "SnapshotId",
}


def _ids_from(flags, pos, name):
    if name not in flags:
        return None
    v = flags[name]
    if v is True:
        raise AwsError("Usage", _USAGE_HDR + f"aws: error: argument --{name}: expected at least one argument")
    return ([v] if not isinstance(v, list) else v) + list(pos)


def _parse_filters(flags, pos):
    """--filters Name=tag:Name,Values=a,b  [Name=... ...]  ->  [(name, [values])]"""
    if "filters" not in flags:
        return []
    raw = flags["filters"]
    if raw is True:
        raise AwsError("Usage", _USAGE_HDR + "aws: error: argument --filters: expected at least one argument")
    out = []
    for item in [raw] + list(pos):
        name, vals = None, []
        if item.strip().startswith("[") or item.strip().startswith("{"):
            try:
                import json as _json
                parsed = _json.loads(item)
                parsed = parsed if isinstance(parsed, list) else [parsed]
                out += [(f["Name"], list(f.get("Values", []))) for f in parsed]
            except Exception:
                raise AwsError("Usage", _USAGE_HDR + "aws: error: argument --filters: Invalid JSON")
            continue
        for part in item.replace("Name=", "\0Name=").replace(",Values=", "\0Values=").split("\0"):
            if part.startswith("Name="):
                name = part[5:].strip(",")
            elif part.startswith("Values="):
                vals = part[7:].split(",")
        if name:
            out.append((name, vals))
    return out


def _matches(res, name, vals):
    if name.startswith("tag:"):
        key = name[4:]
        return any(t.get("Key") == key and t.get("Value") in vals for t in res.get("Tags", []))
    if name == "tag-key":
        return any(t.get("Key") in vals for t in res.get("Tags", []))
    if name == "instance-state-name":
        return (res.get("State") or {}).get("Name") in vals
    field = _FILTER_KEYS.get(name)
    if field is None:
        return True
    v = res.get(field)
    if isinstance(v, dict):
        v = v.get("Name")
    return v in vals


def _apply_filters(op, out, flags, pos):
    if not isinstance(out, dict):
        return out
    filters = _parse_filters(flags, pos) if "filters" in flags else []
    if op == "describe-instances":
        ids = _ids_from(flags, pos, "instance-ids")
        if ids:
            have = {i["InstanceId"] for r in out["Reservations"] for i in r["Instances"]}
            bad = [x for x in ids if x not in have]
            if bad:
                raise AwsError("InvalidInstanceID.NotFound", f"The instance ID '{bad[0]}' does not exist", "DescribeInstances")
        for r in out["Reservations"]:
            r["Instances"] = [i for i in r["Instances"]
                              if (not ids or i["InstanceId"] in ids)
                              and all(_matches(i, n, v) for n, v in filters)]
        out["Reservations"] = [r for r in out["Reservations"] if r["Instances"]]
        return out
    spec = _ID_FILTERS.get(op)
    if spec:
        lst, idk, flag, code, noun = spec
        ids = _ids_from(flags, pos, flag)
        if ids:
            have = {x.get(idk) for x in out[lst]}
            bad = [x for x in ids if x not in have]
            if bad:
                raise AwsError(code, f"The {noun} '{bad[0]}' does not exist", camel(op))
        out[lst] = [x for x in out[lst] if (not ids or x.get(idk) in ids)
                    and all(_matches(x, n, v) for n, v in filters)]
    elif filters:
        for key, val in out.items():
            if isinstance(val, list) and val and isinstance(val[0], dict):
                out[key] = [x for x in val if all(_matches(x, n, v) for n, v in filters)]
    return out


def _help_service(svc):
    ops = sorted(o for s, o in HANDLERS if s == svc)
    if svc == "configure":
        ops = ["list", "get", "set"]
    return (f"\nNAME\n       {svc}\n\nAVAILABLE COMMANDS\n" + "".join(f"       o {o}\n" for o in ops) + "\n")


def _invalid_choice(what, choices):
    return (_USAGE_HDR + f"aws: error: argument {what}: Invalid choice, valid choices are:\n\n"
            + "\n".join(choices) + "\n")


def run_aws(tokens):
    if not tokens or tokens[0] in ("help", "--help"):
        return ("usage: aws <service> <operation> [parameters]\n"
                "services: sts logs ec2 iam\n"
                "  aws sts get-caller-identity\n"
                "  aws sts assume-role --role-arn <arn> --role-session-name <n>\n"
                "  aws logs describe-log-groups | describe-log-streams --log-group-name <n> |\n"
                "           get-log-events --log-group-name <n> --log-stream-name <stream> |\n"
                "           filter-log-events --log-group-name <n> [--filter-pattern <pat>]\n"
                "           [--start-time <epoch-ms>] [--end-time <epoch-ms>] [--limit <n>]\n"
                "  aws ec2 describe-instances|describe-vpcs|describe-subnets|describe-security-groups|\n"
                "          describe-route-tables|describe-internet-gateways|describe-nat-gateways|describe-vpc-peering-connections|\n"
                "          describe-images [--image-ids <ids>] | describe-addresses | describe-network-interfaces [--network-interface-ids <ids>] |\n"
                "          describe-network-acls | describe-vpc-endpoints | describe-regions |\n"
                "          describe-volumes [--volume-ids <ids>] | describe-snapshots [--snapshot-ids <ids>] |\n"
                "          describe-snapshot-attribute --snapshot-id <id> --attribute createVolumePermission|productCodes\n"
                "          (also: --instance-ids/--vpc-ids-style id flags and --filters Name=<n>,Values=<v>)\n"
                "  aws iam get-user [--user-name <n>] | list-users | get-role --role-name <n> | list-roles |\n"
                "           list-attached-role-policies --role-name <n> | list-attached-user-policies --user-name <n> |\n"
                "           list-policies | get-policy --policy-arn <arn> | get-policy-version --policy-arn <arn> --version-id <id> |\n"
                "           list-role-policies --role-name <n> | list-user-policies --user-name <n>\n"
                "also: aws configure [list|get|set]\n")
    if tokens[0] == "--version":
        return "aws-cli/2.17.2 Python/3.12.1 Linux/6.5.0 exe/x86_64.ubuntu.24 prompt/off\n"
    found, rest = _split_service_op(tokens)
    if not found:
        return "usage: aws <service> <operation> [parameters]\n"
    svc = found[0]
    if svc == "help":
        return run_aws([])
    if svc == "configure":
        return aws_configure(tokens[tokens.index("configure") + 1:])
    if svc not in SERVICES:
        return _invalid_choice("command", sorted(SERVICES))
    if len(found) < 2:
        return _USAGE_HDR + "aws: error: the following arguments are required: operation\n"
    op = found[1]
    if op == "help":
        return _help_service(svc)
    fn = HANDLERS.get((svc, op))
    if not fn:
        return _invalid_choice("operation", sorted(o for s, o in HANDLERS if s == svc))
    flags, pos = parse_args(rest)
    if "help" in pos and not flags:
        return f"\nNAME\n       {op}\n\nDESCRIPTION\n       (no manual entry in this simulation; see 'aws help')\n\n"
    fmt = flags.get("output") or STATE.get("output") or "json"
    if fmt is not True and fmt not in ("json", "text", "table", "yaml", "yaml-stream"):
        return (_USAGE_HDR + "aws: error: argument --output: Invalid choice, valid choices are:\n\n"
                "json                                     | text\ntable                                    | yaml\n"
                "yaml-stream\n")
    try:
        ident = current_ident(camel(op))
        region = flags.get("region")
        region = STATE.get("region") if region in (None, True) else region
        if svc == "ec2" and region not in {r["RegionName"] for r in REGIONS}:
            return f'\nCould not connect to the endpoint URL: "https://ec2.{region}.amazonaws.com/"\n'
        out = fn(ident, flags, pos)
        if svc == "ec2":
            out = _apply_filters(op, out, flags, pos)
            if region != "us-east-1" and op != "describe-regions":
                out = {k: [] if isinstance(v, list) else v for k, v in out.items()}
            out = _strip_none(out)
    except AwsError as e:
        if e.code in ("NoCreds", "Usage"):
            return e.msg + "\n"
        return f"\nAn error occurred ({e.code}) when calling the {e.op or camel(op)} operation: {e.msg}\n"
    except KeyboardInterrupt:
        raise
    except Exception:
        return "\nAn error occurred (InternalFailure) when calling the " + camel(op) + " operation (reached max retries: 2): An internal error has occurred.\n"
    if isinstance(out, str):
        return out
    q = flags.get("query")
    if q and q is not True:
        if jmespath is None:
            return "(pip install jmespath to use --query)\n" + j(out)
        try:
            out = jmespath.search(q, out)
        except Exception as e:
            return f"\nbad jmespath expression: {e}\n"
    return render_output(out, flags.get("output") or STATE.get("output"), op)
