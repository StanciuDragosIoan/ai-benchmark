import argparse
import sys


def _counts(data):
    return data.count(b"\n"), len(data.split()), len(data)


def main(argv=None):
    p = argparse.ArgumentParser(prog="count")
    p.add_argument("-l", "--lines", action="store_true")
    p.add_argument("-w", "--words", action="store_true")
    p.add_argument("-c", "--bytes", action="store_true")
    p.add_argument("--total", choices=["auto", "always", "never"], default="auto")
    p.add_argument("files", nargs="*")
    a = p.parse_args(argv)
    sel = [a.lines, a.words, a.bytes]
    if not any(sel):
        sel = [True, True, True]
    status = 0
    total = [0, 0, 0]
    inputs = a.files or [None]
    for name in inputs:
        if name is None or name == "-":
            data = sys.stdin.buffer.read()
        else:
            try:
                with open(name, "rb") as f:
                    data = f.read()
            except OSError as e:
                print(f"count: {name}: {e.strerror}", file=sys.stderr)
                status = 1
                continue
        c = _counts(data)
        total = [x + y for x, y in zip(total, c)]
        parts = [str(v) for v, s in zip(c, sel) if s]
        if name is not None:
            parts.append(name)
        print(" ".join(parts))
    if a.total == "always" or (a.total == "auto" and len(a.files) > 1):
        print(" ".join([str(v) for v, s in zip(total, sel) if s] + ["total"]))
    return status


if __name__ == "__main__":
    sys.exit(main())
