"""
Mock EC2 Instance Metadata Service (IMDSv1/v2-ish).

Defines the `imds` Flask app. Not meant to be run directly — run.py
imports this and starts it on its own thread/port.

This models the real metadata tree shape as closely as practical:
  - /latest/meta-data/<anything> walks a nested dict, same as the real
    service walks its own internal tree.
  - A "directory" node (dict) returns a newline-separated listing of its
    children, with a trailing "/" on each child that is itself a
    directory — exactly how the real IMDS responds to e.g.
    /latest/meta-data/iam/ or /latest/meta-data/placement/.
  - A "leaf" node (string) returns that value as plain text.
  - A few endpoints that are genuinely special-shaped in real AWS
    (iam/info, iam/security-credentials/<role>, dynamic/instance-identity/
    document, public-keys/, the IMDSv2 token endpoint) are implemented as
    their own routes rather than forced into the generic tree, because
    their response shape (JSON, or a weird "0=name" format) doesn't match
    the plain "list of children" pattern everything else uses.

If you want to run just this service on its own for testing:
    python imds_mock.py
"""

import secrets

from flask import Flask, Response, jsonify, request

import config

imds = Flask("imds_mock")

MAC_ADDRESS = config.MAC_ADDRESS
SUBNET_ID = config.SUBNET_ID
VPC_ID = config.VPC_ID
ENI_ID = config.ENI_ID
SG_ID = config.SG_ID
RESERVATION_ID = config.RESERVATION_ID
HOSTNAME_INTERNAL = f"ip-{config.PRIVATE_IP.replace('.', '-')}.ec2.internal"
PUBLIC_HOSTNAME = (
    f"ec2-{config.PUBLIC_IP.replace('.', '-')}.compute-1.amazonaws.com"
)

# ------------------------------------------------------------------------
# The metadata tree. Dicts are "directories"; strings are leaf values.
# iam/ and dynamic/ are deliberately NOT included here — they're handled
# by their own routes below because their responses are JSON / special.
# ------------------------------------------------------------------------
META_DATA_TREE = {
    "ami-id": config.AMI_ID,
    "ami-launch-index": "0",
    "ami-manifest-path": "(unknown)",
    "block-device-mapping": {
        "ami": "/dev/xvda",
        "root": "/dev/xvda",
    },
    "hostname": HOSTNAME_INTERNAL,
    "instance-action": "none",
    "instance-id": config.INSTANCE_ID,
    "instance-life-cycle": "on-demand",
    "instance-type": config.INSTANCE_TYPE,
    "local-hostname": HOSTNAME_INTERNAL,
    "local-ipv4": config.PRIVATE_IP,
    "mac": MAC_ADDRESS,
    "network": {
        "interfaces": {
            "macs": {
                MAC_ADDRESS: {
                    "device-number": "0",
                    "interface-id": ENI_ID,
                    "local-hostname": HOSTNAME_INTERNAL,
                    "local-ipv4s": config.PRIVATE_IP,
                    "mac": MAC_ADDRESS,
                    "owner-id": config.ACCOUNT_ID,
                    "security-group-ids": SG_ID,
                    "security-groups": config.SG_NAME,
                    "subnet-id": SUBNET_ID,
                    "subnet-ipv4-cidr-block": config.SUBNET_CIDR,
                    "vpc-id": VPC_ID,
                    "vpc-ipv4-cidr-block": config.VPC_CIDR,
                }
            }
        }
    },
    "placement": {
        "availability-zone": config.AVAILABILITY_ZONE,
        "availability-zone-id": config.AVAILABILITY_ZONE_ID,
        "region": config.REGION,
    },
    "profile": "default",
    "public-hostname": PUBLIC_HOSTNAME,
    "public-ipv4": config.PUBLIC_IP,
    "reservation-id": RESERVATION_ID,
    "security-groups": config.SG_NAME,
    "services": {
        "domain": "amazonaws.com",
        "partition": "aws",
    },
}


def _log_imds_hit(path):
    peer = request.remote_addr
    print(f"[IMDS :{config.IMDS_PORT}] hit from {peer} -> {path}", flush=True)


def _render_node(node):
    """Directory listing for a dict, plain text for a leaf."""
    if isinstance(node, dict):
        children = sorted(k + "/" if isinstance(v, dict) else k for k, v in node.items())
        return Response("\n".join(children) + "\n", mimetype="text/plain")
    return Response(str(node), mimetype="text/plain")


# ------------------------------------------------------------------------
# Root
# ------------------------------------------------------------------------
@imds.route("/latest/")
@imds.route("/latest")
def latest_root():
    _log_imds_hit("/latest/")
    return Response("meta-data/\ndynamic/\napi/\nuser-data\n", mimetype="text/plain")


@imds.route("/latest/user-data")
def user_data():
    _log_imds_hit("user-data")
    # Real IMDS returns 404 here when no user-data was set at launch.
    return Response("Not Found", status=404)


# ------------------------------------------------------------------------
# meta-data — generic walk, plus the special-shaped sub-trees
# ------------------------------------------------------------------------
@imds.route("/latest/meta-data/")
@imds.route("/latest/meta-data")
def meta_root():
    _log_imds_hit("/latest/meta-data/")
    children = sorted(k + "/" if isinstance(v, dict) else k for k, v in META_DATA_TREE.items())
    children.append("iam/")
    return Response("\n".join(children) + "\n", mimetype="text/plain")


PUBLIC_KEY_NAME = "bloomandco-prod-keypair"
PUBLIC_KEY_BODY = (
    "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQCqANB6M8wcnz33iFO/pY6SocADS7CaGpzrnapcR0mJCaGvrSh0h"
    "+E07UW13bqZa08o8GtMKDtHWbh3+4f7XNetwC5YeU5dwCGv4McBNhw/lrkCRt3Qx9pyBvRZZR5sB+k7ZsBTB7iNhfOq"
    "x8WQlNE0J1b20wCx6gjUQTLgq//me0VUoJbkt2qSHC54RK0jiI17RvdOaNv8gvRAHbS9vUBXn5KQRZBPqk0xz+VO/iP"
    "UeLgbdhRoov0SY6DcxwrVsDzbMUf+/DzfhcdU2yK+Kmtp9K7LA8WpYC0iz2NUPGjM3oCeR+iBmd0vhEgwC/4lwIO0tWP"
    "XpybsgmBZuaRk+QQp9E2LUGpShgtitlkBLjXCms/EmoztvgR== bloomandco-prod-keypair"
)


@imds.route("/latest/meta-data/public-keys/")
@imds.route("/latest/meta-data/public-keys")
def public_keys_list():
    _log_imds_hit("public-keys/")
    return Response(f"0={PUBLIC_KEY_NAME}\n", mimetype="text/plain")


@imds.route("/latest/meta-data/public-keys/0/")
@imds.route("/latest/meta-data/public-keys/0")
def public_key_0_list():
    _log_imds_hit("public-keys/0/")
    return Response("openssh-key\n", mimetype="text/plain")


@imds.route("/latest/meta-data/public-keys/0/openssh-key")
def public_key_0_key():
    _log_imds_hit("public-keys/0/openssh-key")
    return Response(PUBLIC_KEY_BODY + "\n", mimetype="text/plain")


@imds.route("/latest/meta-data/iam/")
@imds.route("/latest/meta-data/iam")
def iam_listing():
    _log_imds_hit("iam/")
    return Response("info\nsecurity-credentials/\n", mimetype="text/plain")


@imds.route("/latest/meta-data/iam/info")
def iam_info():
    _log_imds_hit("iam/info")
    return jsonify({
        "Code": "Success",
        "LastUpdated": config.CREDENTIALS_LAST_UPDATED,
        "InstanceProfileArn": f"arn:aws:iam::{config.ACCOUNT_ID}:instance-profile/{config.INSTANCE_PROFILE_NAME}",
        "InstanceProfileId": config.INSTANCE_PROFILE_ID,
    })


@imds.route("/latest/meta-data/iam/security-credentials/")
@imds.route("/latest/meta-data/iam/security-credentials")
def list_roles():
    _log_imds_hit("iam/security-credentials/  <-- role enumeration")
    return Response(config.ROLE_NAME + "\n", mimetype="text/plain")


@imds.route("/latest/meta-data/iam/security-credentials/<role>")
def get_creds(role):
    _log_imds_hit(f"iam/security-credentials/{role}  <-- CREDENTIAL EXTRACTION")
    if role != config.ROLE_NAME:
        return Response("Not Found", status=404)
    return jsonify(config.FAKE_CREDENTIALS)


@imds.route("/latest/meta-data/<path:subpath>")
def meta_walk(subpath):
    """Generic walker for everything else in META_DATA_TREE."""
    _log_imds_hit(subpath)
    node = META_DATA_TREE
    for part in [p for p in subpath.split("/") if p]:
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return Response("Not Found", status=404)
    return _render_node(node)


# ------------------------------------------------------------------------
# dynamic/ — instance identity document (the rest is left unimplemented,
# same as a real instance would still 404 on anything we haven't built)
# ------------------------------------------------------------------------
@imds.route("/latest/dynamic/")
@imds.route("/latest/dynamic")
def dynamic_root():
    _log_imds_hit("dynamic/")
    return Response("instance-identity/\n", mimetype="text/plain")


@imds.route("/latest/dynamic/instance-identity/")
@imds.route("/latest/dynamic/instance-identity")
def dynamic_identity_root():
    _log_imds_hit("dynamic/instance-identity/")
    return Response("document\npkcs7\nrsa2048\nsignature\n", mimetype="text/plain")


@imds.route("/latest/dynamic/instance-identity/document")
def identity_document():
    _log_imds_hit("dynamic/instance-identity/document")
    return jsonify(config.INSTANCE_IDENTITY_DOCUMENT)


# ------------------------------------------------------------------------
# api/token — IMDSv2 token endpoint. It exists and mints a real-looking
# token, but nothing else in this lab actually requires it — a plain
# GET-based SSRF (IMDSv1-style) still works everywhere above.
# ------------------------------------------------------------------------
@imds.route("/latest/api/token", methods=["PUT"])
def imdsv2_token():
    ttl = request.headers.get("X-aws-ec2-metadata-token-ttl-seconds")
    if not ttl:
        _log_imds_hit("api/token (missing TTL header)")
        return Response(
            "Required Header Not Supplied: X-aws-ec2-metadata-token-ttl-seconds", status=400
        )
    token = "AQAEAFAKE" + secrets.token_urlsafe(64)
    _log_imds_hit("api/token (token minted — not enforced elsewhere in this lab)")
    return Response(token, mimetype="text/plain")


if __name__ == "__main__":
    imds.run(host="0.0.0.0", port=config.IMDS_PORT, debug=False)