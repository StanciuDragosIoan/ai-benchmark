Write `summarize(lines: list[str]) -> dict`.

Each valid line looks like `2024-05-01T12:00:00Z ERROR auth user=bob msg="bad password"`: a timestamp, a LEVEL (one of DEBUG, INFO, WARN, ERROR), a source name, then free text (which may be empty or contain spaces and quotes). Fields are separated by whitespace. Lines that do not have at least three fields or whose level is not one of the four are malformed and ignored.

Return `{"counts": {...}, "top_sources": [...]}`:
- `counts`: number of valid lines per level, only levels that occur.
- `top_sources`: up to 3 `(source, n)` tuples, counting only WARN and ERROR lines, sorted by n descending then source name ascending.
Only the standard library.
