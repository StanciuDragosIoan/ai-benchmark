```python
from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime


def parse_line(line: str) -> dict | None:
    if line.endswith('\n'):
        line = line[:-1]

    n = len(line)
    pos = 0

    def read_token() -> str:
        nonlocal pos
        start = pos
        while pos < n and line[pos] != ' ':
            pos += 1
        return line[start:pos]

    def skip_space() -> bool:
        nonlocal pos
        if pos < n and line[pos] == ' ':
            pos += 1
            return True
        return False

    def read_quoted() -> str | None:
        nonlocal pos
        if pos >= n or line[pos] != '"':
            return None
        pos += 1
        result: list[str] = []
        while pos < n:
            c = line[pos]
            if c == '\\' and pos + 1 < n:
                nxt = line[pos + 1]
                if nxt == '"':
                    result.append('"')
                    pos += 2
                elif nxt == '\\':
                    result.append('\\')
                    pos += 2
                else:
                    result.append(c)
                    result.append(nxt)
                    pos += 2
            elif c == '"':
                pos += 1
                return ''.join(result)
            else:
                result.append(c)
                pos += 1
        return None

    # 1. ip
    ip = read_token()
    if not ip:
        return None

    # 2. identity (must be '-')
    if not skip_space():
        return None
    identity = read_token()
    if identity != '-':
        return None

    # 3. user
    if not skip_space():
        return None
    user_raw = read_token()
    if not user_raw:
        return None
    user = None if user_raw == '-' else user_raw

    # 4. [timestamp]
    if not skip_space():
        return None
    if pos >= n or line[pos] != '[':
        return None
    pos += 1
    ts_start = pos
    while pos < n and line[pos] != ']':
        pos += 1
    if pos >= n:
        return None
    timestamp_str = line[ts_start:pos]
    pos += 1  # skip ']'

    # 5. "request"
    if not skip_space():
        return None
    request_raw = read_quoted()
    if request_raw is None:
        return None

    # 6. status (3 digits)
    if not skip_space():
        return None
    status_str = read_token()
    if len(status_str) != 3 or not status_str.isdigit():
        return None
    status = int(status_str)

    # 7. size (digits or '-')
    if not skip_space():
        return None
    size_str = read_token()
    if size_str == '-':
        size = 0
    elif size_str.isdigit():
        size = int(size_str)
    else:
        return None

    # 8. "referrer"
    if not skip_space():
        return None
    referrer_raw = read_quoted()
    if referrer_raw is None:
        return None
    referrer = None if referrer_raw == '-' else referrer_raw

    # 9. "user agent"
    if not skip_space():
        return None
    user_agent_raw = read_quoted()
    if user_agent_raw is None:
        return None
    user_agent = None if user_agent_raw == '-' else user_agent_raw

    # Ensure nothing remains
    if pos != n:
        return None

    # Parse timestamp
    try:
        time = datetime.strptime(timestamp_str, '%d/%b/%Y:%H:%M:%S %z')
    except ValueError:
        return None

    # Parse request into method/path/protocol
    parts = request_raw.split(' ')
    if len(parts) == 3 and all(parts):
        method, path, protocol = parts
    else:
        method = path = protocol = None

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
            p = result['path']
            if p is not None:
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