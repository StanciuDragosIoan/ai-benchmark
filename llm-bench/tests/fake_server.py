"""Fake OpenAI-compatible server for offline tests and smoke runs. Answers like an oracle or like a bad model.

Model names pick the behaviour:
  fake-good   solves everything using the task's reference/solution files (plus one deliberately malformed tool call)
  fake-bad    gives useless answers
  fake-empty  returns empty content (finish_reason=length), like a thinking model that ran out of budget
  fake-limit  answers HTTP 429 "Free usage limit reached"
Run:  python3 tests/fake_server.py --port 8099
"""
import argparse
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from llmbench import runner  # noqa: E402
from llmbench.config import load_tasks  # noqa: E402

SUITES = load_tasks([ROOT / "suites"])
STATS = {"requests": 0, "max_inflight": 0, "inflight": 0}
LOCK = threading.Lock()


def find_task(user_text):
    for s in SUITES.values():
        for t in s["tasks"].values():
            if t["kind"] == "code" and user_text.strip() == (t["prompt"] + runner.CODE_SUFFIX).strip():
                return t
            if t["kind"] != "code" and t.get("prompt", "").strip() == user_text.strip():
                return t
    return None


def solution_files(t):
    base = Path(t["dir"]) / "solution"
    out = {}
    if base.is_dir():
        for root, _, files in os.walk(base):
            for f in files:
                p = Path(root) / f
                out[str(p.relative_to(base))] = p.read_text()
    return out


def answer(model, body):
    """-> ('text', content) | ('tools', [calls], content) | ('limit',)"""
    msgs = body["messages"]
    tools = body.get("tools") or []
    if model == "fake-limit":
        return ("limit",)
    if model == "fake-empty":
        return ("text", "", "length")
    users = [i for i, m in enumerate(msgs) if m["role"] == "user"]
    if not users:
        return ("text", "ok", "stop")
    first_user = msgs[users[0]]["content"]
    last_user = msgs[users[-1]]["content"]
    t = find_task(first_user) or find_task(last_user)
    agent_loop = any(x["function"]["name"] == "edit_file" for x in tools)
    if model == "fake-bad":
        return ("text", "```python\ndef nothing():\n    pass\n```" if t and t["kind"] == "code" else "I do not know.", "stop")
    if t is None:
        return ("text", "ok", "stop")
    if t["kind"] == "code":
        return ("text", "Here you go:\n```python\n" + (Path(t["dir"]) / "reference.py").read_text() + "```", "stop")
    if t["kind"] == "chat":
        s = t.get("sample", {})
        if s.get("tool_calls"):
            return ("tools", s["tool_calls"], s.get("content") or "")
        return ("text", s.get("content", ""), "stop")
    if agent_loop:
        turn = sum(1 for m in msgs[users[0]:] if m["role"] == "assistant")
        if turn == 0:
            calls = [{"name": "write_file", "arguments": json.dumps({"path": p, "content": c})} for p, c in solution_files(t).items()]
            calls.append({"name": "edit_file", "arguments": json.dumps({"old_string": "x", "new_string": "y"})})  # malformed: no path
            calls.append({"name": "run", "arguments": json.dumps({"command": "ls"})})
            return ("tools", calls, "")
        return ("text", t.get("oracle_final") or "Done.", "stop")
    return ("text", "ok", "stop")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self._send(200, {"data": [{"id": "fake-good"}, {"id": "fake-bad"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with LOCK:
            STATS["requests"] += 1
            STATS["inflight"] += 1
            STATS["max_inflight"] = max(STATS["max_inflight"], STATS["inflight"])
        try:
            a = answer(body["model"], body)
            if a[0] == "limit":
                return self._send(429, {"error": {"message": "Free usage limit reached"}})
            if a[0] == "text":
                content, finish, calls = a[1], a[2], []
            else:
                calls, content, finish = a[1], a[2], "tool_calls"
            tc = [{"index": i, "id": f"call_{i}", "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}} for i, c in enumerate(calls)]
            n_out = max(1, (len(content) + sum(len(c["arguments"]) for c in calls)) // 4)
            usage = {"prompt_tokens": 100, "completion_tokens": n_out}
            if body.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                chunks = [{"choices": [{"delta": {"content": content[i:i + 40]}}]} for i in range(0, len(content), 40)] if content else []
                if tc:
                    chunks.append({"choices": [{"delta": {"tool_calls": tc}}]})
                chunks.append({"choices": [{"delta": {}, "finish_reason": finish}]})
                chunks.append({"choices": [], "usage": usage})
                for c in chunks:
                    self.wfile.write(b"data: " + json.dumps(c).encode() + b"\n\n")
                self.wfile.write(b"data: [DONE]\n\n")
            else:
                msg = {"role": "assistant", "content": content or None}
                if tc:
                    msg["tool_calls"] = [{k: v for k, v in c.items() if k != "index"} for c in tc]
                self._send(200, {"choices": [{"message": msg, "finish_reason": finish}], "usage": usage})
        finally:
            with LOCK:
                STATS["inflight"] -= 1


def start(port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8099)
    port = ap.parse_args().port
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"fake server on http://127.0.0.1:{port}/v1 (models: fake-good, fake-bad, fake-empty, fake-limit)", flush=True)
    srv.serve_forever()
