"""bench CLI: selftest | run | report."""

import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from bench import safety, sandbox
from bench.backends import ClaudeCLIBackend, InfraError, OpenAIBackend

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "tasks"
TZ = ZoneInfo("Europe/Bucharest")
SUFFIX = "\n\nReply with one Python code block containing the complete file, nothing else."


def now():
    return datetime.now(TZ)


def list_tasks(selector):
    tasks = sorted(p for p in TASKS.iterdir() if (p / "prompt.md").exists())
    if not selector:
        return tasks
    wanted = set()
    for part in selector.split(","):
        if "-" in part:
            a, b = part.split("-")
            wanted.update(f"{i:02d}" for i in range(int(a), int(b) + 1))
        else:
            wanted.add(f"{int(part):02d}")
    return [t for t in tasks if t.name[:2] in wanted]


def build_prompt(task):
    return (task / "prompt.md").read_text().rstrip() + SUFFIX


def cmd_selftest(args):
    ok = True
    for task in list_tasks(args.tasks):
        res = score((task / "reference.py").read_text(), task, args.test_timeout)
        mark = "PASS" if res["passed"] else "FAIL"
        print(f"{mark} {task.name}: {res['n_tests']} tests, {res.get('test_s')}s {res.get('safety_flags') or ''}")
        if not res["passed"]:
            ok = False
            print(res["reason"], res["failed_tests"], res["output_tail"][-800:], sep="\n")
    print("sandbox:", sandbox.SANDBOX_MODE)
    return 0 if ok else 1


def score(code, task, test_timeout, allow_flagged=False):
    flags = safety.screen(code)
    if flags and not allow_flagged:
        return {"passed": False, "reason": "not executed: flagged by safety screen (needs manual review)",
                "failed_tests": [], "n_tests": 0, "safety_flags": flags}
    res = sandbox.run_tests(code, str(task), timeout=test_timeout)
    return {**res, "safety_flags": flags, "manually_allowed": bool(flags)}


def cmd_rescore(args):
    """Re-run the hidden tests on stored responses (after test fixes or manual safety review)."""
    out = ROOT / "results" / args.label
    log = out / "attempts.jsonl"
    allow = set(args.allow.split(",")) if args.allow else set()
    recs = [json.loads(line) for line in log.read_text().splitlines()]
    for rec in recs:
        key = f"{rec['task']}:{rec['attempt']}"
        if args.only and rec["task"][:2] not in list_tasks_ids(args.only):
            continue
        if rec["status"] != "ok":
            continue
        code = sandbox.extract_code((out / "responses" / f"{rec['task']}__a{rec['attempt']}.md").read_text())
        if code is None:
            continue
        for k in ("reason", "failed_tests", "n_tests", "test_s", "output_tail", "safety_flags", "manually_allowed"):
            rec.pop(k, None)
        rec.update(score(code, TASKS / rec["task"], args.test_timeout, allow_flagged=key in allow))
        print(f"{key}: {'PASS' if rec['passed'] else 'FAIL (' + rec['reason'] + ')'}")
    log.write_text("".join(json.dumps(r) + "\n" for r in recs))
    return 0


def list_tasks_ids(selector):
    return {t.name[:2] for t in list_tasks(selector)}


def make_backend(args):
    if args.backend == "openai":
        sampling = {"top_p": args.top_p, "top_k": args.top_k, "min_p": args.min_p,
                    "presence_penalty": args.presence_penalty, "repeat_penalty": args.repeat_penalty,
                    "reasoning_effort": args.reasoning_effort}
        return OpenAIBackend(args.base_url, args.model, args.temperature, args.max_tokens, args.timeout, sampling)
    return ClaudeCLIBackend(args.model, args.timeout)


def cmd_run(args):
    backend = make_backend(args)
    backend.check()
    tasks = list_tasks(args.tasks)
    out = ROOT / "results" / args.label
    (out / "responses").mkdir(parents=True, exist_ok=True)
    log = out / "attempts.jsonl"
    done = set()
    if log.exists():
        for line in log.read_text().splitlines():
            r = json.loads(line)
            done.add((r["task"], r["attempt"]))
    meta_path = out / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {
        "label": args.label, "created": now().isoformat(), "sessions": []}
    meta.update({"config": backend.describe(), "attempts_per_task": args.attempts,
                 "test_timeout_s": args.test_timeout, "sandbox": sandbox.SANDBOX_MODE,
                 "prompt_suffix": SUFFIX.strip(), "host": platform.node()})
    session = {"started": now().isoformat(), "ended": None, "stopped_reason": None}
    meta["sessions"].append(session)
    meta_path.write_text(json.dumps(meta, indent=2))
    stop_at = None
    if args.stop_at:
        h, m = map(int, args.stop_at.split(":"))
        stop_at = now().replace(hour=h, minute=m, second=0, microsecond=0)
    todo = [(a, t) for a in range(1, args.attempts + 1) for t in tasks if (t.name, a) not in done]
    print(f"[{now():%H:%M:%S}] {args.label}: {len(todo)} attempts to run ({len(done)} already done)", flush=True)
    try:
        for i, (attempt, task) in enumerate(todo, 1):
            if stop_at and now() >= stop_at:
                session["stopped_reason"] = f"--stop-at {args.stop_at} reached"
                print(f"[{now():%H:%M:%S}] stop-at reached, stopping", flush=True)
                break
            started = now()
            try:
                resp = backend.complete(build_prompt(task))
            except InfraError as e:
                print(f"[{now():%H:%M:%S}] infra error, retrying in 30s: {e}", flush=True)
                time.sleep(30)
                resp = backend.complete(build_prompt(task))
            (out / "responses" / f"{task.name}__a{attempt}.md").write_text(resp.get("content") or "")
            if resp.get("reasoning_text"):
                (out / "responses" / f"{task.name}__a{attempt}.reasoning.md").write_text(resp["reasoning_text"])
            code = sandbox.extract_code(resp.get("content"))
            if resp["status"] != "ok":
                test = {"passed": False, "reason": {"timeout": f"request timed out ({args.timeout}s)",
                                                    "empty_content": "empty content (budget used up while thinking)"}
                        .get(resp["status"], resp["status"]), "failed_tests": [], "n_tests": 0}
            elif code is None:
                test = {"passed": False, "reason": "no code block in reply", "failed_tests": [], "n_tests": 0}
            else:
                test = score(code, task, args.test_timeout)
            rec = {"task": task.name, "attempt": attempt, "started": started.isoformat(),
                   **{k: v for k, v in resp.items() if k not in ("content", "reasoning_text")}, **test}
            with log.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            mark = "PASS" if test["passed"] else f"FAIL ({test['reason']})"
            print(f"[{now():%H:%M:%S}] {i}/{len(todo)} {task.name} a{attempt}: {mark} "
                  f"{resp['wall_s']}s out={resp.get('output_tokens')} think={resp.get('reasoning_tokens')}", flush=True)
        else:
            session["stopped_reason"] = "completed"
    except (InfraError, KeyboardInterrupt) as e:
        session["stopped_reason"] = f"aborted: {e!r}"
        print(f"[{now():%H:%M:%S}] aborted: {e!r}", flush=True)
        return 1
    finally:
        session["ended"] = now().isoformat()
        meta_path.write_text(json.dumps(meta, indent=2))
    return 0


def cmd_report(args):
    from bench.report import render
    text = render([Path(p) for p in args.runs], verdict=Path(args.verdict) if args.verdict else None)
    if args.output:
        Path(args.output).write_text(text)
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="bench", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("selftest", help="run every task's reference.py against its hidden tests")
    s.add_argument("--tasks", help="e.g. 01-10 or 1,3,5 (default: all)")
    s.add_argument("--test-timeout", type=int, default=30)
    s.set_defaults(func=cmd_selftest)

    r = sub.add_parser("run", help="run a model over the tasks (resumable)")
    r.add_argument("--label", required=True, help="results/<label>/")
    r.add_argument("--backend", choices=["openai", "claude"], required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--base-url", help="OpenAI-compatible base URL, e.g. http://host:1234/v1")
    r.add_argument("--tasks", help="e.g. 01-10 or 1,3,5 (default: all)")
    r.add_argument("--attempts", type=int, default=3)
    r.add_argument("--temperature", type=float, default=0.2)
    r.add_argument("--max-tokens", type=int, default=32000)
    r.add_argument("--top-p", type=float)
    r.add_argument("--top-k", type=int)
    r.add_argument("--min-p", type=float)
    r.add_argument("--presence-penalty", type=float)
    r.add_argument("--repeat-penalty", type=float, help="llama.cpp/LM Studio extension")
    r.add_argument("--reasoning-effort", default=None, help="sent as reasoning_effort (e.g. low, none)")
    r.add_argument("--timeout", type=int, default=600, help="per request, seconds")
    r.add_argument("--test-timeout", type=int, default=30)
    r.add_argument("--stop-at", help="HH:MM Europe/Bucharest; do not start attempts after this")
    r.set_defaults(func=cmd_run)

    c = sub.add_parser("rescore", help="re-run hidden tests on stored responses")
    c.add_argument("--label", required=True)
    c.add_argument("--only", help="task selector, e.g. 01-10")
    c.add_argument("--allow", help="task:attempt list cleared by manual safety review, e.g. 06_cli_count:2")
    c.add_argument("--test-timeout", type=int, default=30)
    c.set_defaults(func=cmd_rescore)

    g = sub.add_parser("report", help="markdown report from one or more results dirs")
    g.add_argument("runs", nargs="+")
    g.add_argument("-o", "--output")
    g.add_argument("--verdict", help="markdown file appended as the verdict section")
    g.set_defaults(func=cmd_report)

    args = p.parse_args(argv)
    if getattr(args, "backend", None) == "openai" and not args.base_url:
        p.error("--base-url is required for --backend openai")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
