Write a Python module that will be saved as `solution.py`.

It parses web server access log lines in the "combined" format, for example:

```
127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /apache_pb.gif HTTP/1.0" 200 2326 "http://www.example.com/start.html" "Mozilla/4.08 [en] (Win98; I ;Nav)"
```

Fields, separated by single spaces: client address (IPv4 or IPv6, no spaces), identity (ignored, always present), user, `[timestamp]`, `"request"`, status (3 digits), size (digits or `-`), `"referrer"`, `"user agent"`.

1. `parse_line(line: str) -> dict | None`. Return `None` if the line does not match the format. A single trailing `\n` is allowed. Otherwise return a dict with exactly these keys:
   - `ip`: str
   - `user`: str, or `None` if the field is `-`
   - `time`: timezone-aware `datetime.datetime` (format `%d/%b/%Y:%H:%M:%S %z`; if it does not parse, return `None` for the whole line)
   - `method`, `path`, `protocol`: str. The request is `METHOD PATH PROTOCOL` separated by single spaces. If the request does not have exactly these three space-separated parts (for example `"-"` or junk), all three are `None`, but the line still parses.
   - `status`: int
   - `size`: int (`0` if the field is `-`)
   - `referrer`: str, or `None` if it is `-`
   - `user_agent`: str, or `None` if it is `-`

   The quoted fields (request, referrer, user agent) may contain escaped characters: `\"` stands for `"` and `\\` stands for `\`. Return them unescaped. An unescaped `"` ends the field.

2. `summarize(lines: Iterable[str]) -> dict` returns:
   - `total`: number of lines that parsed
   - `invalid`: number of lines that did not parse
   - `status_counts`: dict mapping int status to count
   - `bytes`: sum of `size` over parsed lines
   - `top_paths`: list of up to 3 `(path, count)` tuples over parsed lines whose path is not `None`, sorted by count descending, then by path ascending
