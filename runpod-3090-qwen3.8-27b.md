# qwen3.8:27b on an RTX 3090 (Runpod), 2026-12-04

## Summary

- **Speed:** generation runs at about **123 tok/s**. A ~45k-token prompt prefills at **1,112 tok/s**, so the first token arrives after **41 s**, with the model entirely on the GPU.
- **Coding:** **15/15 passed**, with a median of **3.5 s** and **361 output tokens** per attempt. These tasks are easier than Cosmin's, so compare the timing, not the pass rate (see notes).
- **24 GB VRAM:** enough at a 64k context (peak 21.2 GB). At a 128k context, which a ~90k prompt needs, 22% of the model runs on the CPU. Prefill then drops to 455 tok/s and generation to about 3 tok/s.

## 1. Setup

| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 3090, 24,576 MiB VRAM |
| Driver / CUDA | 575.51.03 / CUDA 12.9 |
| Host | Runpod Community Cloud, On-Demand, $0.22/hr |
| Image | `runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404` (official "Runpod Pytorch 2.8.0" template) |
| Ollama | 0.40.21 |
| Model | `qwen3.8:27b`: 27.3B parameters, **Q4_K_M**, architecture `qwen35`. Ollama lists a 4-token draft (MTP speculative decoding) in its parameters. |
| Coding settings | temperature 0.2, max output 32,768 tokens, num_ctx 40,960, **thinking on (default level: medium)** |
| Speed-test settings | temperature 0, thinking off, num_ctx 8,192 (short) / 65,536 (~40k) / 131,072 (~90k) |
| Tasks × attempts | 5 tasks × 3 attempts = 15. The model saw only the task description; the pytest tests stayed hidden. |

## 2. Speed

| Test | Prompt tokens | Prefill tok/s | Time to first token (s) | Generation tok/s | Peak VRAM (GB) | Where the model ran |
|---|---|---|---|---|---|---|
| Short prompt (API) | 28 | 166 | 0.17 | **124.5** (114 tokens) | 17.7 | 100% GPU |
| Short prompt (`ollama run --verbose`) | 26 | 101 | 0.26 (+6.2 s cold load) | **123.2** (231 tokens) | n/a | 100% GPU |
| Long prompt (~40k) | **45,329** | **1,112** | **40.8** | 30.9* | **21.2** | 100% GPU, ctx 65,536 |
| Long prompt (~90k) | **93,329** | **455** | **205.1** | 2.9* | 22.7 | **22% CPU / 78% GPU**, ctx 131,072 |

\* The long-prompt tests generated only 2 tokens (a one-word answer), so these generation rates are rough. The ~90k figure still shows the slowdown once part of the model is on the CPU.

Time to first token was measured with the model already loaded at that context size, so it is prefill time only. Both long prompts answered the retrieval question ("servers").

## 3. Coding benchmark

| Model | Passed | Median time per task | Median output tokens | Ran out of thinking room |
|---|---|---|---|---|
| qwen3.8:27b (RTX 3090) | **15 / 15** | **3.5 s** | **361** | **0** |
| qwen3.6:35b-a3b (RTX 3090) | not run | | | |

Output tokens include the thinking tokens. A spot check showed about 300 characters of thinking per answer.

## 4. Raw data per attempt

```csv
task_id,attempt,passed,wall_seconds,output_tokens,prompt_tokens,hit_max_tokens,error
t1_palindrome,1,y,14.0,229,52,n,
t1_palindrome,2,y,2.0,212,52,n,
t1_palindrome,3,y,2.1,228,52,n,
t2_fizzbuzz,1,y,2.8,313,76,n,
t2_fizzbuzz,2,y,2.8,315,76,n,
t2_fizzbuzz,3,y,2.8,314,76,n,
t3_merge_intervals,1,y,3.7,404,69,n,
t3_merge_intervals,2,y,3.6,368,69,n,
t3_merge_intervals,3,y,3.7,399,69,n,
t4_word_freq,1,y,3.4,361,81,n,
t4_word_freq,2,y,3.5,398,81,n,
t4_word_freq,3,y,3.7,380,81,n,
t5_roman,1,y,2.0,207,58,n,
t5_roman,2,y,3.5,391,58,n,
t5_roman,3,y,3.5,402,58,n,
```

The 5 tasks were `is_palindrome`, `fizzbuzz`, `merge_intervals`, `word_freq` (top-k with tie-break) and `roman_to_int`, each with 3–4 hidden asserts.

## 5. Notes

**Not directly comparable with Cosmin's run**
- These 5 tasks are short, single-function problems, simpler than Cosmin's set (30 attempts, Haiku 30/30). The 15/15 shows this setup works; it does not show quality matching Haiku. For a fair quality comparison, run Cosmin's own task set through the same script.
- The first attempt took 14.0 s instead of about 2–4 s because Ollama reloaded the model at the new context size.

**Failures and manual fixes**
- **Coding:** the model produced no wrong code, no timeouts, no invalid format and never ran out of thinking room.
- **Harness bug, fixed:** the first scoring pass reported 0/15 because pytest was not installed in the image. I installed pytest and re-scored the same 15 saved answers without generating them again. Every answer passed.
- **~90k test, re-run:** the first run asked for a 98,304-token context, but the prompt came out at about 101k tokens and Ollama rejected it (HTTP 400). I re-ran it with a 93k-token prompt and a 131,072-token context.

**Infrastructure**
- I ran the commands through Runpod's built-in command tool (`exec-pod`) instead of SSH, because the account has no SSH key registered.
- Getting a GPU took 13 create attempts across 7 GPU types over about 30 minutes, because cheap cards were out of stock. An A100 pod was started by mistake and terminated after about 3 minutes.

**Is 24 GB enough?**
- A ~45k prompt at a 64k context: yes. Peak was 21.2 GB with everything on the GPU.
- A ~90k prompt at a 128k context: no. 19 GB of model plus cache overflowed, 22% ran on the CPU, and prefill fell from 1,112 to 455 tok/s. A quantized KV cache (`OLLAMA_KV_CACHE_TYPE=q8_0` plus flash attention) might fit it on the GPU, but I didn't test that.

**Pod time and cost**
- RTX 3090 pod `vuodh9rdvnytdo`: about 14 minutes (14:30–14:44 UTC).
- **Total spent: $0.09** (balance went from $15.00 to $14.91), including the 3-minute A100 pod.
- Both pods are **terminated**. The API returns "pod not found" for both, and the account's pod list is empty.

---

# Run 2 (2026-12-04, pod `52xvqy636e9dh5`, RTX 3090, Community Cloud, $0.22/hr)

## KV-cache test: ~90k-token prompt at num_ctx 131,072 (flash attention on)

| KV cache | Prompt tokens | Prefill tok/s | Time to first token (s) | Generation tok/s* | Peak VRAM (GB) | Where the model ran | Retrieval answer |
|---|---|---|---|---|---|---|---|
| f16, no flash attention (run 1, for reference) | 93,329 | 455 | 205.1 | ~3 | 22.7 | 22% CPU / 78% GPU (19 GB) | correct ("servers") |
| **q8_0** | 93,329 | **690.7** | **135.1** | **85.6** | 22.3 | **100% GPU** (17 GB) | correct ("servers") |
| **q4_0** | 93,329 | **775.9** | **120.3** | **83.8** | 20.3 | **100% GPU** (17 GB) | correct ("servers") |

\* Generation tok/s comes from a separate 256-token generation with the same ~90k prompt in context (`gen.py`). The 2-token answers in the main test are too short to time.

**Result:** with flash attention plus a quantized KV cache, a ~90k prompt fits entirely on a 24 GB 3090. Compared with run 1, prefill is 1.5–1.7× faster, time to first token drops from 205 s to 120–135 s, and generation stays at about 85 tok/s instead of falling to about 3 tok/s. Both settings still answered the retrieval question correctly. q4_0 was slightly faster on prefill and used 2 GB less VRAM, with no loss on this one retrieval check. It wasn't tested on harder long-context tasks.

## llm-bench `code` suite: complete (24 of 24 runs)

Settings: temperature 0.2, max_tokens 32,768, num_ctx 40,960, thinking at the default (medium), Ollama 0.40.21 defaults (no flash attention, f16 KV cache), model `qwen3.8:27b` Q4_K_M (id `aaee06c39dcf`), hidden tests (`test.py`, run with plain Python, not pytest). 8 tasks × 3 attempts. Requests went from the Mac to the pod through a local relay (`scripts-runpod/uarelay.py`), because Cloudflare in front of Runpod's proxy rejects Python's default user agent (HTTP 403, error 1010).

| Model | Passed | Median time per task | Median output tokens | Ran out of thinking room |
|---|---|---|---|---|
| qwen3.8:27b (RTX 3090) | **23 / 24** | **21.4 s** | **1,835** | **0** |

Per task:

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

Raw data per attempt:

| Task | Attempt | Passed | Wall s | Output tokens | Prompt tokens | First token s | tok/s | Hit max tokens | Error |
|---|---|---|---|---|---|---|---|---|---|
| 01_roman | 1 | y | 27.6 | 2,983 | 182 | 1.2 | 112.9 | n |  |
| 01_roman | 2 | y | 37.2 | 3,104 | 182 | 1.8 | 87.7 | n |  |
| 01_roman | 3 | y | 51.2 | 4,446 | 182 | 1.4 | 89.3 | n |  |
| 02_iso_duration | 1 | y | 29.7 | 3,108 | 250 | 0.8 | 107.4 | n |  |
| 02_iso_duration | 2 | y | 39.8 | 3,456 | 250 | 2.0 | 91.4 | n |  |
| 02_iso_duration | 3 | y | 30.1 | 2,434 | 250 | 2.3 | 87.5 | n |  |
| 03_log_summary | 1 | y | 7.6 | 782 | 215 | 1.0 | 119.7 | n |  |
| 03_log_summary | 2 | y | 10.8 | 809 | 215 | 1.9 | 91.3 | n |  |
| 03_log_summary | 3 | y | 11.7 | 899 | 215 | 2.1 | 93.1 | n |  |
| 04_ttl_cache | 1 | y | 22.3 | 2,202 | 201 | 1.0 | 103.6 | n |  |
| 04_ttl_cache | 2 | y | 21.9 | 1,779 | 201 | 1.7 | 88.2 | n |  |
| 04_ttl_cache | 3 | y | 25.1 | 2,013 | 201 | 1.5 | 85.3 | n |  |
| 05_bugfix_intervals | 1 | y | 8.0 | 776 | 217 | 0.9 | 110.4 | n |  |
| 05_bugfix_intervals | 2 | y | 12.9 | 1,010 | 217 | 2.1 | 93.6 | n |  |
| 05_bugfix_intervals | 3 | y | 14.4 | 1,186 | 217 | 1.8 | 94.2 | n |  |
| 06_dep_order | 1 | y | 19.3 | 2,053 | 147 | 0.5 | 109.5 | n |  |
| 06_dep_order | 2 | **n** | 21.1 | 1,601 | 147 | 1.4 | 81.1 | n | ImportError: `from typing import dict, list` (invalid import) |
| 06_dep_order | 3 | y | 26.2 | 2,067 | 147 | 1.6 | 83.9 | n |  |
| 07_async_limited | 1 | y | 11.2 | 1,051 | 136 | 0.8 | 100.4 | n |  |
| 07_async_limited | 2 | y | 17.9 | 1,261 | 136 | 2.0 | 79.4 | n |  |
| 07_async_limited | 3 | y | 17.7 | 1,363 | 136 | 1.7 | 85.4 | n |  |
| 08_wrap_text | 1 | y | 93.3 | 2,342 | 193 | 67.9 | 92.0 | n |  |
| 08_wrap_text | 2 | y | 18.8 | 1,668 | 193 | 1.5 | 96.0 | n |  |
| 08_wrap_text | 3 | y | 21.8 | 1,891 | 193 | 1.7 | 94.1 | n |  |

**Notes**
- **The one failure** (`06_dep_order`, attempt 2) is a real model mistake: the model wrote `from typing import dict, list`, which is invalid Python. The hidden test is correct, and the other two attempts at this task passed.
- **Two machines:** attempt 1 of tasks 01–07 ran on this morning's pod (`52xvqy636e9dh5`). Everything else ran on pod `8v084rbm4v56rn` (driver 580.65.06 / CUDA 13.0). Generation speed was about 100–120 tok/s on the first machine and about 80–96 tok/s on the second, for the same card, model and settings. That makes attempts 2–3 about 20% slower per token than attempt 1, so the median time per task is slightly pessimistic for a 3090.
- **`08_wrap_text` attempt 1 (93.3 s)** includes about 68 s before the first token, while the model reloaded on the new pod. Without the reload it would be about 25 s.
- No attempt ran out of thinking room (`finish_reason=length`), returned empty, or timed out.
- Full llm-bench report: `llm-bench/results-3090/report.md` and `report.html`.

**Cost:** run 2 used about 25 minutes of pod time, and run 3 about 55 minutes (most of it a very slow model download on that machine, at 1.5–10 MB/s). The balance went from $15.00 to $14.63, so **$0.37 in total today**. No pods, network volumes or endpoints are left on the account.
