Let me carefully analyze the requirements and write the solution:

1. **argparse options**: `-l/--lines`, `-w/--words`, `-c/--bytes`, `--total {auto,always,never}` (default `auto`)
2. **Default behavior**: If none of `-l`, `-w`, `-c` is given, show all three. Counts always in order: lines, words, bytes.
3. **Reading**: Binary mode. lines = count of `\n` bytes; words = `len(data.split())`; bytes = `len(data)`.
4. **No FILE args**: Read stdin. `-` as FILE also means stdin.
5. **Output format**: One line per input: selected counts separated by single spaces, then a space and file name. For implicit stdin (no FILE args), print counts only (no name). For `-`, name is `-`.
6. **Total line**: Summed counts followed by ` total`. `auto` = only when >1 FILE args; `always` = always; `never` = never.
7. **Error handling**: Can't open file → print `count: NAME: No such file or directory` (or OS error) to stderr, skip, continue, exit 1 at end.
8. **Invalid options**: argparse handles (exit 2).
9. **`main(argv=None) -> int`** and `sys.exit(main())` under `if __name__ == "__main__":`.
10. **Read `sys.stdin`/`sys.stdout` at call time** (don't cache at import time).

Let me think about the output format more carefully:
- "the selected counts separated by single spaces, then a space and the file name"
- So for all three: `  10  20  300 filename`
- Wait, let me re-read: "the selected counts separated by single spaces, then a space and the file name"
- So it's: `count1 count2 count3 filename` (single spaces between counts, then a space, then filename)
- For implicit stdin: just `count1 count2 count3` (no name)
- For `-`: `count1 count2 count3 -`

Wait, let me re-read: "the selected counts separated by single spaces, then a space and the file name"

So the format is: `{counts} {name}` where counts are separated by single spaces.

For the total line: "the summed counts followed by ` total`"
So: `{summed_counts} total`

Let me think about the `--total` logic:
- `auto`: print total only when more than one FILE argument was given
- `always`: always prints it
- `never`: never does

What about when reading from stdin (no FILE args)? With `auto`, no total. With `always`, total is printed. With `never`, no total.

Wait, "more than one FILE argument" - does this mean the FILE positional arguments? If I have `python solution.py file1 file2`, that's 2 FILE args, so total is printed. If I have `python solution.py file1`, that's 1 FILE arg, so no total with `auto`. If I have no FILE args (stdin), that's 0 FILE args, so no total with `auto`.

What about `python solution.py - file1`? That's 2 FILE args (one is `-`), so total is printed with `auto`.

Now for the error message format: `count: NAME: No such file or directory`
- For missing file: "No such file or directory"
- For other errors: use the OS error message

So I need to catch `OSError` and check the `errno` or use `str(e)` / `e.strerror`.

Actually, let me think about this. If the file doesn't exist, `open()` raises `FileNotFoundError` which is a subclass of `OSError`. The `strerror` would be "No such file or directory". For permission denied, it would be "Permission denied". So I can just use `e.strerror` or `str(e)` - but `str(e)` for `FileNotFoundError` gives `[Errno 2] No such file or directory: 'filename'`. I should use `e.strerror` to get just the message part.

Wait, let me check: `FileNotFoundError(2, 'No such file or directory', 'filename')` - `e.strerror` is `'No such file or directory'`. Yes, that works.

So the error message would be: `count: {name}: {e.strerror}`

Let me now write the code:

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
    parser.add_argument('files', nargs='*', help='input files (default: stdin)')
    
    args = parser.parse_args(argv)
    
    # Determine which counts to show
    show_lines = args.lines
    show_words = args.words
    show_bytes = args.bytes
    
    if not (show_lines or show_words or show_bytes):
        show_lines = show_words = show_bytes = True
    
    # Determine files to process
    files = args.files
    implicit_stdin = len(files) == 0
    
    exit_status = 0
    total_lines = 0
    total_words = 0
    total_bytes = 0
    
    def format_counts(lines, words, bytes_count):
        parts = []
        if show_lines:
            parts.append(str(lines))
        if show_words:
            parts.append(str(words))
        if show_bytes:
            parts.append(str(bytes_count))
        return ' '.join(parts)
    
    def process_data(data, name):
        lines = data.count(b'\n')
        words = len(data.split())
        bytes_count = len(data)
        
        total_lines_local = lines
        total_words_local = words
        total_bytes_local = bytes_count
        
        counts_str = format_counts(lines, words, bytes_count)
        
        if name is None:
            print(counts_str)
        else:
            print(f"{counts_str} {name}")
        
        return lines, words, bytes_count
    
    if implicit_stdin:
        data = sys.stdin.buffer.read()
        l, w, b = process_data(data, None)
        total_lines += l
        total_words += w
        total_bytes += b
    else:
        for f in files:
            if f == '-':
                data = sys.stdin.buffer.read()
                l, w, b = process_data(data, '-')
                total_lines += l
                total_words += w
                total_bytes += b
            else:
                try:
                    with open(f, 'rb') as fh:
                        data = fh.read()
                except OSError as e:
                    print(f"count: {f}: {e.strerror}", file=sys.stderr)
                    exit_status = 1
                    continue
                l, w, b = process_data(data, f)
                total_lines += l
                total_words += w
                total_bytes += b
    
    # Total line
    if args.total == 'always':
        print(f"{format_counts(total_lines, total_words, total_bytes)} total")
    elif args.total == 'auto':
        if len(files) > 1:
            print(f"{format_counts(total_lines, total_words, total_bytes)} total")
    # 'never' - do nothing
    
    return exit_status


if __name__ == "__main__":
    sys.exit(main())
```

Wait, I need to reconsider the `--total auto` condition. "With `auto`, print it only when more than one FILE argument was given". So if I have `python solution.py file1 file2`, that's 2 FILE args → total printed. If `python solution.py file1`, that's 1 → no total. If no FILE args (stdin), that's 0 → no total.

But what about `python solution.py - file1`? That's 2 FILE args (one is `-`). I think this should count as 2 FILE arguments since `-` is a FILE argument.

Let me also reconsider: the requirement says "main must read the current sys.stdin / sys.stdout at call time (do not cache them at import time)". I'm using `sys.stdin.buffer.read()` and `print()` which uses `sys.stdout` at call time, so that should be fine. I'm not caching anything at import time.

Actually wait - `print()` uses `sys.stdout` at call time by default. And I'm accessing `sys.stdin.buffer` at call time. So that's fine.

Let me also double-check the output format. The requirement says:
"the selected counts separated by single spaces, then a space and the file name"

So: `10 20 300 filename` - counts separated by single spaces, then a space, then filename. That's what I have.

For total: "the summed counts followed by ` total`"
So: `10 20 300 total` - that's what I have.

Let me also think about edge cases:
- What if a file is empty? lines=0, words=0, bytes=0. That should work fine.
- What about the `strerror` attribute? For `FileNotFoundError`, it's "No such file or directory". For `PermissionError`, it's "Permission denied". This matches the requirement.

Actually, I realize I should double-check: does `e.strerror` always exist for `OSError`? Yes, `OSError` has a `strerror` attribute.

One more thing: the requirement says "for a missing file; for other errors use the OS error message in place of `No such file or directory`". So the format is always `count: NAME: <error_message>` where the error message is "No such file or directory" for missing files, or the OS error message for other errors. Using `e.strerror` handles both cases correctly.

I think my solution is correct. Let me clean it up.