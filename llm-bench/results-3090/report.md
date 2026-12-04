# llmbench report

24 runs, 1 models.

| Model | Suite | Pass | Rate | Wall s (med) | Steps | Calls | Failed calls | Tok in | Tok out | tok/s | Cost $ | Timeouts | Empty | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3.8-27b-3090 | code | 23/24 | 96% | 21.4 | - | - | 0 | 193 | 1928 | 92.5 | - | 0 | 0 | 0 |

## Per task (passes/runs)

| Suite/task | qwen3.8-27b-3090 |
|---|---|
| code/01_roman | 3/3 |
| code/02_iso_duration | 3/3 |
| code/03_log_summary | 3/3 |
| code/04_ttl_cache | 3/3 |
| code/05_bugfix_intervals | 3/3 |
| code/06_dep_order | 2/3 |
| code/07_async_limited | 3/3 |
| code/08_wrap_text | 3/3 |

## Models

| Model | Kind | Model id | Context | Effort | Quant | Params total/active (B) | Hardware | Server |
|---|---|---|---|---|---|---|---|---|
| qwen3.8-27b-3090 | openai | qwen3.8:27b | 40960 | - | Q4_K_M | 27.3/- | 1x RTX 3090 24 GB (Runpod Community Cloud) | Ollama, thinking default (medium), flash attention off, KV cache f16 (defaults, same as the first run) |

## Caveats

- tok/s: single-shot suites use streaming decode speed; agent suites divide output tokens by total API time (includes prompt processing). Compare tok/s only within the same suite kind and the same hardware.
