"""aws_simulation_lab_1.py - a self-contained AWS + Linux-shell SIMULATION for lab practice.
Nothing here touches real AWS or the real network. All identities, keys,
VPCs, instances, and vulnerabilities are fabricated and live only in memory.

v2 changes vs v1 (made for accuracy/realism):
  - EC2 "describe-*" denials now return the real UnauthorizedOperation error,
    not a fabricated AccessDeniedException.
  - CloudWatch Logs denials now match AWS's real wording, ending in
    "...because no identity-based policy allows the <action> action".
  - sts:GetCallerIdentity no longer requires an IAM allow - in real AWS this
    call always succeeds with a valid signature, it needs no policy.
  - logs describe-log-groups now lists every group regardless of role (the
    deny happens on read of an individual group, as in real AWS), and the
    deprecated uploadSequenceToken field was removed from stream output.
  - filter-log-events now supports --start-time/--end-time/--limit.
  - Fixed a timeline bug: a leaked key can't fail with InvalidClientTokenId
    right after its secret was configured (that error means the key ID
    itself doesn't exist, not a bad secret).
  - Added a real CloudTrail-via-CloudWatch-Logs stage: a
    /aws/cloudtrail/management-events log group (only readable once you've
    assumed NetworkAuditRole) showing who created that role and who has
    used it before - a believable trail for the audit role to find.

Run:  python3 aws_simulation_lab_1.py"""
