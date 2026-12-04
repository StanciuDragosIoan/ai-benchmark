# Same prompt, one run per arm (template)

Use this when the task is too big or too open for hidden unit tests: a real feature, a research-plus-code job,
a hardware or infrastructure change. Every arm (model, agent, setup) gets the identical prompt and the same
starting commit. A person (or a reviewer model that never saw the arms' names) grades against a rubric that was
written and committed BEFORE any arm ran.

## Steps

1. Copy this folder to `runs/<date>-<topic>/` (or to `private/` if the task is not shareable).
2. Fill `task.md`. Paste any vendor/spec text into it: arms get no web access, so the prompt is the only source.
3. Fill `rubric.md` (100 points, categories A-F, concrete deductions). Commit it. Only then start arms.
   Models never see the rubric. If you must change it later, log the change in `ledger.md` under Corrections.
4. For each arm: a fresh worktree from the same base commit, same prompt file, same time cap, same tool permissions.
   Record the arm's config in `ledger.md` (model, quant, context, effort, agent, version).
5. Run each arm once (or more: see METHOD.md). One run per arm is a hint, not a ranking; say so in the write-up.
6. Grade: build/tests first (objective), then the rubric. Log every correction a human or reviewer had to make
   (id, severity, who fixed it). Fill the metrics rows (wall time, tool calls and errors, tokens, cost).
7. Write the verdict: scores, the corrections, one paragraph on what each arm got wrong, caveats.

## Files

- `task.md`: the prompt every arm receives, verbatim.
- `rubric.md`: grading sheet, written before runs.
- `ledger.md`: one table per run plus the Corrections section.

`llmbench` does not run this kind of job for you; it records nothing here. You can still measure the arms with
`opencode run --format json` or `claude -p --output-format stream-json` and paste the numbers into the ledger.
