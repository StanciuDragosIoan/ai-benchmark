# Method: fair comparisons

A benchmark number is only worth what the setup behind it is worth. These rules come from runs where we got it wrong first.

## Before the run
1. **Same prompt, same starting point.** Every arm gets the identical prompt text and the same base commit (agent tasks start from the
   same fixture folder, a fresh copy each run). If you change a prompt, rerun every arm.
2. **Write the rubric first.** For open-ended jobs (`templates/same-prompt`), write and commit the grading sheet before any arm runs.
   Never tune the rubric after seeing outputs; if you must, log it as a correction and say which arms it touches.
3. **Hidden tests stay hidden.** The model sees the prompt and the visible tests, never `test.py`, `hidden/` or `solution/`.
4. **Record the configuration**, not just the model name: quant, parameter count (total and active), context, thinking/effort setting,
   max tokens, temperature, server and version, hardware. `models.yaml` carries these fields and the report prints them.
5. **Change one thing per stage.** Baseline first, then one change (a plan-first prompt, a repo map, a different quant, a larger context),
   same tasks. Otherwise you cannot say what helped.
6. **Run `llmbench selftest`.** It proves each task is passable (reference passes) and not trivially passed (a stub fails).

## During the run
7. **One model at a time, `--max-parallel 1`.** Parallel runs skew timings and trip free-tier limits (a sustained 4 parallel runs
   blocked every free model for 25+ minutes in our tests). Load tests are a separate, explicit step: `llmbench conc`.
8. **Quiet hardware.** Local models run fans and GPUs hard. Run long sweeps when nobody is sleeping nearby, or cap them with a task list.
9. **Thinking budget.** A thinking model can spend the whole `max_tokens` on reasoning and return an empty answer. The report counts these
   as `empty`, not as wrong answers: raise `max_tokens` (or lower the effort) and rerun before judging the model.
10. **Stop on rate limits.** The runner stops a model after a rate/usage-limit error instead of hammering it. Wait, then rerun: finished runs are kept.
11. **Untrusted code.** Single-shot code is AST-screened (no subprocess, network, eval, file deletion) and run in a temp dir with a timeout,
    but that is not a sandbox. Agent runs execute model-chosen shell commands with your rights: use a container or throwaway VM.

## Reading results
12. **Repeats.** Models are not deterministic. Use at least 3 repeats per task before you rank anything; with one run per arm,
    a 1-task gap is noise. The report warns when any cell has fewer than 3.
13. **Compare like with like.** tok/s means different things across suites (see the report caveat) and across hardware.
    Cloud and local models differ in load and queueing; do not compare wall time across them as if it were model speed.
14. **Look at process, not only pass/fail.** Failed tool calls, repeated identical calls, steps, and timeouts say a lot about a model.
    Typical findings: edit calls with a missing `filePath`, repeating a denied call, backgrounding a server and getting killed.
15. **Final-message format is its own failure mode.** Models often do the work, then repeat or summarise after the last tool call and break
    an exact-format instruction (`a4_final_message_format`). Count it, but say so: it is instruction-following, not coding.
16. **Check the failures by hand** at least once per model before trusting an aggregate: a wrong hidden test or checker punishes everyone.
    Fix it, then `llmbench score` re-scores stored runs without calling the model again.
17. **Say what you did not measure.** Single-turn tasks are not whole-project work; synthetic tasks are not your codebase.
    Add a task from your own code (see `docs/ADDING_TASKS.md`) before deciding anything that matters.

## One run per arm
When a job is too big to repeat (a real feature, hours of wall time), one run per arm is fine as a hint. Report it as a hint:
give the scores and the corrections, and do not write "A beats B". Corrections made by a human or reviewer go in the ledger.
