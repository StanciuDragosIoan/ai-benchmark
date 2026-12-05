from datetime import datetime, timedelta, timezone

from solution import parse_line, summarize

L1 = '127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /apache_pb.gif HTTP/1.0" 200 2326 "http://www.example.com/start.html" "Mozilla/4.08 [en] (Win98; I ;Nav)"'


def test_basic():
    r = parse_line(L1)
    assert r == {
        "ip": "127.0.0.1",
        "user": "frank",
        "time": datetime(2000, 10, 10, 13, 55, 36, tzinfo=timezone(timedelta(hours=-7))),
        "method": "GET",
        "path": "/apache_pb.gif",
        "protocol": "HTTP/1.0",
        "status": 200,
        "size": 2326,
        "referrer": "http://www.example.com/start.html",
        "user_agent": "Mozilla/4.08 [en] (Win98; I ;Nav)",
    }
    assert r["time"].utcoffset() == timedelta(hours=-7)


def test_trailing_newline():
    assert parse_line(L1 + "\n")["status"] == 200


def test_dashes_and_ipv6():
    r = parse_line('2001:db8::1 - - [01/Jan/2024:00:00:00 +0000] "POST /api HTTP/2" 404 - "-" "-"')
    assert r["ip"] == "2001:db8::1"
    assert r["user"] is None
    assert r["size"] == 0
    assert r["referrer"] is None and r["user_agent"] is None
    assert (r["method"], r["path"], r["protocol"]) == ("POST", "/api", "HTTP/2")


def test_malformed_request_still_parses():
    r = parse_line('10.0.0.1 - - [01/Jan/2024:00:00:00 +0000] "-" 400 0 "-" "curl/8"')
    assert r is not None
    assert (r["method"], r["path"], r["protocol"]) == (None, None, None)
    r = parse_line('10.0.0.1 - - [01/Jan/2024:00:00:00 +0000] "\\x16\\x03\\x01junk" 400 0 "-" "-"')
    assert r is not None and r["method"] is None
    r = parse_line('10.0.0.1 - - [01/Jan/2024:00:00:00 +0000] "GET /a b HTTP/1.1" 400 0 "-" "-"')
    assert r is not None and r["path"] is None


def test_escaped_quotes():
    r = parse_line('10.0.0.1 - - [01/Jan/2024:00:00:00 +0000] "GET /q?x=\\"y\\" HTTP/1.1" 200 5 "-" "Bot \\"quoted\\" back\\\\slash"')
    assert r["path"] == '/q?x="y"'
    assert r["user_agent"] == 'Bot "quoted" back\\slash'


def test_invalid_lines():
    bad = [
        "",
        "garbage",
        L1.replace(" 200 ", " 20 "),
        L1.replace("[10/Oct/2000:13:55:36 -0700]", "[10/Foo/2000:13:55:36 -0700]"),
        L1.replace("[10/Oct/2000:13:55:36 -0700]", "[32/Oct/2000:13:55:36 -0700]"),
        L1 + " extra",
        L1.replace('"Mozilla', 'Mozilla'),
        L1.replace(" 2326 ", " 2x26 "),
    ]
    for line in bad:
        assert parse_line(line) is None, line


def test_summarize():
    lines = [
        L1,
        '10.0.0.2 - - [01/Jan/2024:00:00:00 +0000] "GET /b HTTP/1.1" 200 10 "-" "-"',
        '10.0.0.3 - - [01/Jan/2024:00:00:01 +0000] "GET /b HTTP/1.1" 404 - "-" "-"',
        '10.0.0.4 - - [01/Jan/2024:00:00:02 +0000] "GET /a HTTP/1.1" 200 4 "-" "-"',
        '10.0.0.4 - - [01/Jan/2024:00:00:02 +0000] "GET /a HTTP/1.1" 500 1 "-" "-"',
        '10.0.0.4 - - [01/Jan/2024:00:00:02 +0000] "GET /c HTTP/1.1" 200 1 "-" "-"',
        '10.0.0.5 - - [01/Jan/2024:00:00:03 +0000] "-" 400 0 "-" "-"',
        "not a log line",
    ]
    s = summarize(iter(lines))
    assert s["total"] == 7
    assert s["invalid"] == 1
    assert s["status_counts"] == {200: 4, 404: 1, 500: 1, 400: 1}
    assert s["bytes"] == 2326 + 10 + 4 + 1 + 1
    assert [tuple(x) for x in s["top_paths"]] == [("/a", 2), ("/b", 2), ("/apache_pb.gif", 1)]


def test_summarize_empty():
    s = summarize([])
    assert s["total"] == 0 and s["invalid"] == 0 and s["bytes"] == 0
    assert s["status_counts"] == {} and list(s["top_paths"]) == []
