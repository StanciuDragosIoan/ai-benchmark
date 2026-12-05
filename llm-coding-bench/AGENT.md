# Reproducing the llm-coding-bench numbers (brief for an agent)

Goal: run the same coding benchmark on qwen3.8:27b (Ollama, RTX 3090) so it can be compared
with the reference runs below (Mac M4 Pro 48 GB + Haiku 5.5). Use `llm-coding-bench-tasks.zip`,
NOT the `llm-bench` zip (its `code` suite is 8 rewritten tasks and is not comparable).

## What the reference numbers are

All runs: tasks 01-10, 3 attempts each = 30 attempts. Same prompt per task
(`tasks/NN_*/prompt.md` + "Reply with one Python code block containing the complete file,
nothing else."), scored by `tasks/NN_*/test_hidden.py` in the docker sandbox.

| Label | Model | Where / runtime | Quant | Passed | Median time | Median out tokens | Thinking ran out |
|---|---|---|---|---|---|---|---|
| haiku-5-5 | claude-haiku-5-5 | Claude Code CLI `claude -p` | hosted | 30/30 | 10.8 s | 2,354 | 0 |
| flint-mac-q5kxl | Flint 40B-A2.5B | Mac M4 Pro 48 GB, LM Studio | UD-Q5_K_XL GGUF | 28/30 | 142.8 s | 7,236 | 0 (1 timeout) |
| flint-openrouter | Flint 40B-A2.5B | OpenRouter free tier | provider's | 24/30 | 70.5 s | 8,877 | 2 |
| qwen3.6-35b-a3b | Qwen3.6-35B-A3B | Mac M4 Pro 48 GB, LM Studio | MLX 4-bit | 12/30 | 250.3 s | 17,725 | 12 |

There is NO 30-attempt qwen3.8-27b reference. Qwen3.8-27B (MLX, same Mac) was only run on
task 01, 1 attempt per config:
- default thinking, temp 0.2: timed out at 2100 s, ~29.5k thinking tokens, no answer
- recommended sampling (temp 0.6, top_p 0.95, top_k 20, min_p 0): no answer (overthinking)
- medium reasoning effort: answered in ~5 min, 14/38 hidden tests failed

## Settings used (local runs)

- Backend: `--backend openai` (OpenAI-compatible `/v1/chat/completions`, streaming)
- `--temperature 0.2 --max-tokens 32000 --timeout 600`
- Thinking: ON at the server default; `reasoning_effort` was NOT sent (the flag
  `--reasoning-effort` exists, but was added after these runs)
- Context length loaded in LM Studio: not recorded for these runs
- Haiku: `claude -p --model haiku --tools "" --setting-sources "" --strict-mcp-config
  --disable-slash-commands --no-session-persistence --output-format json`, from an empty temp
  dir; thinking at CLI default (median ~1.7k thinking tokens); no temperature flag exists

## Definitions (from `src/bench/`)

- Time = median wall time of the model request (thinking included, test run excluded).
  Model load time was not measured separately; the model was already loaded in LM Studio.
- "Thinking ran out" = status `empty_content`: stream ended with empty `content`.
  Only `content` is scored; `reasoning_content` / `reasoning` is saved but never scored.
  All 12 Qwen3.6 cases also had `finish_reason = length`.
- Pass = all hidden tests pass. pass@1 / pass@3 / tasks solved ≥1× are in `bench report`.

## Task versions

Only one change ever: on 2026-10-09 the task 05 hidden test dropped a contradictory
`apply_coupon` check (rescored). All runs above came after it. Nothing changed since.

## How to run

```sh
docker build -t llm-bench-sandbox:py312 sandbox/      # once
uv run bench selftest                                  # every reference must PASS
uv run bench run --label qwen3.8-27b-3090 --backend openai \
  --base-url http://localhost:11434/v1 --model qwen3.8:27b \
  --tasks 01-10 --attempts 3 --temperature 0.2 --max-tokens 32000 --timeout 600
uv run bench report results/qwen3.8-27b-3090 -o reports/report.md
```

## Ollama pitfalls to check before the run

- Context window: Ollama's OpenAI endpoint does not take `num_ctx` per request; set it on the
  server (`OLLAMA_CONTEXT_LENGTH`) or in a Modelfile. It must hold prompt + 32k output,
  otherwise thinking gets cut early and looks like "ran out". Record the value.
- Record: quant (e.g. Q4_K_M), Ollama version, num_ctx, whether the model was preloaded.
- Check that thinking text arrives as `reasoning`/`reasoning_content` and the answer as
  `content` (a quick `scripts/probe.py` run shows it). If the think block lands inside
  `content`, extraction may break; say so in the report.
- Run one attempt at a time; don't run other GPU jobs alongside.

## Report back

`results/<label>/meta.json`, `attempts.jsonl`, the `bench report` table, plus quant, num_ctx,
Ollama version, GPU and whether thinking was on and at what level. A second run with
`--reasoning-effort low` (or thinking off) is a useful extra arm, labelled separately.
