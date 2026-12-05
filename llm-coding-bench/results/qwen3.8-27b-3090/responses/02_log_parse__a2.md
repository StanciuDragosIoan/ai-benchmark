```python
import re
from datetime import datetime
from typing import Iterable, Optional

LOG_PATTERN = re.compile(
    r'^(\S+) '
    r'(\S+) '
    r'(\S+) '
    r'\[([^\]]+)\] '
    r'"((?:[^"\\]|\\.)*)" '
    r'(\d{3}) '
    r'(\d+|-) '
    r'"((?:[^"\\]|\\.)*)" '
    r'"((?:[^"\\]|\\.)*)"'
    r'\n?$'
)


def _unescape(s: str) -> str:
    result = []
    i = 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s):
            if s[i + 1] == '"':
                result.append('"')
                i += 2
            elif s[i + 1] == '\\':
                result.append('\\')
                i += 2
            else:
                result.append(s[i])
                i += 1
        else:
            result.append(s[i])
            i += 1
    return ''.join(result)


def parse_line(line: str) -> Optional[dict]:
    if line.endswith('\n'):
        line = line[:-1]

    m = LOG_PATTERN.match(line)
    if m is None:
        return None

    ip = m.group(1)
    # group(2) is identity, ignored
    user_raw = m.group(3)
    timestamp_raw = m.group(4)
    request_raw = m.group(5)
    status_raw = m.group(6)
    size_raw = m.group(7)
    referrer_raw = m.group(8)
    user_agent_raw = m.group(9)

    # Parse timestamp
    try:
        time = datetime.strptime(timestamp_raw, '%d/%b/%Y:%H:%M:%S %z')
    except ValueError:
        return None

    # Parse request
    request = _unescape(request_raw)
    parts = request.split(' ')
    if len(parts) == 3:
        method, path, protocol = parts
    else:
        method = path = protocol = None

    # Parse user
    user = None if user_raw == '-' else user_raw

    # Parse status
    status = int(status_raw)

    # Parse size
    size = 0 if size_raw == '-' else int(size_raw)

    # Parse referrer
    referrer = _unescape(referrer_raw)
    referrer = None if referrer == '-' else referrer

    # Parse user agent
    user_agent = _unescape(user_agent_raw)
    user_agent = None if user_agent == '-' else user_agent

    return {
        'ip': ip,
        'user': user,
        'time': time,
        'method': method,
        'path': path,
        'protocol': protocol,
        'status': status,
        'size': size,
        'referrer': referrer,
        'user_agent': user_agent,
    }


def summarize(lines: Iterable[str]) -> dict:
    total = 0
    invalid = 0
    status_counts: dict[int, int] = {}
    bytes_total = 0
    path_counts: dict[str, int] = {}

    for line in lines:
        result = parse_line(line)
        if result is None:
            invalid += 1
        else:
            total += 1
            s = result['status']
            status_counts[s] = status_counts.get(s, 0) + 1
            bytes_total += result['size']
            if result['path'] is not None:
                p = result['path']
                path_counts[p] = path_counts.get(p, 0) + 1

    top_paths = sorted(path_counts.items(), key=lambda x: (-x[1], x[0]))[:3]

    return {
        'total': total,
        'invalid': invalid,
        'status_counts': status_counts,
        'bytes': bytes_total,
        'top_paths': top_paths,
    }
```