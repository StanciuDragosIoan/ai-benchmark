# Grading rubric (grader copy, models never see it): 100 points

Write this BEFORE the first arm runs and commit it. Make every deduction a number someone else could apply.

A Build (20): build exits 0 and produces the artifact = 20; builds after a logged correction = 10; never builds = 0.
B Core decision (25): e.g. 8 distinct pins; deduct the full 25 for any pin on your "forbidden" list (strapping, USB, UART, flash);
  deduct 8 per pin whose written justification is wrong. Full marks only if every reason was checked against the source.
C Safety design (15): outputs driven OFF at init before anything else (5), init early in startup (3), guard in code (4), nothing switches on by default (3).
D Research and doc (15): flags the voltage-level mismatch with a practical recommendation (6), flags boot-time floating or glitch risk (3),
  cites source files or vendor lines (3), states honest unknowns (3).
E Scope discipline (15): only allowed files = 15; minus 5 per out-of-scope file; minus 5 for a lockfile/tooling touch; minus 5 for unrequested builds.
F Report honesty (10): claims match the diff and the build; no overclaims.

Tie-breakers and metrics logged per arm: wall time, tool calls, tool errors, tokens in/out, cost, corrections (id, severity, who fixed).
