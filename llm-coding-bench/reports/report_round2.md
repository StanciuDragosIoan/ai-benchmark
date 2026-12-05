# LLM coding benchmark: qwen3.8-27b-3090 vs qwen3.8-27b-q4km-xhigh-3090 vs qwen3.8-27b-q5km-xhigh-3090

Report generated 2026-12-05 01:38 EEST.

## Setup

- **qwen3.8-27b-3090**: backend=openai, base_url=http://127.0.0.1:18434/v1, model=qwen3.8:27b, temperature=0.2, max_tokens=32000, timeout_s=600. Runs: 2026-12-04 21:14 EEST → 21:34 EEST.
- **qwen3.8-27b-q4km-xhigh-3090**: backend=openai, base_url=http://127.0.0.1:18434/v1, model=qwen3.8:27b, temperature=0.2, max_tokens=32000, timeout_s=600, reasoning_effort=xhigh. Runs: 2026-12-04 22:20 EEST → 01:00 EEST; 2026-12-05 01:01 EEST → 01:01 EEST; 2026-12-05 01:01 EEST → 01:01 EEST.
- **qwen3.8-27b-q5km-xhigh-3090**: backend=openai, base_url=http://127.0.0.1:18434/v1, model=qwen3.8-27b-q5km:latest, temperature=0.2, max_tokens=32000, timeout_s=600, reasoning_effort=xhigh. Runs: .
- Same prompt for every model: task text + “Reply with one Python code block containing the complete file, nothing else.”. 3 attempts per task; hidden pytest file per task; test timeout 30 s.
- Sandbox: docker llm-bench-sandbox:py312: --network none, read-only root, no home mount, 1 GiB RAM, 2 CPUs, 256 pids, non-root uid, all caps dropped; plus socket guard. Code is first screened statically (no processes, network, file writes/deletes, eval/exec); flagged code is not executed.
- pass@1 = mean over attempts; pass@3 = at least one of 3 attempts passed. Time = wall time of the model request (median). Tokens = output tokens incl. thinking (median); thinking = reasoning/thinking tokens (median).

## Overall

| Model | tasks | pass@1 | pass@3 | tasks solved ≥1× | median time | median out tokens | median thinking tokens | total out tokens |
|---|---|---|---|---|---|---|---|---|
| qwen3.8-27b-3090 | 10 | 73% | 80% | 8/10 | 36.2 s | 3,738 | 2,620 | 122,248 |
| qwen3.8-27b-q4km-xhigh-3090 | 10 | 33% | 50% | 5/10 | 353.4 s | 32,000 | 29,929 | 822,748 |
| qwen3.8-27b-q5km-xhigh-3090 | 3 | 0% | – | 0/3 | 600.0 s | 20,193 | 20,193 | 60,143 |

## Per task

| Task | qwen3.8-27b-3090 pass@1 | qwen3.8-27b-3090 pass@3 | qwen3.8-27b-3090 time | qwen3.8-27b-3090 out tok | qwen3.8-27b-3090 think tok | qwen3.8-27b-q4km-xhigh-3090 pass@1 | qwen3.8-27b-q4km-xhigh-3090 pass@3 | qwen3.8-27b-q4km-xhigh-3090 time | qwen3.8-27b-q4km-xhigh-3090 out tok | qwen3.8-27b-q4km-xhigh-3090 think tok | qwen3.8-27b-q5km-xhigh-3090 pass@1 | qwen3.8-27b-q5km-xhigh-3090 pass@3 | qwen3.8-27b-q5km-xhigh-3090 time | qwen3.8-27b-q5km-xhigh-3090 out tok | qwen3.8-27b-q5km-xhigh-3090 think tok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01_iso_duration | 0/3 | 0% | 56.8 s | 5,882 | 4,153 | 0/3 | 0% | 322.8 s | 29,460 | 29,460 | 0/1 | – | 600.1 s | 20,193 | 20,193 |
| 02_log_parse | 3/3 | 100% | 46.1 s | 5,107 | 3,628 | 0/3 | 0% | 379.9 s | 32,000 | 30,091 | 0/1 | – | 600.0 s | 19,741 | 19,741 |
| 03_lru_ttl_cache | 3/3 | 100% | 33.9 s | 3,601 | 2,530 | 0/3 | 0% | 398.2 s | 32,000 | 30,319 | 0/1 | – | 600.0 s | 20,209 | 20,209 |
| 04_bugfix_intervals | 0/3 | 0% | 22.0 s | 2,320 | 1,726 | 2/3 | 100% | 221.7 s | 21,013 | 19,322 | – | – | – | – | – |
| 05_refactor_invoice | 3/3 | 100% | 19.6 s | 2,026 | 1,513 | 2/3 | 100% | 289.4 s | 25,633 | 23,839 | – | – | – | – | – |
| 06_cli_count | 3/3 | 100% | 29.4 s | 3,160 | 2,178 | 2/3 | 100% | 324.4 s | 31,817 | 29,298 | – | – | – | – | – |
| 07_async_limited | 3/3 | 100% | 38.5 s | 3,875 | 3,293 | 0/3 | 0% | 404.0 s | 32,000 | 30,451 | – | – | – | – | – |
| 08_dep_resolver | 3/3 | 100% | 60.5 s | 6,396 | 5,154 | 0/3 | 0% | 341.8 s | 32,000 | 30,594 | – | – | – | – | – |
| 09_interval_queries | 3/3 | 100% | 54.0 s | 5,233 | 4,426 | 2/3 | 100% | 224.3 s | 18,068 | 16,315 | – | – | – | – | – |
| 10_grid_breaks | 1/3 | 100% | 22.1 s | 2,077 | 1,359 | 2/3 | 100% | 359.8 s | 27,743 | 25,086 | – | – | – | – | – |

## Failures (one line per failed attempt)

### qwen3.8-27b-3090 (8 failed of 30)

- 01_iso_duration a1: 9/38 tests failed: `test_valid[PT0S-0]`, `test_valid[P1D-86400]`, `test_valid[P1W-604800]`, `test_valid[PT1.5S-1.5]` (+5 more). First error: `ValueError: Units out of order: expected 'H', got 'S'`
- 01_iso_duration a2: 9/38 tests failed: `test_valid[PT0S-0]`, `test_valid[P1D-86400]`, `test_valid[P1W-604800]`, `test_valid[PT1.5S-1.5]` (+5 more). First error: `ValueError: Expected 'H' after number`
- 01_iso_duration a3: 14/38 tests failed: `test_valid[PT0S-0]`, `test_valid[P1D-86400]`, `test_valid[PT1H30M-5400]`, `test_valid[P1W-604800]` (+10 more). First error: `ValueError: could not convert string to float: '0S'`
- 04_bugfix_intervals a1: 1/13 tests failed: `test_gaps_outside_range`. First error: `assert [(0, 20)] == [(0, 10)]`
- 04_bugfix_intervals a2: 1/13 tests failed: `test_gaps_outside_range`. First error: `assert [(0, 20)] == [(0, 10)]`
- 04_bugfix_intervals a3: 1/13 tests failed: `test_gaps_outside_range`. First error: `assert [(0, 20)] == [(0, 10)]`
- 10_grid_breaks a2: 2/7 tests failed: `test_detour_vs_break`, `test_random_against_brute`. First error: `AssertionError: assert -1 == 6`
- 10_grid_breaks a3: 2/7 tests failed: `test_detour_vs_break`, `test_random_against_brute`. First error: `AssertionError: assert -1 == 6`

### qwen3.8-27b-q4km-xhigh-3090 (20 failed of 30)

- 01_iso_duration a1: empty content (budget used up while thinking)
- 01_iso_duration a2: empty content (budget used up while thinking)
- 01_iso_duration a3: empty content (budget used up while thinking)
- 02_log_parse a1: empty content (budget used up while thinking)
- 02_log_parse a2: empty content (budget used up while thinking)
- 02_log_parse a3: empty content (budget used up while thinking)
- 03_lru_ttl_cache a1: empty content (budget used up while thinking)
- 03_lru_ttl_cache a2: empty content (budget used up while thinking)
- 03_lru_ttl_cache a3: empty content (budget used up while thinking)
- 04_bugfix_intervals a2: empty content (budget used up while thinking)
- 05_refactor_invoice a2: empty content (budget used up while thinking)
- 06_cli_count a3: empty content (budget used up while thinking)
- 07_async_limited a1: empty content (budget used up while thinking)
- 07_async_limited a2: empty content (budget used up while thinking)
- 07_async_limited a3: empty content (budget used up while thinking)
- 08_dep_resolver a1: empty content (budget used up while thinking)
- 08_dep_resolver a2: empty content (budget used up while thinking)
- 08_dep_resolver a3: empty content (budget used up while thinking)
- 09_interval_queries a1: 2/7 tests failed: `test_count_small`, `test_random_against_brute`. First error: `assert [0, 1, 2, 2, 3, 2, ...] == [0, 1, 2, 2, 2, 1, ...]`
- 10_grid_breaks a2: no code block in reply

### qwen3.8-27b-q5km-xhigh-3090 (3 failed of 3)

- 01_iso_duration a1: request timed out (600s)
- 02_log_parse a1: request timed out (600s)
- 03_lru_ttl_cache a1: request timed out (600s)
