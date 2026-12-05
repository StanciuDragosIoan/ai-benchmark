# Round 2: qwen3.8:27b at high thinking, Q5, and Flint on an RTX 3090

Run on 2026-12-04/05 per Cosmin's llm-coding-bench AGENT.md (tasks 01-10 × 3, temperature 0.2, max 32,000 tokens, 600 s timeout, streaming, one attempt at a time). **Stopped early at the user's request**: only test A1 finished. A2 was cut off after 3 attempts, and B (Flint) never ran.

## Results

| Label | Model | Where / runtime | Quant | Passed | Median time | Median out tokens | Thinking ran out |
|---|---|---|---|---|---|---|---|
| qwen3.8-27b-3090 (round 1, for reference) | qwen3.8:27b, thinking medium (default) | RTX 3090, Ollama | Q4_K_M | **22/30** | 36.2 s | 3,738 | 0 |
| **qwen3.8-27b-q4km-xhigh-3090** (A1) | qwen3.8:27b, thinking **xhigh** | RTX 3090, Ollama | Q4_K_M | **10/30** | 353.4 s | 32,000 | **18** |
| qwen3.8-27b-q5km-xhigh-3090 (A2, **incomplete**) | qwen3.8 27B, thinking xhigh | RTX 3090, Ollama | UD-Q5_K_M | 0/3 | 600 s (timeout) | ~20,000 | 0 (3 timeouts) |
| flint-q5kxl-ncpumoe-3090 (B) | Flint 40B-A2.5B | RTX 3090, llama.cpp `--n-cpu-moe` | UD-Q5_K_XL | **not run** | – | – | – |

A1: pass@1 33%, pass@3 50%, 5 of 10 tasks solved at least once.

### A1 per task (Q4_K_M, xhigh) vs round 1 (medium)

| Task | medium | xhigh | xhigh median time | xhigh median out tokens |
|---|---|---|---|---|
| 01_iso_duration | 0/3 | 0/3 | 322.8 s | 29,460 |
| 02_log_parse | 3/3 | 0/3 | 379.9 s | 32,000 |
| 03_lru_ttl_cache | 3/3 | 0/3 | 398.2 s | 32,000 |
| 04_bugfix_intervals | 0/3 | **2/3** | 221.7 s | 21,013 |
| 05_refactor_invoice | 3/3 | 2/3 | 289.4 s | 25,633 |
| 06_cli_count | 3/3 | 2/3 | 324.4 s | 31,817 |
| 07_async_limited | 3/3 | 0/3 | 404.0 s | 32,000 |
| 08_dep_resolver | 3/3 | 0/3 | 341.8 s | 32,000 |
| 09_interval_queries | 3/3 | 2/3 | 224.3 s | 18,068 |
| 10_grid_breaks | 1/3 | 2/3 | 359.8 s | 27,743 |

## Takeaways

- **xhigh thinking makes qwen3.8:27b much worse on this bench: 10/30 vs 22/30 at medium.** Of the 20 failures, 18 used up the whole 32,000-token budget while thinking and never wrote an answer. One more ran out of tokens before writing a code block, and only 1 was a wrong answer (09_interval_queries, 2/7 tests failed).
- When xhigh does answer, it can be better. It fixed `04_bugfix_intervals` (0/3 at medium) and `10_grid_breaks` (1/3 → 2/3). But each attempt takes 4–7 minutes instead of about 36 s.
- To make xhigh viable, the token budget would need to be well above 32k, and so would the context. That makes it impractical on a 3090 at about 85 tok/s.
- The Q5 test (A2) produced only about 20k tokens in 600 s, roughly 33 tok/s versus about 85 tok/s for Q4_K_M, so all 3 attempts timed out. Three attempts are too few to conclude anything about Q5's quality.

## Setup

| Item | Value |
|---|---|
| Pod | Runpod **Secure Cloud** RTX 3090 24 GB, EU-CZ-1, 125 GB RAM, 32 vCPU, $0.50/hr (pod `2gye0tu1oqkjr8`, now terminated) |
| Driver / CUDA | 595.112.07 / 13.2 |
| Server | Ollama 0.40.21, `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q4_0`, `OLLAMA_CONTEXT_LENGTH=49152` (num_ctx 49,152), model preloaded with keep_alive -1, 100% GPU |
| A1 model | `qwen3.8:27b` (id `aaee06c39dcf`, Q4_K_M), `reasoning_effort=xhigh` |
| A2 model | `Qwen3.8-27B-UD-Q5_K_M.gguf` (unsloth), imported into Ollama as `qwen3.8-27b-q5km` (id `6ecf2badeb6c`, 20 GB loaded, 19.6 GB VRAM) with the same `RENDERER qwen3.8` / `PARSER qwen3.5` and sampling params as the official model; no vision projector |
| B (prepared, not run) | llama.cpp built with CUDA (sm_86); Flint `flint-UD-Q5_K_XL.gguf` (29.9 GB); plan was `-c 49152 -fa on -ngl 99 --n-cpu-moe N --jinja` with experts in system RAM |
| Client | Mac, bench harness, Docker sandbox, connected through an SSH tunnel (not the Runpod proxy, whose 100 s Cloudflare limit would cut long streams) |

## Notes and issues

- **"high" thinking:** in Ollama 0.40.21 this model accepts only false/low/medium/xhigh. Sending `reasoning_effort: "high"` produced byte-identical output to medium (same seed), so **xhigh** was used as "high".
- **A1 01_iso_duration attempt 2** ended after 13 s and 1,059 tokens with empty content, most likely due to a stream interruption. It is counted as a failure and doesn't change the conclusion.
- **Degenerate loops:** some xhigh attempts fell into "0.0000…" repetition, and Ollama cancelled the stream without a finish reason. These are recorded as "thinking ran out".
- **Pipeline bugs (my fault):** A2 first failed because the model had to be called `qwen3.8-27b-q5km:latest`. The Flint download had silently stalled at 22.1/29.9 GB, so its llama.cpp startup failed. Both were fixed and the run restarted, then stopped on request before getting further.
- **Broken host:** the first several pods (Community Cloud) landed on a host where the GPU was unusable (`cuInit` unknown error). They were terminated, and the run moved to a Secure Cloud pod.

## Files

- Report: `llm-coding-bench/reports/report_round2.md`
- Raw data: `llm-coding-bench/results/qwen3.8-27b-q4km-xhigh-3090/` (complete) and `llm-coding-bench/results/qwen3.8-27b-q5km-xhigh-3090/` (3 attempts)
- Logs: `llm-coding-bench/run_a1.log`, `run_a2.log`, `pipeline.log`, `a2_setup.txt`, `b_setup.txt`

## Cost and cleanup

- Round 2 cost **$1.88** (balance $14.50 → $12.62), including the broken-host pods.
- All pods are terminated. A fresh `list-pods` shows **0 pods**, with **0 network volumes** and **0 endpoints**. Local tunnel and bench processes are stopped.
