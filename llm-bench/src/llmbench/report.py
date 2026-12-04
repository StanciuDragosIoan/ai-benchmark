"""Aggregate records into a markdown table and a single phone-readable HTML file."""
import html
import statistics
from collections import defaultdict


def _med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs)) if xs else None


def aggregate(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r["model"], r["suite"])].append(r)
    rows = []
    for (model, suite), rs in sorted(groups.items()):
        n = len(rs)
        passed = sum(1 for r in rs if r["passed"])
        costs = [r["cost_usd"] for r in rs if r.get("cost_usd") is not None]
        tasks = {r["task"] for r in rs}
        reps = min(sum(1 for r in rs if r["task"] == t) for t in tasks)
        rows.append(dict(
            model=model, suite=suite, runs=n, tasks=len(tasks), min_repeats=reps, passed=passed,
            rate=round(100 * passed / n) if n else 0,
            wall_med=_med([r["wall_s"] for r in rs]),
            steps=_avg([r["steps"] for r in rs if r["kind"] == "agent"]),
            calls=_avg([r["tool_calls"] for r in rs if r["kind"] == "agent"]),
            failed_calls=sum(r["failed_calls"] for r in rs),
            tok_in=_avg([r["tokens_in"] for r in rs]), tok_out=_avg([r["tokens_out"] for r in rs]),
            tok_s=_med([r["tok_s"] for r in rs]),
            cost=round(sum(costs), 4) if costs else None,
            timeouts=sum(1 for r in rs if r["timeout"]),
            empty=sum(1 for r in rs if r["status"] == "empty_content"),
            errors=sum(1 for r in rs if r["status"] in ("http_error", "connect_error", "rate_limited", "bad_response", "runner_error")),
            info=rs[0].get("model_info", {}),
        ))
    return rows


def task_matrix(records):
    cell = defaultdict(lambda: [0, 0])
    for r in records:
        c = cell[(r["suite"], r["task"], r["model"])]
        c[1] += 1
        c[0] += 1 if r["passed"] else 0
    return cell


HEAD = ["Model", "Suite", "Pass", "Rate", "Wall s (med)", "Steps", "Calls", "Failed calls", "Tok in", "Tok out", "tok/s", "Cost $", "Timeouts", "Empty", "Errors"]


def _row_cells(r):
    f = lambda v: "-" if v is None else str(v)
    return [r["model"], r["suite"], f"{r['passed']}/{r['runs']}", f"{r['rate']}%", f(r["wall_med"]), f(r["steps"]), f(r["calls"]),
            str(r["failed_calls"]), f(r["tok_in"]), f(r["tok_out"]), f(r["tok_s"]), f(r["cost"]), str(r["timeouts"]),
            str(r["empty"]), str(r["errors"])]


def caveats(rows):
    out = []
    thin = [r for r in rows if r["min_repeats"] < 3]
    if thin:
        out.append("Some cells have fewer than 3 repeats per task. One run per task is only a hint: models are not deterministic, "
                   "so a 1-point gap can flip on a rerun. Use --repeats 3 or more before ranking.")
    out.append("tok/s: single-shot suites use streaming decode speed; agent suites divide output tokens by total API time (includes prompt processing). "
               "Compare tok/s only within the same suite kind and the same hardware.")
    return out


def to_markdown(records):
    rows = aggregate(records)
    L = ["# llmbench report", "", f"{len(records)} runs, {len({r['model'] for r in records})} models.", ""]
    L += ["| " + " | ".join(HEAD) + " |", "|" + "---|" * len(HEAD)]
    L += ["| " + " | ".join(_row_cells(r)) + " |" for r in rows]
    L += ["", "## Per task (passes/runs)", ""]
    cell = task_matrix(records)
    models = sorted({r["model"] for r in records})
    keys = sorted({(r["suite"], r["task"]) for r in records})
    L += ["| Suite/task | " + " | ".join(models) + " |", "|---|" + "---|" * len(models)]
    for s, t in keys:
        L.append(f"| {s}/{t} | " + " | ".join(("%d/%d" % tuple(cell[(s, t, m)])) if (s, t, m) in cell else "-" for m in models) + " |")
    L += ["", "## Models", "", "| Model | Kind | Model id | Context | Effort | Quant | Params total/active (B) | Hardware | Server |", "|---|---|---|---|---|---|---|---|---|"]
    seen = {}
    for r in rows:
        seen.setdefault(r["model"], r["info"])
    for m, i in seen.items():
        n = i.get("notes") or {}
        L.append("| " + " | ".join(str(x) if x not in (None, "") else "-" for x in [
            m, i.get("kind"), i.get("model") or i.get("opencode_model") or i.get("claude_model"), i.get("context"), i.get("reasoning_effort"),
            n.get("quant"), f"{n.get('params_total_b', '-')}/{n.get('params_active_b', '-')}", n.get("hardware"), n.get("server")]) + " |")
    L += ["", "## Caveats", ""] + ["- " + c for c in caveats(rows)]
    return "\n".join(L) + "\n"


CSS = """
:root{--bg:#fff;--fg:#1b1f24;--mut:#5b6672;--line:#d8dde3;--ok:#1a7f37;--bad:#b42318;--bar:#2f6fed;--card:#f6f8fa}
@media (prefers-color-scheme:dark){:root{--bg:#0f1318;--fg:#e6e9ed;--mut:#9aa5b1;--line:#2a323b;--ok:#4cc26a;--bad:#f16b5f;--bar:#6b9bff;--card:#171c23}}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;max-width:1100px;margin:auto}
h1{font-size:1.4rem}h2{font-size:1.1rem;margin-top:1.6rem}.warn{background:var(--card);border-left:4px solid var(--bad);padding:8px 12px;margin:8px 0}
.wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right;white-space:nowrap}th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
.bar{display:inline-block;height:8px;background:var(--bar);border-radius:4px;vertical-align:middle;margin-left:6px}
.ok{color:var(--ok)}.bad{color:var(--bad)}.mut{color:var(--mut)}
"""


def to_html(records):
    e = html.escape
    rows = aggregate(records)
    cell = task_matrix(records)
    models = sorted({r["model"] for r in records})
    keys = sorted({(r["suite"], r["task"]) for r in records})
    h = ["<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>",
         "<title>llmbench report</title><style>" + CSS + "</style></head><body>",
         f"<h1>llmbench report</h1><p class=mut>{len(records)} runs, {len(models)} models</p>"]
    for c in caveats(rows):
        h.append(f"<div class=warn>{e(c)}</div>")
    h.append("<h2>Summary</h2><div class=wrap><table><tr>" + "".join(f"<th>{e(x)}</th>" for x in HEAD) + "</tr>")
    for r in rows:
        cs = _row_cells(r)
        cs[3] = f"{r['rate']}%<span class=bar style='width:{max(2, r['rate'] * 0.6)}px'></span>"
        h.append("<tr>" + "".join(f"<td>{c if i == 3 else e(c)}</td>" for i, c in enumerate(cs)) + "</tr>")
    h.append("</table></div><h2>Per task (passes/runs)</h2><div class=wrap><table><tr><th>Suite/task</th>" + "".join(f"<th>{e(m)}</th>" for m in models) + "</tr>")
    for s, t in keys:
        h.append(f"<tr><td>{e(s)}/{e(t)}</td>")
        for m in models:
            if (s, t, m) in cell:
                p, n = cell[(s, t, m)]
                h.append(f"<td class={'ok' if p == n else 'bad' if p == 0 else 'mut'}>{p}/{n}</td>")
            else:
                h.append("<td class=mut>-</td>")
        h.append("</tr>")
    h.append("</table></div><h2>Models</h2><div class=wrap><table><tr><th>Model</th><th>Kind</th><th>Id</th><th>Context</th><th>Effort</th><th>Quant</th><th>Params tot/act (B)</th><th>Hardware</th></tr>")
    seen = {}
    for r in rows:
        seen.setdefault(r["model"], r["info"])
    for m, i in seen.items():
        n = i.get("notes") or {}
        vals = [m, i.get("kind"), i.get("model") or i.get("opencode_model") or i.get("claude_model"), i.get("context"), i.get("reasoning_effort"),
                n.get("quant"), f"{n.get('params_total_b', '-')}/{n.get('params_active_b', '-')}", n.get("hardware")]
        h.append("<tr>" + "".join(f"<td>{e(str(v)) if v not in (None, '') else '-'}</td>" for v in vals) + "</tr>")
    failed = [r for r in records if not r["passed"]]
    h.append("</table></div><h2>Failures</h2><div class=wrap><table><tr><th>Model</th><th>Task</th><th>Run</th><th>Status</th><th style='text-align:left'>Note</th></tr>")
    for r in failed[:200]:
        h.append(f"<tr><td>{e(r['model'])}</td><td>{e(r['suite'])}/{e(r['task'])}</td><td>r{r['repeat']}</td><td>{e(r['status'])}</td><td style='text-align:left;white-space:normal'>{e(r['note'][:200])}</td></tr>")
    h.append("</table></div></body></html>")
    return "".join(h)
