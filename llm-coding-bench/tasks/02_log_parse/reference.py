import re
from collections import Counter
from datetime import datetime

_Q = r'"((?:[^"\\]|\\.)*)"'
_RE = re.compile(
    r"(\S+) (\S+) (\S+) \[([^\]]*)\] " + _Q + r" (\d{3}) (\d+|-) " + _Q + " " + _Q
)


def _unescape(s):
    return re.sub(r"\\(.)", r"\1", s)


def parse_line(line):
    if line.endswith("\n"):
        line = line[:-1]
    m = _RE.fullmatch(line)
    if not m:
        return None
    ip, _ident, user, ts, req, status, size, ref, ua = m.groups()
    try:
        t = datetime.strptime(ts, "%d/%b/%Y:%H:%M:%S %z")
    except ValueError:
        return None
    req = _unescape(req)
    parts = req.split(" ")
    if len(parts) == 3 and all(parts):
        method, path, protocol = parts
    else:
        method = path = protocol = None
    ref = _unescape(ref)
    ua = _unescape(ua)
    return {
        "ip": ip,
        "user": None if user == "-" else user,
        "time": t,
        "method": method,
        "path": path,
        "protocol": protocol,
        "status": int(status),
        "size": 0 if size == "-" else int(size),
        "referrer": None if ref == "-" else ref,
        "user_agent": None if ua == "-" else ua,
    }


def summarize(lines):
    total = invalid = nbytes = 0
    statuses = Counter()
    paths = Counter()
    for line in lines:
        rec = parse_line(line)
        if rec is None:
            invalid += 1
            continue
        total += 1
        statuses[rec["status"]] += 1
        nbytes += rec["size"]
        if rec["path"] is not None:
            paths[rec["path"]] += 1
    top = sorted(paths.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return {"total": total, "invalid": invalid, "status_counts": dict(statuses),
            "bytes": nbytes, "top_paths": top}
