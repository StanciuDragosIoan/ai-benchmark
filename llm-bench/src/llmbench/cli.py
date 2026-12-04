"""llmbench command line: list, run, score, report, selftest, conc."""
import argparse
import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import __version__, client, report, runner, score
from .config import default_suite_dirs, load_models, load_tasks

CONC_PROMPTS = ["Write a Python function that checks if a string is a palindrome, ignoring case and spaces. Code only.",
                "Write a Python function that returns the n-th Fibonacci number iteratively. Code only.",
                "Write a Python function that flattens a nested list of arbitrary depth. Code only."]


def _suites(args):
    return load_tasks(default_suite_dirs(args.suites))


def _select(suites, suite_arg, task_arg):
    want_suites = None if suite_arg in (None, "all") else set(suite_arg.split(","))
    want_tasks = set(task_arg.split(",")) if task_arg else None
    out = []
    for sname, s in suites.items():
        if want_suites and sname not in want_suites:
            continue
        for tid, t in s["tasks"].items():
            if want_tasks and tid not in want_tasks:
                continue
            out.append(t)
    return out


def cmd_list(args):
    suites = _suites(args)
    for sname, s in suites.items():
        print(f"{sname} [{s['meta'].get('kind', 'code')}] {len(s['tasks'])} tasks: {s['meta'].get('title', '')}")
        for tid, t in s["tasks"].items():
            print(f"    {tid}  {t.get('title', '')}")
    if args.models:
        print("\nmodels:")
        for name, m in load_models(args.models).items():
            n = m["notes"]
            print(f"    {name}  kind={m['kind']} model={m['model'] or m['opencode_model'] or m['claude_model']} quant={n.get('quant', '-')} ctx={m['context'] or '-'}")
    return 0


def cmd_run(args):
    models = load_models(args.models)
    names = list(models) if args.model in (None, "all") else args.model.split(",")
    missing = [n for n in names if n not in models]
    if missing:
        print("unknown model(s): " + ", ".join(missing), file=sys.stderr)
        return 2
    tasks = _select(_suites(args), args.suite, args.tasks)
    if not tasks:
        print("no tasks selected (llmbench list shows them)", file=sys.stderr)
        return 2
    n = len(names) * len(tasks) * args.repeats
    print(f"plan: {len(names)} model(s) x {len(tasks)} task(s) x {args.repeats} repeat(s) = {n} runs, max-parallel {args.max_parallel}, results in {args.results}")
    if args.repeats < 3:
        print("note: fewer than 3 repeats: treat the result as a hint, not a ranking.")
    if args.dry_run:
        for t in tasks:
            print(f"  {t['suite']}/{t['id']} ({t['kind']})")
        return 0
    if any(t["kind"] == "agent" for t in tasks):
        print("note: agent runs execute model-chosen shell commands on this machine. Use a container or VM for untrusted models.")
    done = runner.run_all([models[x] for x in names], tasks, args.repeats, args.results, args.max_parallel, args.agent_runner, args.force)
    ok = sum(1 for r in done if r["passed"])
    print(f"finished {len(done)} new runs, {ok} passed. Next: llmbench report --results {args.results}")
    return 0


def cmd_score(args):
    suites = _suites(args)
    index = {(s, t): task for s, v in suites.items() for t, task in v["tasks"].items()}
    n = runner.rescore(index, args.results, set(args.model.split(",")) if args.model else None)
    print(f"rescored {n} runs")
    return 0


def cmd_report(args):
    recs = runner.load_records(args.results)
    if not recs:
        print(f"no records under {args.results}", file=sys.stderr)
        return 1
    out = Path(args.out or args.results)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(report.to_markdown(recs))
    (out / "report.html").write_text(report.to_html(recs))
    print(report.to_markdown(recs))
    print(f"wrote {out / 'report.html'} and {out / 'report.md'}")
    return 0


def cmd_selftest(args):
    """Prove every task is passable and not trivially passed: references pass, stubs/fixtures fail."""
    bad = 0
    for sname, s in _suites(args).items():
        for tid, t in s["tasks"].items():
            d = Path(t["dir"])
            if t["kind"] == "code":
                ok, note, _ = score.run_code_tests(d, (d / "reference.py").read_text())
                stub, _, _ = score.run_code_tests(d, "pass\n")
                res = ok and not stub
            elif t["kind"] == "agent":
                with tempfile.TemporaryDirectory(prefix="llmbench-st-") as tmp:
                    w = Path(tmp) / "w"
                    shutil.copytree(d / "fixture", w)
                    before, _ = score.score_agent(t, w, "")
                    if (d / "solution").is_dir():
                        shutil.copytree(d / "solution", w, dirs_exist_ok=True)
                    after, notes = score.score_agent(t, w, t.get("oracle_final", ""))
                res, note = (not before) and after, "; ".join(n for n in notes if n.startswith("FAIL"))
            else:
                sample = t.get("sample", {})
                res, notes = score.score_chat(t.get("expect", {}), sample.get("content", ""), sample.get("tool_calls", []))
                note = "; ".join(n for n in notes if n.startswith("FAIL"))
            print(("ok   " if res else "FAIL ") + f"{sname}/{tid} {'' if res else note}")
            bad += 0 if res else 1
    print("selftest: " + ("all tasks valid" if not bad else f"{bad} task(s) invalid"))
    return 1 if bad else 0


def cmd_conc(args):
    """Throughput check: N prompts sequentially, then in parallel. Opt-in only; it loads the server."""
    m = load_models(args.models)[args.model]

    def one(q):
        r = client.chat(m, [{"role": "user", "content": q}], stream=True)
        n = r["usage"].get("completion", 0)
        return dict(tok=n, err=r["error"], wall=r["wall_s"])

    one("Say ok.")  # warm-up
    for label, k in (("sequential", 1), ("parallel", args.parallel)):
        t = time.time()
        qs = (CONC_PROMPTS * args.parallel)[:max(args.parallel, len(CONC_PROMPTS))]
        with ThreadPoolExecutor(k) as ex:
            rs = list(ex.map(one, qs))
        wall = time.time() - t
        tok = sum(r["tok"] for r in rs)
        print(f"{label}: {len(rs)} requests, {tok} tokens, {wall:.1f}s wall, aggregate {tok / wall:.1f} tok/s, errors {sum(1 for r in rs if r['err'])}")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="llmbench", description="Benchmark models on coding tasks (and a few extras).")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--suites", action="append", help="suites directory (repeatable; default: ./suites and ./private/suites)")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("list", help="list suites, tasks and (with --models) models")
    a.add_argument("--models")
    a.set_defaults(fn=cmd_list)
    a = sub.add_parser("run", help="run models on tasks; resumable")
    a.add_argument("--models", required=True, help="models.yaml (see models.example.yaml)")
    a.add_argument("--model", help="comma list of model names, or all")
    a.add_argument("--suite", default="code", help="comma list of suites, or all (default: code)")
    a.add_argument("--tasks", help="comma list of task ids")
    a.add_argument("--repeats", type=int, default=1)
    a.add_argument("--max-parallel", type=int, default=1, help="concurrent runs (default 1: quiet, and free tiers block parallel use)")
    a.add_argument("--agent-runner", default="auto", choices=["auto", "loop", "opencode", "claude"])
    a.add_argument("--results", default="results")
    a.add_argument("--force", action="store_true", help="rerun finished runs")
    a.add_argument("--dry-run", action="store_true")
    a.set_defaults(fn=cmd_run)
    a = sub.add_parser("score", help="re-score stored runs (after fixing a hidden test or a checker)")
    a.add_argument("--results", default="results")
    a.add_argument("--model")
    a.set_defaults(fn=cmd_score)
    a = sub.add_parser("report", help="write report.html and report.md")
    a.add_argument("--results", default="results")
    a.add_argument("--out")
    a.set_defaults(fn=cmd_report)
    a = sub.add_parser("selftest", help="check every task: reference passes, stub fails (offline)")
    a.set_defaults(fn=cmd_selftest)
    a = sub.add_parser("conc", help="optional: sequential vs parallel throughput of one endpoint")
    a.add_argument("--models", required=True)
    a.add_argument("--model", required=True)
    a.add_argument("--parallel", type=int, default=3)
    a.set_defaults(fn=cmd_conc)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (ValueError, FileNotFoundError) as e:
        print("error: " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
