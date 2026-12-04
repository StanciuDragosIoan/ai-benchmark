# llm-bench

Benchmark your own models on **coding tasks**, the way we did: the same prompt for every model, hidden tests, several repeats,
raw logs kept, and a report that shows quant, size and hardware next to every score. Works with any OpenAI-compatible endpoint
(llama.cpp, LM Studio, Ollama, OpenRouter, hosted APIs) and, optionally, with the opencode and Claude Code agents.

Python 3.9+, standard library only. Nothing heavy runs by default: one request at a time (`--max-parallel 1`), one repeat.

## What it measures

| Suite | Kind | What | Scored by |
|---|---|---|---|
| `code` | single-shot | 8 Python functions of rising difficulty (parsing, caches, graph order, async, text) | hidden unit tests |
| `agent` | agentic | 5 tasks in a fixture repo (fix a bug, add a function, rename across files, exact final message, implement from spec) | hidden tests and file/format checks |
| `quick` | chat | fast probes: JSON only, tool call, reasoning trap, language, exact format, honesty | expectations on the reply |
| `voice` | chat + tools | a voice assistant dispatching instructions to sessions (synthetic world) | expected tool calls and reply shape |
| `labeling` | chat | tier synthetic messages (critical/urgent/normal/low/spam) as JSON | exact tier |

Coding (`code`, `agent`) is the main event; the rest are optional extras. Per run we record: pass/fail and why, wall time,
steps, tool calls and failed calls, tokens in/out, tok/s, cost (if you give prices), timeouts, empty answers, errors.
There is also a template for jobs too big for unit tests: `templates/same-prompt/` (task, rubric written before the runs, ledger, corrections).

## Quickstart (5 commands)

```sh
git clone <this repo> && cd llm-bench
cp models.example.yaml models.yaml          # edit: endpoint, model id, notes (quant, params, hardware)
./llmbench selftest                         # offline: every task passable, none trivially passed
./llmbench run --models models.yaml --model my-model --suite code --repeats 3
./llmbench report                           # results/report.html (open on your phone) + results/report.md
```
Try it with no model at all: `./scripts/smoke.sh` starts a fake server and runs every suite against it. Use `python3 -I ./llmbench ...` if you want isolated mode.

Useful options: `--suite agent|quick|voice|labeling|all`, `--tasks 01_roman,04_ttl_cache`, `--dry-run`, `--force` (rerun),
`--agent-runner loop|opencode|claude`, `--results DIR`. Runs are resumable: finished runs are skipped. `./llmbench list` shows suites, tasks, models.

## Add a model

Edit `models.yaml` (gitignored). Any OpenAI-compatible server needs only:

```yaml
models:
  my-model:
    base_url: http://localhost:8080/v1
    model: the-id-the-server-lists
    context: 32768
    max_tokens: 8192
    notes: {quant: Q4_K_M, params_total_b: 30, params_active_b: 3, hardware: "12 GB GPU + 64 GB RAM"}
```
API keys: `api_key_env: NAME_OF_ENV_VAR`, never the key itself (unknown keys in the file are rejected). Thinking/effort: `reasoning_effort:` or
provider-specific `extra_body:` (see `models.example.yaml` for llama.cpp, LM Studio, Ollama, OpenRouter and a hosted example). Prices
(`price_in_per_mtok`, `price_out_per_mtok`) switch on the cost column.

**Agent arms (optional).** `kind: openai` models run agent tasks through the built-in tool loop (read/write/edit files, run commands),
which tests the model with a plain, identical harness. To test a real agent: `kind: opencode` with `opencode_model: provider/model`
(you installed and configured opencode), or `kind: claude` with `claude_model:` (headless `claude -p`). Those arms report the agent's own
steps, tokens and, for Claude Code, cost. The opencode and Claude Code event parsers are unit-tested on sample events; we have not
run the Claude Code arm against every CLI version, so check the first run's `events.jsonl`.

## Reading results

`results/<model>/<suite>/<task>/r<N>/` holds everything raw (gitignored): `request.json`, `response.txt`, `raw_response.json`, extracted
`solution.py`, test output, or for agents `workdir/`, `transcript.json` or `events.jsonl`, `diff.patch`, `final.txt`, and `record.json`.
`llmbench report` aggregates them:

- **Pass** = passed/runs. Check the *per-task* grid: a model at 70% that fails the same two tasks every time is different from one that fails randomly.
- **Empty** = no answer at all (usually thinking ate the token budget): raise `max_tokens` before judging the model.
- **Errors/Timeouts** = infrastructure, not ability. **Failed calls** = tool calls that errored (missing arguments, bad paths).
- **tok/s**: streaming decode speed for single-shot suites; for agent suites output tokens over total API time (includes prompt processing).
- Fewer than 3 repeats per task: **one run per arm is only a hint**, the report says so.
- Fix a bad hidden test or checker, then `./llmbench score` re-scores stored runs without calling the model.

## Pitfalls we hit

- **Thinking budget runs out.** Reasoning models return empty content when `max_tokens` is spent on thinking. Counted as `empty`; raise the budget or lower effort.
  Some models think for many minutes before the first tool call: set a task timeout.
- **Free-tier limits.** A few parallel runs against free cloud models triggered "usage limit reached" for every model for 25+ minutes.
  Keep `--max-parallel 1`; the runner stops a model on a limit error and resumes later.
- **Do not run many local jobs in parallel**: timings skew, and a second CPU server can starve whatever else the machine does. It is also loud: mind fans at night.
- **Edit tool calls with missing arguments** (no `filePath`/`path`, no `new_string`) are common in weaker models; they show up as failed calls and cost steps.
- **Final-message format failures.** The model finishes the work and then re-summarises, breaking an "exactly 3 bullets" instruction (`a4`).
- **Context.** Local servers may silently use a smaller context than you think (Ollama needs `num_ctx`). Write the real value in `models.yaml`.
- **Agents run commands on your machine.** Use a container or VM for untrusted models.
- Overnight local sweeps: use `--tasks` and `--repeats` to bound them, and check `results/` between stages.

## Layout

```
llmbench                 launcher (python3 -I ./llmbench ...)      src/llmbench/   the package (stdlib only)
models.example.yaml      model config template                      suites/         code, agent, quick, voice, labeling
templates/same-prompt/   task + rubric + ledger for one-run-per-arm jobs
docs/METHOD.md           fair-comparison rules      docs/ADDING_TASKS.md      docs/INVENTORY.md
skills/llm-bench/        Claude Code skill          tests/                    pytest + fake model server      scripts/smoke.sh
private/                 gitignored: your own tasks that use real data (private/suites/<suite>/...)
```

Tests: `pip install pytest && python3 -m pytest -q` (offline, fake server). License: choose one before publishing.
