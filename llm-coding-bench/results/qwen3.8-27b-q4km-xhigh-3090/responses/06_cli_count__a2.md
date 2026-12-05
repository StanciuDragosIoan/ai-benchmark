```python
import argparse
import errno
import sys


def _to_bytes(data):
    if data is None:
        return b""
    if isinstance(data, bytes):
        return data
    if isinstance(data, bytearray):
        return bytes(data)
    if isinstance(data, str):
        return data.encode("utf-8", "surrogateescape")
    return bytes(data)


def _read_stdin():
    stdin = sys.stdin
    buffer = getattr(stdin, "buffer", None)
    if buffer is not None:
        return _to_bytes(buffer.read())
    return _to_bytes(stdin.read())


def _count(data):
    return data.count(b"\n"), len(data.split()), len(data)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="solution.py",
        description="Count lines, words, and bytes in files.",
    )
    parser.add_argument("-l", "--lines", action="store_true", help="count lines")
    parser.add_argument("-w", "--words", action="store_true", help="count words")
    parser.add_argument("-c", "--bytes", action="store_true", help="count bytes")
    parser.add_argument(
        "--total",
        choices=("auto", "always", "never"),
        default="auto",
        help="control printing of the total line",
    )
    parser.add_argument("files", nargs="*", help="input files; '-' means stdin")
    args = parser.parse_args(argv)

    if not (args.lines or args.words or args.bytes):
        selected = (True, True, True)
    else:
        selected = (args.lines, args.words, args.bytes)

    total = [0, 0, 0]
    status = 0

    def format_counts(counts):
        return " ".join(str(counts[i]) for i in range(3) if selected[i])

    def output(counts, name):
        base = format_counts(counts)
        if name is None:
            print(base, file=sys.stdout)
        else:
            print(f"{base} {name}", file=sys.stdout)

    def report_error(name, exc):
        nonlocal status
        status = 1
        if isinstance(exc, FileNotFoundError) or exc.errno == errno.ENOENT:
            message = "No such file or directory"
        else:
            message = exc.strerror or str(exc)
        print(f"count: {name}: {message}", file=sys.stderr)

    def process(name):
        try:
            if name == "-":
                data = _read_stdin()
            else:
                with open(name, "rb") as handle:
                    data = handle.read()
        except OSError as exc:
            report_error(name, exc)
            return

        counts = _count(data)
        for i in range(3):
            total[i] += counts[i]
        output(counts, name)

    if args.files:
        for name in args.files:
            process(name)
    else:
        try:
            data = _read_stdin()
        except OSError as exc:
            report_error("-", exc)
        else:
            counts = _count(data)
            for i in range(3):
                total[i] += counts[i]
            output(counts, None)

    if args.total == "always" or (args.total == "auto" and len(args.files) > 1):
        output(total, "total")

    return status


if __name__ == "__main__":
    sys.exit(main())
```