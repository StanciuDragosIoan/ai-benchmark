"""Optional agent arms: opencode and Claude Code (headless). Both run a CLI you installed and configured yourself.

The event parsers are pure functions so they can be tested on fixtures without the CLIs.
"""
import json
import os
import signal
import subprocess
import time


def parse_opencode_events(lines):
    """`opencode run --format json` event lines -> metrics dict."""
    steps = tin = tout = trs = calls = failed = 0
    texts, sigs = [], []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t, part = e.get("type"), e.get("part") or {}
        if t == "step_finish":
            steps += 1
            k = part.get("tokens") or {}
            tin += k.get("input", 0)
            tout += k.get("output", 0)
            trs += k.get("reasoning", 0)
        elif t == "tool_use":
            calls += 1
            st = part.get("state") or {}
            if st.get("status") != "completed":
                failed += 1
            sigs.append(json.dumps([part.get("tool"), st.get("input")], sort_keys=True))
        elif t == "text":
            texts.append(part.get("text", ""))
    return dict(steps=steps, tool_calls=calls, failed_calls=failed, tokens_in=tin, tokens_out=tout + trs,
                repeated_calls=len(sigs) - len(set(sigs)), final="\n".join(texts))


def parse_claude_events(lines):
    """`claude -p --output-format stream-json --verbose` event lines -> metrics dict."""
    calls = failed = steps = 0
    final, cost, tin, tout, sigs = "", None, 0, 0, []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get("type")
        if t == "assistant":
            steps += 1
            for c in (e.get("message") or {}).get("content") or []:
                if c.get("type") == "tool_use":
                    calls += 1
                    sigs.append(json.dumps([c.get("name"), c.get("input")], sort_keys=True))
        elif t == "user":
            for c in (e.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("is_error"):
                    failed += 1
        elif t == "result":
            final = e.get("result") or ""
            cost = e.get("total_cost_usd")
            u = e.get("usage") or {}
            tin = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            tout = u.get("output_tokens", 0)
            steps = e.get("num_turns", steps)
    return dict(steps=steps, tool_calls=calls, failed_calls=failed, tokens_in=tin, tokens_out=tout,
                repeated_calls=len(sigs) - len(set(sigs)), final=final, cost_usd=cost)


def _run(cmd, cwd, events_path, timeout_s, stuck_s, env=None):
    """Run a CLI in its own process group; kill on timeout or when it prints nothing for stuck_s seconds."""
    t0 = time.time()
    status = "ok"
    with open(events_path, "w") as out:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                             start_new_session=True)
        while p.poll() is None:
            time.sleep(1)
            el = time.time() - t0
            if el > timeout_s:
                status = "timeout"
            elif el > stuck_s and os.path.getsize(events_path) == 0:
                status = "no_response"
            if status != "ok":
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
                break
    return status, time.time() - t0


def run_opencode(m, prompt, work, events_path, timeout_s=600, stuck_s=120):
    if not m.get("opencode_model"):
        raise ValueError("model entry needs opencode_model (provider/model)")
    cmd = ["opencode", "run", "--format", "json", "--dir", str(work), "-m", m["opencode_model"], prompt]
    status, wall = _run(cmd, work, events_path, timeout_s, stuck_s)
    res = parse_opencode_events(open(events_path).read().splitlines())
    res.update(status=status, wall_s=wall)
    return res


def run_claude(m, prompt, work, events_path, timeout_s=600, stuck_s=120):
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
           "--allowedTools", "Bash,Edit,Write,Read,Glob,Grep"]
    if m.get("claude_model"):
        cmd += ["--model", m["claude_model"]]
    status, wall = _run(cmd, work, events_path, timeout_s, stuck_s)
    res = parse_claude_events(open(events_path).read().splitlines())
    res.update(status=status, wall_s=wall)
    return res
