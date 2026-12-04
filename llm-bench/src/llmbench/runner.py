"""Run jobs (model x task x repeat), write raw logs and a record.json per run, rescore stored runs."""
import json
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from . import __version__, client, extagents, score, toolloop
from .config import public_model_info

CODE_SUFFIX = "\n\nReply with ONE ```python code block containing the complete solution file, and nothing else is needed."


def run_dir(results, model, task, repeat):
    return Path(results) / model / task["suite"] / task["id"] / f"r{repeat}"


def _cost(m, tin, tout):
    if m.get("price_in_per_mtok") is None and m.get("price_out_per_mtok") is None:
        return None
    return round((tin or 0) / 1e6 * (m.get("price_in_per_mtok") or 0) + (tout or 0) / 1e6 * (m.get("price_out_per_mtok") or 0), 6)


def _base(m, task, repeat):
    return dict(model=m["name"], suite=task["suite"], task=task["id"], repeat=repeat, kind=task["kind"],
                started=datetime.now().astimezone().isoformat(timespec="seconds"), llmbench=__version__,
                model_info=public_model_info(m), passed=False, status="ok", note="", wall_s=None, first_token_s=None,
                steps=0, tool_calls=0, failed_calls=0, tokens_in=0, tokens_out=0, tok_s=None, cost_usd=None,
                finish_reason=None, timeout=False, rescored=False)


def _status_from(res):
    return res["error_kind"] if res.get("error") else None


def _chat_metrics(rec, m, res):
    u = res["usage"]
    rec.update(wall_s=res["wall_s"], first_token_s=res["first_token_s"], steps=1, tool_calls=len(res["tool_calls"]),
               tokens_in=u.get("prompt", 0), tokens_out=u.get("completion", 0), finish_reason=res["finish_reason"],
               usage_estimated=bool(u.get("estimated")), reasoning_tokens=u.get("reasoning"))
    gen = res["wall_s"] - (res["first_token_s"] or 0)
    if u.get("completion") and gen > 0.05:
        rec["tok_s"] = round(u["completion"] / gen, 1)
    rec["cost_usd"] = _cost(m, rec["tokens_in"], rec["tokens_out"])


def run_single(m, task, repeat, rdir):
    rec = _base(m, task, repeat)
    kind = task["kind"]
    if kind == "code":
        messages = [{"role": "user", "content": task["prompt"] + CODE_SUFFIX}]
        tools = None
    else:
        messages = []
        if task.get("system"):
            messages.append({"role": "system", "content": task["system"]})
        messages += task.get("messages", [])
        if task.get("prompt"):
            messages.append({"role": "user", "content": task["prompt"]})
        tools = task.get("tools")
    res = client.chat(m, messages, tools=tools, stream=True, timeout_s=task.get("timeout_s") and max(task["timeout_s"], 30) or None)
    (rdir / "request.json").write_text(json.dumps({"messages": messages, "tools": tools}, indent=1))
    (rdir / "response.txt").write_text(res["content"])
    (rdir / "raw_response.json").write_text(json.dumps(res, indent=1))
    _chat_metrics(rec, m, res)
    if res["error"]:
        rec.update(status=res["error_kind"], note=res["error"][:200], timeout=res["error_kind"] == "timeout")
        return rec
    if not res["content"].strip() and not res["tool_calls"]:
        rec.update(status="empty_content", note="empty answer (finish_reason=%s; reasoning %d chars)" % (res["finish_reason"], len(res["reasoning"])))
        return rec
    score_single(task, rec, rdir, res["content"], res["tool_calls"])
    return rec


def score_single(task, rec, rdir, content, tool_calls):
    if task["kind"] == "code":
        code = score.extract_code(content)
        if code is None:
            rec.update(passed=False, status="no_code", note="no code block in the reply")
            return
        (rdir / "solution.py").write_text(code)
        ok, note, out = score.run_code_tests(task["dir"], code, timeout=task.get("test_timeout_s", 30))
        (rdir / "test_output.txt").write_text(out)
        rec.update(passed=ok, note=note, status="unsafe" if note.startswith("unsafe") else ("ok" if ok else "failed"))
    else:
        ok, notes = score.score_chat(task.get("expect", {}), content, tool_calls)
        rec.update(passed=ok, note="; ".join(n for n in notes if n.startswith("FAIL")) or "all expectations met",
                   status="ok" if ok else "failed")


def _git(work, *args):
    return subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", *args],
                          cwd=work, capture_output=True, text=True)


def setup_workdir(task, work):
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(Path(task["dir"]) / "fixture", work)
    if shutil.which("git"):
        _git(work, "init", "-q")
        _git(work, "add", "-A")
        _git(work, "commit", "-q", "--allow-empty", "-m", "base")


def run_agent(m, task, repeat, rdir, runner):
    rec = _base(m, task, repeat)
    work = rdir / "workdir"
    setup_workdir(task, work)
    timeout_s = task.get("timeout_s", 300)
    if runner == "loop":
        res = toolloop.run_loop(m, task["prompt"], work, max_steps=task.get("max_steps", 30), timeout_s=timeout_s)
        (rdir / "transcript.json").write_text(json.dumps(res.pop("transcript"), indent=1))
        res["wall_s"] = None  # filled below
    elif runner in ("opencode", "claude"):
        fn = extagents.run_opencode if runner == "opencode" else extagents.run_claude
        res = fn(m, task["prompt"], work, str(rdir / "events.jsonl"), timeout_s=timeout_s)
    else:
        raise ValueError("unknown agent runner " + runner)
    rec.update({k: res[k] for k in ("steps", "tool_calls", "failed_calls", "tokens_in", "tokens_out") if k in res})
    rec["repeated_calls"] = res.get("repeated_calls", 0)
    rec["status"] = res.get("status", "ok")
    rec["timeout"] = rec["status"] == "timeout"
    rec["note"] = res.get("error") or ""
    if "api_s" in res and runner == "loop":
        rec["api_s"] = res["api_s"]
    final = res.get("final", "")
    (rdir / "final.txt").write_text(final)
    rec["cost_usd"] = res.get("cost_usd") if res.get("cost_usd") is not None else _cost(m, rec["tokens_in"], rec["tokens_out"])
    if rec["tokens_out"] and rec.get("api_s"):
        rec["tok_s"] = round(rec["tokens_out"] / rec["api_s"], 1)
    if shutil.which("git"):
        _git(work, "add", "-A")
        d = _git(work, "diff", "--cached", "--", ".", ":!**/__pycache__/**")
        (rdir / "diff.patch").write_text(d.stdout)
    score_agent_rec(task, rec, work, final)
    return rec


def score_agent_rec(task, rec, work, final):
    ok, notes = score.score_agent(task, work, final)
    fails = [n for n in notes if n.startswith("FAIL")]
    rec["passed"] = ok and rec["status"] in ("ok", "max_steps")
    if not rec["note"] or ok:
        rec["note"] = "; ".join(fails) if fails else "all checks ok"
    rec["checks"] = notes
    if rec["status"] == "ok" and not ok:
        rec["status"] = "failed"


def run_job(m, task, repeat, results, agent_runner="auto"):
    rdir = run_dir(results, m["name"], task, repeat)
    rdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        if task["kind"] == "agent":
            runner = agent_runner if agent_runner != "auto" else {"opencode": "opencode", "claude": "claude"}.get(m["kind"], "loop")
            rec = run_agent(m, task, repeat, rdir, runner)
            rec["runner"] = runner
            rec["wall_s"] = round(time.time() - t0, 1)
        else:
            if not m.get("base_url"):
                raise ValueError("model has no base_url (single-shot suites need an OpenAI-compatible endpoint)")
            rec = run_single(m, task, repeat, rdir)
    except Exception as e:  # keep the sweep going; the record says what happened
        rec = _base(m, task, repeat)
        rec.update(status="runner_error", note=f"{type(e).__name__}: {e}"[:300])
    (rdir / "record.json").write_text(json.dumps(rec, indent=1))
    return rec


def run_all(models, tasks, repeats, results, max_parallel=1, agent_runner="auto", force=False, log=print, only_models=None):
    """models: list of model dicts. tasks: list of task dicts. Resumable: finished runs are skipped.
    A rate-limited model is stopped (its remaining runs are not attempted)."""
    jobs = [(m, t, r) for r in range(1, repeats + 1) for t in tasks for m in models]  # repeat-major: a full pass first
    stop_models, lock, done = set(), threading.Lock(), []

    def work(job):
        m, t, r = job
        rdir = run_dir(results, m["name"], t, r)
        if (rdir / "record.json").exists() and not force:
            return None
        if m["name"] in stop_models:
            return None
        rec = run_job(m, t, r, results, agent_runner)
        with lock:
            done.append(rec)
            log(f"{m['name']} {t['suite']}/{t['id']} r{r}: {'PASS' if rec['passed'] else 'FAIL'} [{rec['status']}] "
                f"{rec['wall_s']}s {rec['note'][:90]}")
            if rec["status"] == "rate_limited":
                stop_models.add(m["name"])
                log(f"!! {m['name']} hit a rate/usage limit; stopping its remaining runs. Wait, then re-run (it resumes).")
        return rec

    with ThreadPoolExecutor(max_workers=max(1, max_parallel)) as ex:
        list(ex.map(work, jobs))
    return done


def rescore(task_index, results, only_models=None):
    """Re-score stored runs from their saved artifacts (response.txt / workdir). -> number rescored."""
    n = 0
    for rec_path in sorted(Path(results).glob("*/*/*/r*/record.json")):
        rec = json.loads(rec_path.read_text())
        if only_models and rec["model"] not in only_models:
            continue
        task = task_index.get((rec["suite"], rec["task"]))
        if not task:
            continue
        rdir = rec_path.parent
        if rec["kind"] == "agent" and (rdir / "workdir").exists():
            score_agent_rec(task, rec, rdir / "workdir", (rdir / "final.txt").read_text() if (rdir / "final.txt").exists() else "")
        elif rec["kind"] in ("code", "chat") and (rdir / "response.txt").exists() and rec["status"] in ("ok", "failed", "no_code", "unsafe"):
            raw = json.loads((rdir / "raw_response.json").read_text()) if (rdir / "raw_response.json").exists() else {}
            score_single(task, rec, rdir, (rdir / "response.txt").read_text(), raw.get("tool_calls", []))
        else:
            continue
        rec["rescored"] = True
        rec_path.write_text(json.dumps(rec, indent=1))
        n += 1
    return n


def load_records(results):
    return [json.loads(p.read_text()) for p in sorted(Path(results).glob("*/*/*/r*/record.json"))]
