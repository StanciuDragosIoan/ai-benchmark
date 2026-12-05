Let me carefully analyze the requirements:

1. Command-line tool using `argparse`
2. Options: `-l/--lines`, `-w/--words`, `-c/--bytes`, `--total {auto,always,never}` (default `auto`)
3. If none of `-l`, `-w`, `-c` given, show all three
4. Counts always printed in order: lines, words, bytes
5. Read files in binary mode
6. lines = number of `\n` bytes
7. words = number of items from `bytes.split()`
8. bytes = length
9. No FILE arguments → read stdin
10. FILE argument of `-` → also stdin
11. Output: selected counts separated by single spaces, then a space and file name
12. For implicit stdin (no FILE args): counts only, no name
13. For `-`: name is `-`
14. Total line: summed counts followed by ` total`
15. `auto`: print total only when more than one FILE argument was given
16. `always`: always prints it
17. `never`: never does
18. File that cannot be opened: print error to stderr, skip, continue, exit 1
19. Error format: `count: NAME: No such file or directory` (or OS error message)
20. Invalid options: argparse handles (exit 2)
21. `main(argv=None) -> int`
22. `sys.exit(main())` under `if __name__ == "__main__":`
23. Use `print` / `sys.stdout`
24. `main` must read current `sys.stdin` / `sys.stdout` at call time

Let me think about the error message format: `count: NAME: No such file or directory`

Wait, that's a bit unusual. Let me re-read: "print `count: NAME: No such file or directory` to standard error"

So the format is literally: `count: <filename>: <error message>`

For a missing file, the error message is "No such file or directory". For other errors, use the OS error message.

Let me think about the `--total` logic:
- `auto`: print total only when more than one FILE argument was given
- `always`: always prints it
- `never`: never does

Wait, "more than one FILE argument" - does this mean len(files) > 1? What about when reading from stdin (no FILE args)? In that case, with `auto`, we don't print total. With `always`, we do.

Let me think about the output format more carefully:
- "the selected counts separated by single spaces, then a space and the file name"
- So: `  123  456  789 filename`
- Wait, "separated by single spaces" - so just single spaces between counts?
- "then a space and the file name" - so there's a space before the filename

Actually, looking at `wc` output, it's typically:
```
  123  456  789 filename
```

But the requirement says "separated by single spaces, then a space and the file name". So it's:
`123 456 789 filename`

Wait, let me re-read: "the selected counts separated by single spaces, then a space and the file name"

So: `count1 count2 count3 filename` - all single spaces.

For stdin (implicit): `count1 count2 count3` - no name.
For `-`: `count1 count2 count3 -`

For total: "the summed counts followed by ` total`"
So: `count1 count2 count3 total`

Let me think about the error handling:
- Try to open file
- If it fails, print error to stderr
- The error message: for FileNotFoundError, use "No such file or directory"
- For other errors, use the OS error message (e.g., `str(e)` or `e.strerror`)

Actually, let me think about this more carefully. The requirement says:
"print `count: NAME: No such file or directory` to standard error (for a missing file; for other errors use the OS error message in place of `No such file or directory`)"

So the format is: `count: {name}: {error_message}`

For FileNotFoundError: error_message = "No such file or directory"
For other OSError: error_message = the OS error message (e.strerror or str(e))

Let me code this up:

```python
import argparse
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Count lines, words, and bytes in files."
    )
    parser.add_argument("-l", "--lines", action="store_true", help="print line counts")
    parser.add_argument("-w", "--words", action="store_true", help="print word counts")
    parser.add_argument("-c", "--bytes", action="store_true", help="print byte counts")
    parser.add_argument("--total", choices=["auto", "always", "never"], default="auto",
                        help="when to print total line")
    parser.add_argument("files", nargs="*", help="input files")

    args = parser.parse_args(argv)

    show_lines = args.lines
    show_words = args.words
    show_bytes = args.bytes

    if not (show_lines or show_words or show_bytes):
        show_lines = show_words = show_bytes = True

    files = args.files
    exit_status = 0

    # Determine if we're reading from stdin implicitly
    implicit_stdin = len(files) == 0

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
        return " ".join(parts)

    def process_data(data, name=None, implicit=False):
        nonlocal total_lines, total_words, total_bytes
        lines = data.count(b"\n")
        words = len(data.split())
        bytes_count = len(data)

        total_lines += lines
        total_words += words
        total_bytes += bytes_count

        counts_str = format_counts(lines, words, bytes_count)
        if implicit:
            print(counts_str)
        else:
            print(counts_str + " " + name)

    if implicit_stdin:
        data = sys.stdin.buffer.read()
        process_data(data, implicit=True)
    else:
        for f in files:
            if f == "-":
                data = sys.stdin.buffer.read()
                process_data(data, name="-")
            else:
                try:
                    with open(f, "rb") as fh:
                        data = fh.read()
                    process_data(data, name=f)
                except OSError as e:
                    if isinstance(e, FileNotFoundError):
                        msg = "No such file or directory"
                    else:
                        msg = e.strerror or str(e)
                    print(f"count: {f}: {msg}", file=sys.stderr)
                    exit_status = 1

    # Total line
    if args.total == "always":
        counts_str = format_counts(total_lines, total_words, total_bytes)
        print(counts_str + " total")
    elif args.total == "auto":
        if len(files) > 1:
            counts_str = format_counts(total_lines, total_words, total_bytes)
            print(counts_str + " total")
    # "never" - do nothing

    return exit_status


if __name__ == "__main__":
    sys.exit(main())
```

Wait, I need to reconsider the `auto` case. "With `auto`, print it only when more than one FILE argument was given". So if there are 0 or 1 FILE arguments, don't print total. If 2 or more, print total.

But what about when we have a mix of successful and failed files? The total should only include successful ones (which is what we're doing since we only add to totals on success).

Let me also reconsider: "It contributes nothing to the total." - this confirms that failed files don't contribute to totals.

Let me also think about edge cases:
- What if `--total always` and we're reading from stdin? We should still print the total.
- What if `--total auto` and we have 1 file? No total.
- What if `--total auto` and we have 2 files? Total.

I think my code handles these correctly.

Wait, one more thing: the requirement says "main must read the current sys.stdin / sys.stdout at call time (do not cache them at import time)". My code uses `sys.stdin.buffer.read()` and `print()` which uses `sys.stdout` at call time, so this should be fine.

Actually, let me double-check: `print()` by default writes to `sys.stdout`. If someone replaces `sys.stdout` before calling `main()`, `print()` will use the new one. Good.

And `sys.stdin.buffer.read()` reads from the current `sys.stdin`. Good.

Let me also make sure the error message format is correct. The requirement says:
"print `count: NAME: No such file or directory` to standard error"

So it's literally: `count: <name>: <error>`

My code has: `f"count: {f}: {msg}"` - this looks correct.

One more thought: what about `PermissionError`? That's a subclass of `OSError`. The `strerror` would be "Permission denied". So the message would be `count: /etc/shadow: Permission denied`. That seems right.

What about `IsADirectoryError`? That's also a subclass of `OSError`. The `strerror` would be "Is a directory". So: `count: /tmp: Is a directory`. That seems right.

I think the code is correct. Let me finalize it.

Actually wait - I should double-check: does `FileNotFoundError` have a `strerror`? Yes, it does - it's "No such file or directory". But the requirement specifically says to use "No such file or directory" for missing files. Let me just use the explicit check for `FileNotFoundError` to be safe.

Actually, `FileNotFoundError` is a subclass of `OSError`, and its `strerror` is typically "No such file or directory" (errno 2). But to be safe and explicit, I'll check for `FileNotFoundError` first.

Let me also consider: what if the file exists but can't be read (e.g., permission denied)? In that case, `open()` would raise `PermissionError` (a subclass of `OSError`). The `strerror` would be "Permission denied". So the message would be `count: file.txt: Permission denied`. That matches the requirement.

I'm satisfied with the solution. Let me write the final version.