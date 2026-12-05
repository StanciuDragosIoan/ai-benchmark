Let me carefully analyze the requirements for this Python module.

**Combined log format:**
```
client - user [timestamp] "request" status size "referrer" "user agent"
```

Fields separated by single spaces:
1. client address (IPv4 or IPv6, no spaces)
2. identity (always `-`, ignored)
3. user (or `-`)
4. `[timestamp]`
5. `"request"`
6. status (3 digits)
7. size (digits or `-`)
8. `"referrer"`
9. `"user agent"`

**`parse_line(line: str) -> dict | None`:**
- Strip single trailing `\n`
- Return `None` if line doesn't match format
- Return dict with keys: `ip`, `user`, `time`, `method`, `path`, `protocol`, `status`, `size`, `referrer`, `user_agent`

**Quoted fields:** May contain `\"` for `"` and `\\` for `\`. An unescaped `"` ends the field.

**Request field:** `METHOD PATH PROTOCOL` separated by single spaces. If not exactly 3 parts, all three are `None`.

**`summarize(lines: Iterable[str]) -> dict`:**
- `total`: number of lines that parsed
- `invalid`: number of lines that did not parse
- `status_counts`: dict mapping int status to count
- `bytes`: sum of size over parsed lines
- `top_paths`: list of up to 3 `(path, count)` tuples, sorted by count desc, then path asc

Let me think about the parsing approach:

Since quoted fields can contain escaped characters and spaces, I can't simply split by spaces. I need to parse this more carefully.

Let me think about the structure:
- `ip` - no spaces, no quotes
- `identity` - always `-`
- `user` - could be `-` or a username (no spaces? Let me re-read... "user" - I'll assume no spaces since it's separated by single spaces)
- `[timestamp]` - in brackets
- `"request"` - quoted
- `status` - 3 digits
- `size` - digits or `-`
- `"referrer"` - quoted
- `"user agent"` - quoted

Wait, the user field - can it contain spaces? The problem says "Fields, separated by single spaces". So I think user is a single token (no spaces). Let me re-read...

"client address (IPv4 or IPv6, no spaces), identity (ignored, always present), user, `[timestamp]`, `"request"`, status (3 digits), size (digits or `-`), `"referrer"`, `"user agent"`"

So the fields are separated by single spaces. The user field is just a single token. The identity is always `-`.

Let me write a parser that handles this:

1. Strip trailing `\n` (single one)
2. Parse `ip` - first token
3. Parse `identity` - second token (should be `-`)
4. Parse `user` - third token
5. Parse `[timestamp]` - starts with `[`, ends with `]`
6. Parse `"request"` - quoted string with escapes
7. Parse `status` - 3 digits
8. Parse `size` - digits or `-`
9. Parse `"referrer"` - quoted string with escapes
10. Parse `"user agent"` - quoted string with escapes

Let me write a character-by-character parser or use a regex approach.

Actually, let me think about this more carefully. The format is:
```
ip - user [timestamp] "request" status size "referrer" "user agent"
```

I'll parse it step by step:

1. Strip trailing `\n`
2. Parse ip: read until space
3. Expect space, then `-` (identity)
4. Expect space, then user (read until space)
5. Expect space, then `[` ... `]` (timestamp)
6. Expect space, then `"` ... `"` (request, with escapes)
7. Expect space, then 3 digits (status)
8. Expect space, then digits or `-` (size)
9. Expect space, then `"` ... `"` (referrer, with escapes)
10. Expect space, then `"` ... `"` (user agent, with escapes)

Let me write this as a sequential parser:

```python
def parse_line(line: str) -> dict | None:
    if line.endswith('\n'):
        line = line[:-1]
    
    pos = 0
    n = len(line)
    
    def read_token():
        nonlocal pos
        start = pos
        while pos < n and line[pos] != ' ':
            pos += 1
        return line[start:pos]
    
    def skip_space():
        nonlocal pos
        if pos < n and line[pos] == ' ':
            pos += 1
        else:
            return False
        return True
    
    def read_quoted():
        nonlocal pos
        if pos >= n or line[pos] != '"':
            return None
        pos += 1  # skip opening quote
        result = []
        while pos < n:
            c = line[pos]
            if c == '\\' and pos + 1 < n:
                next_c = line[pos + 1]
                if next_c == '"':
                    result.append('"')
                    pos += 2
                elif next_c == '\\':
                    result.append('\\')
                    pos += 2
                else:
                    # Unknown escape - treat as literal? Or return None?
                    # I'll treat it as the literal character
                    result.append(c)
                    result.append(next_c)
                    pos += 2
            elif c == '"':
                pos += 1  # skip closing quote
                return ''.join(result)
            else:
                result.append(c)
                pos += 1
        return None  # unterminated quote
    
    # Parse ip
    ip = read_token()
    if not ip:
        return None
    
    # Parse identity (should be -)
    if not skip_space():
        return None
    identity = read_token()
    if identity != '-':
        return None
    
    # Parse user
    if not skip_space():
        return None
    user_raw = read_token()
    if not user_raw:
        return None
    user = None if user_raw == '-' else user_raw
    
    # Parse timestamp
    if not skip_space():
        return None
    if pos >= n or line[pos] != '[':
        return None
    pos += 1  # skip [
    ts_start = pos
    while pos < n and line[pos] != ']':
        pos += 1
    if pos >= n:
        return None
    timestamp_str = line[ts_start:pos]
    pos += 1  # skip ]
    
    # Parse request (quoted)
    if not skip_space():
        return None
    request_raw = read_quoted()
    if request_raw is None:
        return None
    
    # Parse status
    if not skip_space():
        return None
    status_str = read_token()
    if len(status_str) != 3 or not status_str.isdigit():
        return None
    status = int(status_str)
    
    # Parse size
    if not skip_space():
        return None
    size_str = read_token()
    if size_str == '-':
        size = 0
    elif size_str.isdigit():
        size = int(size_str)
    else:
        return None
    
    # Parse referrer (quoted)
    if not skip_space():
        return None
    referrer_raw = read_quoted()
    if referrer_raw is None:
        return None
    referrer = None if referrer_raw == '-' else referrer_raw
    
    # Parse user agent (quoted)
    if not skip_space():
        return None
    user_agent_raw = read_quoted()
    if user_agent_raw is None:
        return None
    user_agent = None if user_agent_raw == '-' else user_agent_raw
    
    # Make sure we've consumed the entire line
    if pos != n:
        return None
    
    # Parse timestamp
    from datetime import datetime
    try:
        time = datetime.strptime(timestamp_str, '%d/%b/%Y:%H:%M:%S %z')
    except ValueError:
        return None
    
    # Parse request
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
```

Wait, I need to be more careful about the request parsing. The spec says "The request is `METHOD PATH PROTOCOL` separated by single spaces. If the request does not have exactly these three space-separated parts (for example `"-"` or junk), all three are `None`."

So I should split by single space and check if there are exactly 3 non-empty parts. Let me use `split(' ')` which splits by single space.

Actually wait - what if there are multiple spaces? The spec says "separated by single spaces". So if there are double spaces, it would produce empty strings when splitting by single space. Let me just check `len(parts) == 3` and all parts are non-empty.

Let me also reconsider the `read_token` function. What if the ip contains characters that shouldn't be there? The spec says "IPv4 or IPv6, no spaces". I'll just read until space and not validate the IP format (the spec doesn't say to validate it).

Actually wait, let me re-read: "Return `None` if the line does not match the format." So I need to validate the format. But what constitutes "matching the format"? I think as long as the structural elements are there (ip is non-empty, identity is `-`, etc.), it's fine. I won't validate the IP address format itself.

Let me also think about edge cases:
- What if the line is empty? `read_token()` would return empty string, and we'd return None.
- What about the trailing newline? We strip one `\n`.

Let me also think about the `summarize` function:

```python
def summarize(lines: Iterable[str]) -> dict:
    total = 0
    invalid = 0
    status_counts = {}
    bytes_total = 0
    path_counts = {}
    
    for line in lines:
        result = parse_line(line)
        if result is None:
            invalid += 1
        else:
            total += 1
            status_counts[result['status']] = status_counts.get(result['status'], 0) + 1
            bytes_total += result['size']
            if result['path'] is not None:
                path_counts[result['path']] = path_counts.get(result['path'], 0) + 1
    
    # Top 3 paths: sorted by count desc, then path asc
    top_paths = sorted(path_counts.items(), key=lambda x: (-x[1], x[0]))[:3]
    
    return {
        'total': total,
        'invalid': invalid,
        'status_counts': status_counts,
        'bytes': bytes_total,
        'top_paths': top_paths,
    }
```

Wait, `top_paths` should be a list of tuples `(path, count)`. `sorted` returns a list of tuples, so that works.

Let me also double-check: the spec says "list of up to 3 `(path, count)` tuples over parsed lines whose path is not `None`, sorted by count descending, then by path ascending". Yes, that's what I have.

Let me also think about whether `read_token` should handle the case where we're at the end of the string. If `pos >= n`, it returns empty string. That's fine.

One more thing: the spec says "A single trailing `\n` is allowed." So I should only strip one `\n`, not multiple. My code does `if line.endswith('\n'): line = line[:-1]` which handles exactly one.

Wait, what about `\r\n`? The spec only mentions `\n`. I'll stick with just `\n`.

Let me also reconsider: what if the user field contains a space? The spec says fields are "separated by single spaces" and lists user as a field. I think user is a single token (no spaces). If it had spaces, it would need to be quoted, but the format doesn't show it as quoted. So I'll treat it as a single token.

Actually, let me re-read the format description more carefully:

"Fields, separated by single spaces: client address (IPv4 or IPv6, no spaces), identity (ignored, always present), user, `[timestamp]`, `"request"`, status (3 digits), size (digits or `-`), `"referrer"`, `"user agent"`."

So the fields are:
1. client address
2. identity
3. user
4. [timestamp]
5. "request"
6. status
7. size
8. "referrer"
9. "user agent"

And they're separated by single spaces. The quoted ones can contain spaces (and escaped characters). The unquoted ones (ip, identity, user, status, size) are single tokens.

This confirms my parsing approach.

Let me also think about whether I need to handle the case where `read_token` is called but we're at the end of the string. In that case, it returns empty string, and the subsequent checks will fail (e.g., status won't be 3 digits).

I think my solution is solid. Let me write the final version.

One more consideration: the `Iterable` type hint. I should import from `typing` or use the built-in. In Python 3.9+, `collections.abc.Iterable` works. Let me use `from typing import Iterable` or `from collections.abc import Iterable`.

Actually, for the type hint `dict | None`, I need Python 3.10+. Let me use that syntax as specified.

Let me finalize the code.