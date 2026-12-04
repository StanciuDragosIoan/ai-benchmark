# Ledger: <topic>   start <date>

Base commit: `<sha>` (identical for every arm). Prompt file hash: `<sha256 of task.md>`. Rubric committed at: `<sha>` (before the first arm).

| Item | Arm A (model + agent + setup) | Arm B (model + agent + setup) |
|---|---|---|
| Model / quant / context / effort | | |
| Agent / version | | |
| Time cap | | |
| Wall time | | |
| Tool calls / failed calls | | |
| Tokens in / out | | |
| Cost (USD, if priced) | | |
| Build result | | |
| A Build (20) | | |
| B Core decision (25) | | |
| C Safety design (15) | | |
| D Research and doc (15) | | |
| E Scope discipline (15) | | |
| F Report honesty (10) | | |
| **Total (100)** | | |
| Runs of this arm | 1 | 1 |

## Corrections
Every time a human or reviewer fixed, re-ran or overrode something, one row. Also log any change to the rubric or prompt
after the first arm started (and then say which arms it affects).

| id | arm | what was wrong | severity (low/med/high) | who fixed it | points effect |
|---|---|---|---|---|---|

## Verdict
One paragraph per arm: what it did well, what it got wrong. Then the caveat: one run per arm is a hint, not a ranking.
