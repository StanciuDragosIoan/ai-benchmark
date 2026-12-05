"""Markdown report from results dirs (all times Europe/Bucharest)."""

import json
import statistics
from datetime import datetime
from math import comb
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Bucharest")


def _load(run):
    recs = [json.loads(line) for line in (run / "attempts.jsonl").read_text().splitlines() if line.strip()]
    meta = json.loads((run / "meta.json").read_text())
    return meta, recs


def pass_at_k(n, c, k):
    if n < k:
        return None
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def _med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _fmt(x, nd=0, pct=False):
    if x is None:
        return "–"
    if pct:
        return f"{x * 100:.0f}%"
    return f"{x:,.{nd}f}"


def _ts(iso):
    return datetime.fromisoformat(iso).astimezone(TZ).strftime("%Y-%m-%d %H:%M EEST")


def _stats(recs):
    n = len(recs)
    c = sum(r["passed"] for r in recs)
    return {
        "n": n, "c": c,
        "p1": c / n if n else None,
        "p3": pass_at_k(n, c, 3),
        "time": _med([r["wall_s"] for r in recs]),
        "out": _med([r.get("output_tokens") for r in recs]),
        "think": _med([r.get("reasoning_tokens") for r in recs]),
    }


def render(runs, verdict=None):
    data = [(run, *_load(run)) for run in runs]
    labels = [m["label"] for _, m, _ in data]
    tasks = sorted({r["task"] for _, _, recs in data for r in recs})
    lines = ["# LLM coding benchmark: " + " vs ".join(labels), ""]
    lines.append(f"Report generated {datetime.now(TZ):%Y-%m-%d %H:%M} EEST.")
    lines.append("")
    lines.append("## Setup")
    lines.append("")
    for run, meta, recs in data:
        cfg = meta["config"]
        sess = [s for s in meta["sessions"] if s.get("ended")]
        when = "; ".join(f"{_ts(s['started'])} → {_ts(s['ended'])[11:]}" for s in sess)
        desc = ", ".join(f"{k}={v}" for k, v in cfg.items() if k not in ("flags",))
        lines.append(f"- **{meta['label']}**: {desc}. Runs: {when}.")
    m0 = data[0][1]
    lines.append(f"- Same prompt for every model: task text + “{m0['prompt_suffix']}”. "
                 f"{m0['attempts_per_task']} attempts per task; hidden pytest file per task; "
                 f"test timeout {m0['test_timeout_s']} s.")
    lines.append(f"- Sandbox: {m0['sandbox']}. Code is first screened statically (no processes, network, "
                 "file writes/deletes, eval/exec); flagged code is not executed.")
    lines.append("- pass@1 = mean over attempts; pass@3 = at least one of 3 attempts passed. "
                 "Time = wall time of the model request (median). Tokens = output tokens incl. thinking (median); "
                 "thinking = reasoning/thinking tokens (median).")
    lines.append("")

    lines.append("## Overall")
    lines.append("")
    lines.append("| Model | tasks | pass@1 | pass@3 | tasks solved ≥1× | median time | median out tokens | median thinking tokens | total out tokens |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for _, meta, recs in data:
        per = [_stats([r for r in recs if r["task"] == t]) for t in tasks]
        per = [s for s in per if s["n"]]
        p1 = statistics.mean(s["p1"] for s in per) if per else None
        p3s = [s["p3"] for s in per if s["p3"] is not None]
        p3 = statistics.mean(p3s) if len(p3s) == len(per) and per else None
        solved = sum(1 for s in per if s["c"])
        allst = _stats(recs)
        tot = sum(r.get("output_tokens") or 0 for r in recs)
        lines.append(f"| {meta['label']} | {len(per)} | {_fmt(p1, pct=True)} | {_fmt(p3, pct=True)} | {solved}/{len(per)} | "
                     f"{_fmt(allst['time'], 1)} s | {_fmt(allst['out'])} | {_fmt(allst['think'])} | {tot:,} |")
    lines.append("")

    lines.append("## Per task")
    lines.append("")
    head = "| Task | " + " | ".join(f"{l} pass@1 | {l} pass@3 | {l} time | {l} out tok | {l} think tok" for l in labels) + " |"
    lines.append(head)
    lines.append("|---" * (1 + 5 * len(labels)) + "|")
    for t in tasks:
        cells = [t]
        for _, _, recs in data:
            s = _stats([r for r in recs if r["task"] == t])
            if not s["n"]:
                cells += ["–"] * 5
                continue
            cells += [f"{s['c']}/{s['n']}", _fmt(s["p3"], pct=True), f"{_fmt(s['time'], 1)} s", _fmt(s["out"]), _fmt(s["think"])]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")

    lines.append("## Failures (one line per failed attempt)")
    lines.append("")
    for _, meta, recs in data:
        bad = [r for r in recs if not r["passed"]]
        lines.append(f"### {meta['label']} ({len(bad)} failed of {len(recs)})")
        lines.append("")
        if not bad:
            lines.append("None.")
        for r in sorted(bad, key=lambda r: (r["task"], r["attempt"])):
            if r.get("failed_tests"):
                ft = r["failed_tests"]
                names = ", ".join(f"`{f['test']}`" for f in ft[:4]) + (f" (+{len(ft) - 4} more)" if len(ft) > 4 else "")
                first = ft[0]["message"].replace("|", "\\|")
                lines.append(f"- {r['task']} a{r['attempt']}: {r['reason']}: {names}. First error: `{first[:140]}`")
            else:
                extra = f" ({'; '.join(r['safety_flags'])})" if r.get("safety_flags") else ""
                lines.append(f"- {r['task']} a{r['attempt']}: {r['reason']}{extra}")
        lines.append("")

    if verdict:
        lines.append("## Verdict")
        lines.append("")
        lines.append(verdict.read_text().strip())
        lines.append("")
    return "\n".join(lines)
