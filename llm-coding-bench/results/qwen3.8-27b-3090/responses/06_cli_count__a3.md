```python
import argparse
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(prog='count')
    parser.add_argument('-l', '--lines', action='store_true', default=False)
    parser.add_argument('-w', '--words', action='store_true', default=False)
    parser.add_argument('-c', '--bytes', action='store_true', default=False)
    parser.add_argument('--total', choices=['auto', 'always', 'never'], default='auto')
    parser.add_argument('files', nargs='*')

    args = parser.parse_args(argv)

    show_lines = args.lines
    show_words = args.words
    show_bytes = args.bytes

    if not (show_lines or show_words or show_bytes):
        show_lines = show_words = show_bytes = True

    files = args.files

    if not files:
        sources = [(None, None)]
    else:
        sources = []
        for f in files:
            if f == '-':
                sources.append(('-', None))
            else:
                sources.append((f, f))

    total_lines = 0
    total_words = 0
    total_bytes = 0
    had_error = False

    stdout = sys.stdout
    stderr = sys.stderr

    for name, path in sources:
        try:
            if path is None:
                data = sys.stdin.buffer.read()
            else:
                with open(path, 'rb') as fh:
                    data = fh.read()
        except OSError as e:
            msg = e.strerror if e.strerror else str(e)
            print(f"count: {name}: {msg}", file=stderr)
            had_error = True
            continue

        lines = data.count(b'\n')
        words = len(data.split())
        byts = len(data)

        total_lines += lines
        total_words += words
        total_bytes += byts

        parts = []
        if show_lines:
            parts.append(str(lines))
        if show_words:
            parts.append(str(words))
        if show_bytes:
            parts.append(str(byts))

        line = ' '.join(parts)
        if name is not None:
            line += f' {name}'

        print(line, file=stdout)

    if args.total == 'always':
        should_print_total = True
    elif args.total == 'never':
        should_print_total = False
    else:
        should_print_total = len(files) > 1

    if should_print_total:
        parts = []
        if show_lines:
            parts.append(str(total_lines))
        if show_words:
            parts.append(str(total_words))
        if show_bytes:
            parts.append(str(total_bytes))

        line = ' '.join(parts) + ' total'
        print(line, file=stdout)

    return 1 if had_error else 0


if __name__ == "__main__":
    sys.exit(main())
```