```python
import argparse
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Count lines, words, and bytes in files.")
    parser.add_argument('-l', '--lines', action='store_true', help='print line counts')
    parser.add_argument('-w', '--words', action='store_true', help='print word counts')
    parser.add_argument('-c', '--bytes', action='store_true', help='print byte counts')
    parser.add_argument('--total', choices=['auto', 'always', 'never'], default='auto',
                        help='when to print a total line')
    parser.add_argument('files', nargs='*', metavar='FILE', help='input files (default: stdin)')

    args = parser.parse_args(argv)

    show_lines = args.lines
    show_words = args.words
    show_bytes = args.bytes

    if not (show_lines or show_words or show_bytes):
        show_lines = show_words = show_bytes = True

    files = args.files
    implicit_stdin = len(files) == 0

    exit_status = 0
    total_lines = 0
    total_words = 0
    total_bytes = 0

    def format_counts(lines, words, nbytes):
        parts = []
        if show_lines:
            parts.append(str(lines))
        if show_words:
            parts.append(str(words))
        if show_bytes:
            parts.append(str(nbytes))
        return ' '.join(parts)

    def process(data, name):
        nonlocal total_lines, total_words, total_bytes
        lines = data.count(b'\n')
        words = len(data.split())
        nbytes = len(data)

        counts_str = format_counts(lines, words, nbytes)
        if name is None:
            print(counts_str)
        else:
            print(f"{counts_str} {name}")

        total_lines += lines
        total_words += words
        total_bytes += nbytes

    if implicit_stdin:
        data = sys.stdin.buffer.read()
        process(data, None)
    else:
        for f in files:
            if f == '-':
                data = sys.stdin.buffer.read()
                process(data, '-')
            else:
                try:
                    with open(f, 'rb') as fh:
                        data = fh.read()
                except OSError as e:
                    print(f"count: {f}: {e.strerror}", file=sys.stderr)
                    exit_status = 1
                    continue
                process(data, f)

    if args.total == 'always':
        print(f"{format_counts(total_lines, total_words, total_bytes)} total")
    elif args.total == 'auto':
        if len(files) > 1:
            print(f"{format_counts(total_lines, total_words, total_bytes)} total")

    return exit_status


if __name__ == "__main__":
    sys.exit(main())
```