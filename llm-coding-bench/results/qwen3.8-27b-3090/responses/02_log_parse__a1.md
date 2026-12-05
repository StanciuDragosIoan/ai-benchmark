```python
from __future__ import annotations

from datetime import datetime
from typing import Iterable


def _parse_quoted(line: str, pos: int) -> tuple[str | None, int]:
    """Parse a quoted field starting at pos (which points to the opening quote).
    Returns (unescaped_string, new_pos) or (None, pos) on failure."""
    n = len(line)
    parts: list[str] = []
    while pos < n:
        c = line[pos]
        if c == '\\' and pos + 1 < n:
            nxt = line[pos + 1]
            if nxt == '"':
                parts.append('"')
                pos += 2
            elif nxt == '\\':
                parts.append('\\')
                pos += 2
            else:
                parts.append(c)
                parts.append(nxt)
                pos += 2
        elif c == '"':
            pos += 1
            return ''.join(parts), pos
        else:
            parts.append(c)
            pos += 1
    return None, pos


def parse_line(line: str) -> dict | None:
    if line.endswith('\n'):
        line = line[:-1]

    n = len(line)
    pos = 0

    # IP
    sp = line.find(' ', pos)
    if sp == -1 or sp == 0:
        return None
    ip = line[pos:sp]
    pos = sp + 1

    # identity (ignored)
    sp = line.find(' ', pos)
    if sp == -1 or sp == pos:
        return None
    pos = sp + 1

    # user
    sp = line.find(' ', pos)
    if sp == -1 or sp == pos:
        return None
    user = line[pos:sp]
    pos = sp + 1

    # [timestamp]
    if pos >= n or line[pos] != '[':
        return None
    bracket_end = line.find(']', pos)
    if bracket_end == -1:
        return None
    timestamp_str = line[pos + 1:bracket_end]
    pos = bracket_end + 1

    if pos >= n or line[pos] != ' ':
        return None
    pos += 1

    # "request"
    if pos >= n or line[pos] != '"':
        return None
    pos += 1
    request, pos = _parse_quoted(line, pos)
    if request is None:
        return None

    if pos >= n or line[pos] != ' ':
        return None
    pos += 1

    # status (3 digits)
    sp = line.find(' ', pos)
    if sp == -1 or sp == pos:
        return None
    status_str = line[pos:sp]
    if len(status_str) != 3 or not status_str.isdigit():
        return None
    status = int(status_str)
    pos = sp + 1

    # size (digits or -)
    sp = line.find(' ', pos)
    if sp == -1 or sp == pos:
        return None
    size_str = line[pos:sp]
    if size_str == '-':
        size = 0
    elif size_str.isdigit():
        size = int(size_str)
    else:
        return None
    pos = sp + 1

    # "referrer"
    if pos >= n or line[pos] != '"':
        return None
    pos += 1
    referrer, pos = _parse_quoted(line, pos)
    if referrer is None:
        return None

    if pos >= n or line[pos] != ' ':
        return None
    pos += 1

    # "user agent"
    if pos >= n or line[pos] != '"':
        return None
    pos += 1
    user_agent, pos = _parse_quoted(line, pos)
    if user_agent is None:
        return None

    # must be at end of line
    if pos != n:
        return None

    # Parse timestamp
    try:
        time = datetime.strptime(timestamp_str, '%d/%b/%Y:%H:%M:%S %z')
    except ValueError:
        return None

    # Parse request into method/path/protocol
    method = path = protocol = None
    parts = request.split(' ')
    if len(parts) == 3:
        method, path, protocol = parts

    # Normalize "-" to None
    if user == '-':
        user = None
    if referrer == '-':
        referrer = None
    if user_agent == '-':
        user_agent = None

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