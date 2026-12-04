# Adding tasks

Suites live in `suites/<suite>/`. Each suite has `suite.json` with a `kind` (`code`, `agent` or `chat`) and a title.
A task is a folder with `task.json`. Private tasks go in `private/suites/` (gitignored) in the same layout.
Always run `./llmbench selftest` after adding or editing a task.

## kind `code`: single-shot, hidden unit tests
```
suites/code/09_my_task/
  task.json      {"title": "short title", "timeout_s": 600, "test_timeout_s": 30}   (both timeouts optional)
  prompt.md      what the model sees; name the function/class and the edge cases; the runner appends the reply format
  test.py        hidden stdlib unittest; `from solution import ...`; must exit 0 on success
  reference.py   a known-good solution (selftest runs test.py against it; a stub `pass` must fail)
```
The reply's first code block that defines something is saved as `solution.py` next to `test.py` and run with `python -E -s test.py`.
Make tests precise about edge cases the prompt states, never about things it does not state.

## kind `agent`: fixture repo + prompt + hidden checks
```
suites/agent/a6_my_task/
  task.json      title, prompt, timeout_s, max_steps (loop runner), checks [...], oracle_final (optional)
  fixture/       the repo the agent starts in (fresh copy per run, git-initialised)
  hidden/        files copied in only at scoring time, then removed
  solution/      overlay of files that makes all checks pass (selftest only; never shown)
```
Check types: `protect` (files unchanged), `cmd` (command exits 0, optional `stdout_equals`), `hidden` (copy `hidden/`, run a command),
`absent` / `present` (text in files matching `glob`), `file_contains`, `min_matches` (regex count), `final_lines` (exact line count, bullets).
`{py}` in a command is replaced by the Python running llmbench. Give the exact test command in the prompt: agents waste steps guessing.

## kind `chat`: one request, expectations on the reply or tool calls
```
suites/<suite>/<id>/task.json   {"title", "prompt", "messages": [history...], "tools": [...], "system": "...",
                                 "expect": {...}, "sample": {"content": "...", "tool_calls": [{"name","arguments"}]}}
```
`system` and `tools` can be set once in `suite.json`. `sample` is an answer that must satisfy `expect` (checked by selftest).
Expectations: `contains_all`, `contains_any`, `not_contains`, `regex`, `equals`, `json_fields` (dotted path -> value), `max_sentences`,
`max_chars`, `no_markdown`, `calls` (tool plus args as exact value or `{"contain": [regex...]}`), `exact_calls`, `no_calls`.

Never put real messages, names, emails or recordings in `suites/`. Use `private/suites/` for those.
