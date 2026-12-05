# llm-coding-bench

Small, reproducible coding benchmark: 12 Python tasks of rising difficulty, each
with a hidden pytest file the model never sees. Models get the same prompt
(`tasks/NN_*/prompt.md` + "Reply with one Python code block containing the
complete file, nothing else."), N attempts per task, and the extracted code is
scored by the hidden tests.

## Layout

- `tasks/NN_name/prompt.md`: the only thing the model sees
- `tasks/NN_name/test_hidden.py`: hidden tests (import from `solution.py`)
- `tasks/NN_name/reference.py`: known-good solution (`bench selftest` proves tests are passable)
- `results/<label>/attempts.jsonl` + `responses/` + `meta.json`: raw results
- `sandbox/Dockerfile`: test runner image

## Safety

Model code is never run on the host:
1. Static AST screen (`src/bench/safety.py`): no task needs processes, network,
   file writes/deletes or eval/exec, so any of those is flagged and **not executed**.
   Review by hand, then `bench rescore --label X --allow 06_cli_count:2`.
2. Tests run in `docker run --network none --read-only` (no home mount, 1 GiB RAM,
   2 CPUs, 256 pids, non-root uid, all capabilities dropped, `timeout -s KILL 30`),
   plus a `sitecustomize.py` socket guard.

## Usage

```sh
docker build -t llm-bench-sandbox:py312 sandbox/   # once
uv run bench selftest                               # references must all PASS

# OpenAI-compatible server (LM Studio, llama.cpp, vLLM). Thinking models: answer is
# taken only from `content`; empty content = failure ("ran out of budget while thinking").
uv run bench run --label qwen3.8-27b --backend openai \
  --base-url http://localhost:1234/v1 --model qwen3.8-27b-mlx \
  --tasks 01-10 --attempts 3 --temperature 0.2 --max-tokens 32000 --timeout 600 --stop-at 21:45

# Claude via headless CLI (no tools, no settings/CLAUDE.md/MCP, empty temp dir).
uv run bench run --label haiku-5-5 --backend claude --model haiku --tasks 01-10 --attempts 3

uv run bench report results/haiku-5-5 results/qwen3.8-27b -o reports/report.md --verdict reports/verdict.md
```

`run` is resumable (re-run the same command to continue) and attempt-major (all
tasks for attempt 1 first), so an interrupted run still has a full pass@1 sweep.
`--stop-at HH:MM` (Europe/Bucharest) stops before starting a new attempt after that time.

Note: `claude -p` has no temperature flag, so Claude models run at the CLI default.
