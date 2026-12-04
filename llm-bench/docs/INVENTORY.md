# Inventory: where the tests in this repo come from

The maintainer collected model tests from several private projects. This public list has no paths or project names.
"ported" means a synthetic or generalized equivalent ships in `suites/`; "private" means it depends on real data and is kept out
of the shared tree; "left" means not ported yet (good candidates for contributions).

| Origin (generic) | What it measures | Status |
|---|---|---|
| Agentic mini-bench through the opencode CLI (5 tasks) | steps, tool calls, failed calls, tokens, tok/s, free-tier limits | ported: `suites/agent` a1-a5 (CAD-export task left: needs a CAD library) |
| Local-model quick tests (concurrency, quick probes, stats, staged method) | throughput under parallel load, JSON/tool/reasoning/language probes, change-one-thing method | ported: `llmbench conc`, `suites/quick`, `docs/METHOD.md` |
| Standalone coding bench (12 Python tasks, hidden tests, safety screen, docker sandbox) | single-shot code correctness | ported: `suites/code` (8 tasks, rewritten), AST screen; 2 harder tasks and the docker sandbox left |
| Hard agentic jobs with hidden checks (3 jobs) | multi-file implementation under a sandbox | left |
| Voice orchestrator scenario lab (16 + 17 hard + 3 long scenarios) | tool calls, reply shape, honesty, multi-turn | ported: 12 single-turn synthetic scenarios in `suites/voice`; multi-turn sets left; stored runs private |
| Voice summary card bench | quality of spoken summaries over real sessions | private (real session content) |
| Message tiering eval | classification against human labels | private (real mail); method ported as `suites/labeling` with synthetic messages |
| Vision describe/find eval on screenshots | UI element finding | private (screenshots); images unsupported so far |
| Same-prompt hardware/firmware job with rubric and ledger | open-ended job graded by a pre-written rubric | private (the real task); generalized as `templates/same-prompt` |
| Single real jobs through opencode | one-off review of agent output | private |

To add your own private tests: put them in `private/suites/<suite>/` using the same format; `private/` is gitignored and the CLI picks it up automatically.
