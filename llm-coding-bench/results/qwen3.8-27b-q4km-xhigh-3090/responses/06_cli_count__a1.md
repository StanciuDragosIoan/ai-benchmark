```python
import argparse
import io
import sys

_WHITESPACE = b" \t\n\r\x0b\x0c"
_CHUNK_SIZE = 1 << 16


def _count_stream(stream):
    lines = 0
    words = 0
    size = 0
    carry = False
    whitespace = _WHITESPACE

    while True:
        chunk = stream.read(_CHUNK_SIZE)
        if not chunk:
            break

        size += len(chunk)
        lines += chunk.count(b"\n")

        parts = chunk.split()
        starts_ws = chunk[0] in whitespace
        ends_ws = chunk[-1] in whitespace

        if carry and starts_ws:
            words += 1

        if ends_ws:
            words += len(parts)
            carry = False
        else:
            words += max(0, len(parts) - 1)
            carry = True

    if carry:
        words += 1

    return lines, words, size


def _stdin_stream():
    stdin = sys.stdin
    buffer = getattr(stdin, "buffer", None)
    if buffer is not None:
        return buffer

    try:
        sample = stdin.read(0)
    except Exception:
        sample = None

    if isinstance(sample, bytes):
        return stdin

    data = stdin.read()
    if isinstance(data, bytes):
        return io.BytesIO(data)

    return io.BytesIO(data.encode("utf-8", "surrogateescape"))


def _error_message(exc):
    if exc.strerror:
        return exc.strerror
    if isinstance(exc, FileNotFoundError):
        return "No such file or directory"
    return str(exc)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="count",
        description="Count lines, words, and bytes in files.",
    )
    parser.add_argument("-l", "--lines", action="store_true", help="print line counts")
    parser.add_argument("-w", "--words", action="store_true", help="print word counts")
    parser.add_argument("-c", "--bytes", action="store_true", help="print byte counts")
    parser.add_argument(
        "--total",
        choices=("auto", "always", "never"),
        default="auto",
        help="when to print a total line",
    )
    parser.add_argument("files", nargs="*", help="files to count")
    args = parser.parse_args(argv)

    selected = [args.lines, args.words, args.bytes]
    if not any(selected):
        selected = [True, True, True]

    files = args.files
    totals = [0, 0, 0]
    had_error = False

    def emit(counts, name):
        parts = [str(counts[i]) for i in range(3) if selected[i]]
        if name is not None:
            parts.append(name)
        print(" ".join(parts), file=sys.stdout)

    def add(counts):
        for i in range(3):
            if selected[i]:
                totals[i] += counts[i]

    if not files:
        try:
            counts = _count_stream(_stdin_stream())
            emit(counts, None)
            add(counts)
        except OSError as exc:
            print(f"count: -: {_error_message(exc)}", file=sys.stderr)
            had_error = True
    else:
        for name in files:
            if name == "-":
                try:
                    counts = _count_stream(_stdin_stream())
                    emit(counts, "-")
                    add(counts)
                except OSError as exc:
                    print(f"count: -: {_error_message(exc)}", file=sys.stderr)
                    had_error = True
            else:
                try:
                    with open(name, "rb") as stream:
                        counts = _count_stream(stream)
                    emit(counts, name)
                    add(counts)
                except OSError as exc:
                    print(f"count: {name}: {_error_message(exc)}", file=sys.stderr)
                    had_error = True

    if args.total == "always" or (args.total == "auto" and len(files) > 1):
        parts = [str(totals[i]) for i in range(3) if selected[i]]
        parts.append("total")
        print(" ".join(parts), file=sys.stdout)

    return 1 if had_error else 0


if __name__ == "__main__":
    sys.exit(main())
```