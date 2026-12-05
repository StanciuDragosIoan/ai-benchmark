# qwen3.8-27b-3090: run notes (2026-12-04)

Run per AGENT.md with `llm-coding-bench-tasks.zip`: tasks 01-10, 3 attempts each (30 attempts),
`--backend openai --temperature 0.2 --max-tokens 32000 --timeout 600`, streaming, one attempt at a time.

| Item | Value |
|---|---|
| GPU | 1x NVIDIA GeForce RTX 3090 24 GB (Runpod Community Cloud, On-Demand, $0.22/hr), driver 580.65.06, CUDA 13.0 |
| Pod image | `runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404` (Runpod PyTorch 2.8.0 template), 30 GB container disk, 60 GB volume |
| Server | Ollama 0.40.21, llama.cpp runner |
| Server env | `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_CONTEXT_LENGTH=49152`; KV cache f16 (default); keep_alive default, model pinned with a preload |
| num_ctx | 49,152 (`ollama ps`: CONTEXT 49152, 100% GPU, 16 GB) |
| Model | `qwen3.8:27b`, id `aaee06c39dcf`, 27.3B params, **Q4_K_M**, arch qwen35; Ollama thinking levels false/low/medium/xhigh |
| Thinking | ON at server default (**medium**). `reasoning_effort` not sent. |
| Preloaded | Yes: `/api/generate` with `keep_alive: -1` before the run (UNTIL = Forever); no reload during the run |
| Thinking/answer split | Checked with `scripts/probe.py` (probe.txt): thinking arrives as `reasoning`, answer as clean `content`; no think block leaked into content |
| Sandbox | Docker on the Mac client (`llm-bench-sandbox:py312`); `bench selftest`: 12/12 references PASS |

## How it was wired

The harness and Docker sandbox ran on a Mac; the model ran on the Runpod pod. Requests went to
`http://127.0.0.1:18434/v1`, a small local pass-through relay to the pod's
`https://<pod>-11434.proxy.runpod.net`. The relay only adds a User-Agent header, because Cloudflare in front of the
Runpod proxy rejects Python-urllib with HTTP 403 (error 1010). It streams line by line. Through the relay, the probe
measured 0.6-1.1 s to first token and 87-108 tok/s. So wall times include a small network overhead (about 1 s per
request) that a local LM Studio run doesn't have.

## Result

22/30 passed. pass@1 73%, pass@3 80%, 8/10 tasks solved at least once. Median time 36.2 s, median output tokens 3,738
(thinking 2,620). Thinking ran out (`empty_content`): 0. All 30 attempts ended with `finish_reason=stop`, with no
timeouts and no safety-screen flags.

Failures are real model bugs (the reference solutions pass the same tests):
- 01_iso_duration 0/3: the parser demands units in a fixed order and rejects valid strings with skipped units (`P1D`, `PT0S`).
- 04_bugfix_intervals 0/3: `gaps()` ignores the end of the query range (`[(0, 20)]` vs `[(0, 10)]`), the same bug every time.
- 10_grid_breaks 1/3: wrong shortest-path result in 2 attempts (-1 vs 6).

## Notes

- The first 2 probe requests after loading took about 30 s to first token (a one-time warmup), so the probe was re-run
  before `bench run`. All 30 benchmark attempts ran after that.
- No manual fixes, no rescoring, no edits to tasks or harness.
- Pod time about 40 minutes, cost $0.14. The pod was terminated after the run.
