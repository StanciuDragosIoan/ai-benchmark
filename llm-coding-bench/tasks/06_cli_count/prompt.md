Write a Python module that will be saved as `solution.py`. It is a command-line tool run as `python solution.py [options] [FILE ...]` that counts lines, words and bytes, similar to `wc`.

Requirements:
- Use `argparse`. Options: `-l/--lines`, `-w/--words`, `-c/--bytes`, `--total {auto,always,never}` (default `auto`).
- If none of `-l`, `-w`, `-c` is given, show all three. Counts are always printed in the order lines, words, bytes, whatever the order of the options.
- Read files in binary mode. lines = number of `\n` bytes; words = number of items from `bytes.split()` (whitespace separated); bytes = length.
- With no FILE arguments, read standard input. A FILE argument of `-` also means standard input.
- Output one line per input: the selected counts separated by single spaces, then a space and the file name. For standard input given implicitly (no FILE arguments), print the counts only, with no name. For `-`, the name is `-`.
- Total line: the summed counts followed by ` total`. With `auto`, print it only when more than one FILE argument was given; `always` always prints it; `never` never does.
- A file that cannot be opened: print `count: NAME: No such file or directory` to standard error (for a missing file; for other errors use the OS error message in place of `No such file or directory`), skip it, continue with the other files, and exit with status 1 at the end. It contributes nothing to the total. Otherwise exit with status 0.
- Invalid options: let `argparse` handle them (exit status 2).
- Provide `main(argv=None) -> int` that returns the exit status, and run it with `sys.exit(main())` under `if __name__ == "__main__":`.
- Write output with `print` / `sys.stdout`; `main` must read the current `sys.stdin` / `sys.stdout` at call time (do not cache them at import time).
