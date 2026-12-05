# qwen3.8:27b on an RTX 3090: results

Tested on 2026-12-04 so the numbers can be compared with Cosmin's Mac and Claude Haiku runs. The full log, including how each number was measured, is in [runpod-3090-qwen3.8-27b.md](runpod-3090-qwen3.8-27b.md).

## Headline

- **Coding (Cosmin's llm-bench `code` suite):** 23/24 passed, median 21.4 s and 1,835 output tokens per attempt. Thinking never ran out of room.
- **Speed:** about 123 tok/s generation. A 45k-token prompt prefills at 1,112 tok/s, so the first token arrives after 41 s.
- **Long context on 24 GB:** a 93k-token prompt fits entirely on the GPU only when flash attention and a quantized KV cache are on. With the defaults, 22% of the model runs on the CPU and generation drops to about 3 tok/s.

## Setup

| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 3090, 24 GB VRAM (Runpod Community Cloud, $0.22/hr) |
| Server | Ollama 0.40.21 |
| Model | `qwen3.8:27b`, 27.3B parameters, Q4_K_M (id `aaee06c39dcf`) |
| Coding settings | temperature 0.2, max output 32,768 tokens, num_ctx 40,960, thinking at the default level (medium), tests hidden from the model |

## Speed

| Test | Prompt tokens | Prefill tok/s | Time to first token | Generation tok/s | Peak VRAM | Where it ran |
|---|---|---|---|---|---|---|
| Short prompt | 28 | 166 | 0.17 s | **124.5** | 17.7 GB | 100% GPU |
| ~40k prompt, ctx 65,536 | 45,329 | **1,112** | **40.8 s** | n/a* | **21.2 GB** | 100% GPU |
| ~90k prompt, ctx 131,072, defaults (f16 KV cache) | 93,329 | 455 | 205.1 s | ~3 | 22.7 GB | 22% CPU / 78% GPU |
| ~90k prompt, flash attention + **q8_0** KV cache | 93,329 | 690.7 | 135.1 s | 85.6 | 22.3 GB | 100% GPU |
| ~90k prompt, flash attention + **q4_0** KV cache | 93,329 | **775.9** | **120.3 s** | 83.8 | 20.3 GB | 100% GPU |

\* The ~40k test generated only a one-word answer, which is too short to time.

The model gave the correct answer to the retrieval question ("servers") in every long-prompt run. Time to first token is prefill time only, with the model already loaded.

## Coding: llm-bench `code` suite (8 tasks × 3 attempts)

| Model | Passed | Median time per task | Median output tokens | Ran out of thinking room |
|---|---|---|---|---|
| qwen3.8:27b (RTX 3090) | **23 / 24** | **21.4 s** | **1,835** | **0** |

| Task | Passed | Median s | Median output tokens |
|---|---|---|---|
| 01_roman | 3/3 | 37.2 | 3,104 |
| 02_iso_duration | 3/3 | 30.1 | 3,108 |
| 03_log_summary | 3/3 | 10.8 | 809 |
| 04_ttl_cache | 3/3 | 22.3 | 2,013 |
| 05_bugfix_intervals | 3/3 | 12.9 | 1,010 |
| 06_dep_order | 2/3 | 21.1 | 2,053 |
| 07_async_limited | 3/3 | 17.7 | 1,261 |
| 08_wrap_text | 3/3 | 21.8 | 1,891 |

Output tokens include thinking tokens. Results for each attempt are in [runpod-3090-qwen3.8-27b.md](runpod-3090-qwen3.8-27b.md) and in [llm-bench/results-3090/](llm-bench/results-3090/).

**The one failure** (`06_dep_order`, attempt 2) was the model's mistake: it wrote `from typing import dict, list`, which fails on import. The hidden test is correct.

## Coding: llm-coding-bench (Cosmin's 30-attempt benchmark, tasks 01-10 × 3)

Run per Cosmin's AGENT.md: Ollama 0.40.21, `OLLAMA_FLASH_ATTENTION=1`, num_ctx 49,152, model preloaded, thinking at the default level (medium). Full notes and raw data are in `llm-coding-bench/qwen3.8-27b-3090-results.zip`.

| Label | Model | Where / runtime | Quant | Passed | Median time | Median out tokens | Thinking ran out |
|---|---|---|---|---|---|---|---|
| haiku-5-5 | claude-haiku-5-5 | Claude Code CLI | hosted | 30/30 | 10.8 s | 2,354 | 0 |
| flint-mac-q5kxl | Flint 40B-A2.5B | Mac M4 Pro, LM Studio | UD-Q5_K_XL | 28/30 | 142.8 s | 7,236 | 0 (1 timeout) |
| flint-openrouter | Flint 40B-A2.5B | OpenRouter | provider's | 24/30 | 70.5 s | 8,877 | 2 |
| **qwen3.8-27b-3090** | **qwen3.8:27b** | **RTX 3090, Ollama** | **Q4_K_M** | **22/30** | **36.2 s** | **3,738** | **0** |
| qwen3.6-35b-a3b | Qwen3.6-35B-A3B | Mac M4 Pro, LM Studio | MLX 4-bit | 12/30 | 250.3 s | 17,725 | 12 |

pass@1 73%, pass@3 80%, 8 of 10 tasks solved at least once. Failures: `01_iso_duration` 0/3 (the parser demands units in a fixed order), `04_bugfix_intervals` 0/3 (the same `gaps()` range bug each time) and `10_grid_breaks` 1/3.

## Caveats

- The suite ran on two 3090 pods. One generated at about 100–120 tok/s and the other at about 80–96 tok/s, so the median time is slightly pessimistic for a 3090.
- `08_wrap_text` attempt 1 took 93 s, including about 68 s for the model to load on the new pod.
- An earlier run on 5 simpler tasks of my own scored 15/15 with a median of 3.5 s. Those tasks are too easy to compare against Haiku.

## Open questions for Cosmin

1. Answered by AGENT.md: tasks 01-10 × 3. That run is now done (22/30).
2. Which thinking setting did qwen use on the Mac? This run used Ollama's default (medium).
3. Does "time per task" mean wall-clock time, including prefill and model load, or generation only?
4. Which quantization, server, num_ctx and max output tokens did you use on the Mac?
5. Which Haiku model ID did you use, with extended thinking on or off, and what thinking budget?
6. How did you count "ran out of thinking room": hitting the max-token limit, or an empty final answer?
7. What was in your ~92k-token prompt, what question did it ask, and which context size and KV cache type did you use?

## Cost

$0.51 in total across all runs ($0.37 earlier, $0.14 for llm-coding-bench). All pods are terminated, and no resources are left on the Runpod account.
