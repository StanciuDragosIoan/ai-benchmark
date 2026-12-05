Let me carefully analyze the requirements and write the solution:

1. **argparse options**: `-l/--lines`, `-w/--words`, `-c/--bytes`, `--total {auto,always,never}` (default `auto`)
2. **Default behavior**: If none of `-l`, `-w`, `-c` is given, show all three. Counts always in order: lines, words, bytes.
3. **Reading**: Binary mode. lines = count of `\n` bytes; words = `bytes.split()`; bytes = `len(data)`.
4. **No FILE args**: read stdin. `-` as FILE also means stdin.
5. **Output format**: One line per input: selected counts (single spaces), then a space and file name. For implicit stdin (no FILE args), print counts only (no name). For `-`, name is `-`.
6. **Total line**: summed counts + ` total`. `auto`: only when >1 FILE args; `always`: always; `never`: never.
7. **Error handling**: Can't open file → print `count: NAME: No such file or directory` (or OS error) to stderr, skip, continue, exit 1 at end.
8. **Invalid options**: argparse handles (exit 2).
9. **`main(argv=None) -> int`** and `sys.exit(main())` under `if __name__ == "__main__":`.
10. **Read `sys.stdin`/`sys.stdout` at call time** (don't cache at import).

Let me think about the details:

- For the total line: "the summed counts followed by ` total`". So it's like `  10  20  300 total` (with the counts in the same order as selected).
- For `auto`: print total only when more than one FILE argument was given. So if I have `python solution.py file1 file2`, print total. If `python solution.py file1`, don't. If no FILE args (stdin), don't (since 0 FILE args, not >1).
- Wait, what about `python solution.py - file1`? That's 2 FILE arguments, so total would be printed.
- What about `python solution.py -`? That's 1 FILE argument, so with `auto`, no total.

- For the error message: `count: NAME: No such file or directory`. The program name is `count`. Let me re-read: "print `count: NAME: No such file or directory` to standard error". So the format is `count: {filename}: {error_message}`.

- For other errors (not FileNotFoundError), use the OS error message. So I need to catch `OSError` and use `str(e)` or the `e.strerror` attribute. Actually, for `FileNotFoundError`, the message would be "No such file or directory". For other `OSError`, it could be "Permission denied" etc.

Wait, let me re-read: "for a missing file; for other errors use the OS error message in place of `No such file or directory`". So:
- If `FileNotFoundError`: print `count: NAME: No such file or directory`
- If other `OSError`: print `count: NAME: {os_error_message}`

Actually, `FileNotFoundError` is a subclass of `OSError`. The `strerror` attribute of `FileNotFoundError` is typically "No such file or directory". So I could just catch `OSError` and use `e.strerror` or `str(e)`.

Wait, but `str(e)` for `FileNotFoundError` would be `[Errno 2] No such file or directory: 'filename'`. That's not what we want. We want just the error message part.

Let me use `e.strerror` which gives just "No such file or directory" or "Permission denied" etc.

Actually, let me think more carefully. The requirement says:
- For a missing file: `count: NAME: No such file or directory`
- For other errors: use the OS error message in place of `No such file or directory`

So the format is always `count: NAME: {error_message}` where error_message is "No such file or directory" for missing files, or the OS error for others.

I'll catch `OSError` and use `e.strerror` (which should give the right message). If `e.strerror` is None, I'll fall back to `str(e)`.

Now let me think about the output format more carefully:

For a file: `  10  20  300 filename`
Wait, the requirement says "the selected counts separated by single spaces, then a space and the file name". So it's `10 20 300 filename`? Or with leading spaces like `wc`?

Re-reading: "the selected counts separated by single spaces, then a space and the file name". This sounds like: `{count1} {count2} {count3} {name}`. Just single spaces between everything.

Wait, but `wc` typically uses right-aligned numbers with spaces. But the requirement says "separated by single spaces". Let me just use single spaces.

Actually, let me re-read: "the selected counts separated by single spaces, then a space and the file name". So it's: `count1 count2 count3 name`. All single spaces.

For stdin (implicit): just `count1 count2 count3` (no name).
For `-`: `count1 count2 count3 -`.

For total: `count1 count2 count3 total`.

Let me code this up:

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
    
    # Determine which counts to show
    show_lines = args.lines
    show_words = args.words
    show_bytes = args.bytes
    
    if not (show_lines or show_words or show_bytes):
        show_lines = show_words = show_bytes = True
    
    # Determine input sources
    files = args.files
    if not files:
        # Read from stdin, no name
        sources = [(None, None)]  # (name, file_object) - name is None for implicit stdin
    else:
        sources = []
        for f in files:
            if f == '-':
                sources.append(('-', None))  # None means stdin
            else:
                sources.append((f, f))  # (name, path)
    
    # Process each source
    total_lines = 0
    total_words = 0
    total_bytes = 0
    had_error = False
    processed_count = 0  # number of successfully processed inputs
    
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
        processed_count += 1
        
        # Build output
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
    
    # Total line
    if args.total == 'always':
        should_print_total = True
    elif args.total == 'never':
        should_print_total = False
    else:  # auto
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

Wait, I need to reconsider the `auto` total condition. The requirement says: "With `auto`, print it only when more than one FILE argument was given". So it's about the number of FILE arguments, not the number of successfully processed files.

If I have `python solution.py file1 file2`, that's 2 FILE args → print total.
If I have `python solution.py file1`, that's 1 FILE arg → don't print total.
If I have `python solution.py` (no FILE args), that's 0 FILE args → don't print total.
If I have `python solution.py - file1`, that's 2 FILE args → print total.

So `len(files) > 1` is correct for `auto`.

Let me also double-check: "For standard input given implicitly (no FILE arguments), print the counts only, with no name." So when there are no FILE arguments, we read stdin and print just the counts.

"For `-`, the name is `-`." So when `-` is a FILE argument, we read stdin and print counts + ` -`.

I think my code handles this correctly. Let me also make sure I'm reading `sys.stdin` at call time, not at import time. In my code, I use `sys.stdin.buffer.read()` inside the loop, which is at call time. Good.

One more thing: the requirement says "main must read the current sys.stdin / sys.stdout at call time (do not cache them at import time)." I'm using `sys.stdout` and `sys.stdin` inside the function, so that's fine.

Let me also consider: what if `--total always` is given with no FILE arguments (reading stdin)? Then we'd print the total line too. That seems correct per the spec.

What about `--total always` with one FILE? We'd print the total. That also seems correct.

I think the solution is complete. Let me finalize it.

Actually wait - I should double check the error message format. The requirement says: "print `count: NAME: No such file or directory` to standard error". So the program name in the error is `count`. Let me make sure I'm using that.

Yes, I have `print(f"count: {name}: {msg}", file=stderr)`. Good.

One edge case: what if the file exists but can't be read (permission denied)? Then `e.strerror` would be "Permission denied" and we'd print `count: filename: Permission denied`. That matches the requirement.

I think this is good. Let me write the final version.