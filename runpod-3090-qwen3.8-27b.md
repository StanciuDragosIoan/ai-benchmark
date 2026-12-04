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

## llm-bench `code` suite: stopped partway (7 of 24 runs)

Settings: temperature 0.2, max_tokens 32,768, num_ctx 40,960, thinking at the default (medium), Ollama defaults (no flash attention, f16 KV cache), hidden tests (`test.py`). Requests went from the Mac to the pod through a local relay, because Cloudflare in front of Runpod's proxy rejects Python's default user agent (HTTP 403, error 1010).

| Model | Passed | Median time per task | Median output tokens | Ran out of thinking room |
|---|---|---|---|---|
| qwen3.8:27b (RTX 3090) | **7 / 7** done (of 24 planned) | **19.3 s** | **2,053** | 0 |

| Task | Attempt | Passed | Wall s | Output tokens | tok/s |
|---|---|---|---|---|---|
| 01_roman | 1 | y | 27.6 | 2,983 | 112.9 |
| 02_iso_duration | 1 | y | 29.7 | 3,108 | 107.4 |
| 03_log_summary | 1 | y | 7.6 | 782 | 119.7 |
| 04_ttl_cache | 1 | y | 22.3 | 2,202 | 103.6 |
| 05_bugfix_intervals | 1 | y | 8.0 | 776 | 110.4 |
| 06_dep_order | 1 | y | 19.3 | 2,053 | 109.5 |
| 07_async_limited | 1 | y | 11.2 | 1,051 | 100.4 |

I stopped the run on request before attempt 1 of `08_wrap_text` and before attempts 2–3 of every task. Finished runs are kept in `llm-bench/results-3090/`, and `llmbench run` skips them, so a rerun with the same command picks up where this one stopped:

```sh
cd llm-bench
python3 -I ./llmbench run --models models.relay.yaml --model qwen3.8-27b-3090 --suite code --repeats 3 --results results-3090
python3 -I ./llmbench report --results results-3090
```

To resume, start a new pod and Ollama setup first, then point `base_url` in `models.relay.yaml` at it (directly, or through `uarelay.py` if Cloudflare blocks the request again). The old pod address in `models.runpod.yaml` no longer works.

**Cost:** pod time was about 25 minutes. The balance went from $14.91 to $14.81 ($0.10 for this run, $0.19 in total today). No pods, network volumes or endpoints are left on the account.
