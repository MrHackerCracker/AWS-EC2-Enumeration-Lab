"""CloudWatch Logs operations."""

from aws_lab.aws.permissions import allow_logs
from aws_lab.config import ACCOUNT, REGION
from aws_lab.data.logs import LOG_GROUPS
from aws_lab.errors import AwsError


# ----------------------------------------------------------------- cloudwatch logs
def logs_describe_groups(i, a, p):
    # DescribeLogGroups acts on resource "*" in real AWS: if you can call it at
    # all, you see every group in the account/region. Denials to read specific
    # groups happen later, at DescribeLogStreams/GetLogEvents/FilterLogEvents.
    allow_logs(i, "logs:DescribeLogGroups", "DescribeLogGroups")
    prefix = a.get("log-group-name-prefix", "")
    groups = []
    for name, lg in LOG_GROUPS.items():
        if prefix and not name.startswith(prefix):
            continue
        groups.append({
            "logGroupName": name,
            "creationTime": lg["creationTime"],
            "retentionInDays": lg["retentionInDays"],
            "metricFilterCount": 0,
            "arn": lg["arn"],
            "storedBytes": lg["storedBytes"],
        })
    return {"logGroups": groups}


def logs_describe_streams(i, a, p):
    lg_name = a.get("log-group-name")
    if not lg_name:
        raise AwsError("Usage", "aws: error: the following arguments are required: --log-group-name")
    allow_logs(i, "logs:DescribeLogStreams", "DescribeLogStreams", log_group=lg_name)
    lg = LOG_GROUPS.get(lg_name)
    if not lg:
        raise AwsError("ResourceNotFoundException", "The specified log group does not exist.", "DescribeLogStreams")
    prefix = a.get("log-stream-name-prefix", "")
    streams = []
    for sname, st in lg["streams"].items():
        if prefix and not sname.startswith(prefix):
            continue
        streams.append({
            "logStreamName": sname,
            "creationTime": st["creationTime"],
            "firstEventTimestamp": st["firstEventTimestamp"],
            "lastEventTimestamp": st["lastEventTimestamp"],
            "lastIngestionTime": st["lastEventTimestamp"] + 500,
            # (uploadSequenceToken removed - AWS deprecated it from this output)
            "arn": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:{lg_name}:log-stream:{sname}",
            "storedBytes": 0,  # AWS always reports 0 here now (deprecated field)
        })
    return {"logStreams": streams}


def logs_get_events(i, a, p):
    lg_name = a.get("log-group-name")
    st_name = a.get("log-stream-name")
    if not lg_name or not st_name:
        raise AwsError("Usage", "aws: error: the following arguments are required: --log-group-name, --log-stream-name")
    allow_logs(i, "logs:GetLogEvents", "GetLogEvents", log_group=lg_name)
    lg = LOG_GROUPS.get(lg_name)
    if not lg:
        raise AwsError("ResourceNotFoundException", "The specified log group does not exist.", "GetLogEvents")
    st = lg["streams"].get(st_name)
    if not st:
        raise AwsError("ResourceNotFoundException", "The specified log stream does not exist.", "GetLogEvents")
    events = [
        {"timestamp": ev["timestamp"], "message": ev["message"], "ingestionTime": ev["timestamp"] + 500}
        for ev in st["events"]
    ]
    return {
        "events": events,
        "nextForwardToken": "f/38500000000000000000000000000000000000000000000000000001/s",
        "nextBackwardToken": "b/38500000000000000000000000000000000000000000000000000000/s",
    }


def logs_filter_events(i, a, p):
    lg_name = a.get("log-group-name")
    if not lg_name:
        raise AwsError("Usage", "aws: error: the following arguments are required: --log-group-name")
    allow_logs(i, "logs:FilterLogEvents", "FilterLogEvents", log_group=lg_name)
    lg = LOG_GROUPS.get(lg_name)
    if not lg:
        raise AwsError("ResourceNotFoundException", "The specified log group does not exist.", "FilterLogEvents")
    st_filter = a.get("log-stream-names")
    pat = a.get("filter-pattern", "")
    start_ms = int(a["start-time"]) if a.get("start-time") else None
    end_ms = int(a["end-time"]) if a.get("end-time") else None
    try:
        limit = int(a["limit"]) if a.get("limit") else None
    except ValueError:
        limit = None
    matched = []
    searched = []
    for idx, (sname, st) in enumerate(lg["streams"].items(), 1):
        if st_filter and sname != st_filter:
            continue
        searched.append({"logStreamName": sname, "searchedCompletely": True})
        for eidx, ev in enumerate(st["events"], 1):
            if start_ms is not None and ev["timestamp"] < start_ms:
                continue
            if end_ms is not None and ev["timestamp"] >= end_ms:
                continue
            if pat and pat.lower() not in ev["message"].lower():
                continue
            matched.append({
                "logStreamName": sname,
                "timestamp": ev["timestamp"],
                "message": ev["message"],
                "ingestionTime": ev["timestamp"] + 500,
                "eventId": f"3850000000000000000000000000000000000000000000000000{idx}{eidx}",
            })
    if limit is not None:
        matched = matched[:limit]
    return {"events": matched, "searchedLogStreams": searched}
