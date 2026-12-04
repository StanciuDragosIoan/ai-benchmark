"""Plain tool-loop agent over an OpenAI-compatible endpoint. Tools: list_dir, read_file, write_file, edit_file, run.

NOT a sandbox: `run` executes shell commands in the work dir with your user rights. Run it in a container or VM
if you do not trust the model (see docs/METHOD.md).
"""
import json
import subprocess
import time
from pathlib import Path

from . import client

SYSTEM = ("You are a coding agent working in the current directory. Use the tools to read, edit and run code. "
          "Paths are relative to the working directory. When you are done, reply with a short final message "
          "and stop calling tools.")


def _tool(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in props.items()},
                           "required": required}}}


TOOLS = [
    _tool("list_dir", "List files in a directory.", {"path": "directory, default ."}, []),
    _tool("read_file", "Read a text file.", {"path": "file path"}, ["path"]),
    _tool("write_file", "Create or overwrite a file.", {"path": "file path", "content": "full file content"}, ["path", "content"]),
    _tool("edit_file", "Replace one exact occurrence of old_string with new_string in a file.",
          {"path": "file path", "old_string": "exact text to replace", "new_string": "replacement"}, ["path", "old_string", "new_string"]),
    _tool("run", "Run a shell command in the working directory.", {"command": "shell command"}, ["command"]),
]


class ToolError(Exception):
    pass


def _resolve(work, rel):
    if not isinstance(rel, str) or not rel:
        raise ToolError("missing required argument: path")
    p = (work / rel).resolve()
    if work.resolve() not in p.parents and p != work.resolve():
        raise ToolError("path outside the working directory")
    return p


def execute(work, name, args, cmd_timeout=60):
    """-> (output, is_error). is_error is a tool-level failure (bad args, missing file), not a failing test run."""
    work = Path(work)
    try:
        if name == "list_dir":
            p = _resolve(work, args.get("path") or ".")
            return "\n".join(sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir() if x.name != ".git")), False
        if name == "read_file":
            return _resolve(work, args.get("path")).read_text(errors="replace")[:20000], False
        if name == "write_file":
            if "content" not in args:
                raise ToolError("missing required argument: content")
            p = _resolve(work, args.get("path"))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return f"wrote {len(args['content'])} bytes", False
        if name == "edit_file":
            for k in ("old_string", "new_string"):
                if not isinstance(args.get(k), str):
                    raise ToolError(f"missing required argument: {k}")
            p = _resolve(work, args.get("path"))
            text = p.read_text()
            if args["old_string"] == "" or text.count(args["old_string"]) != 1:
                raise ToolError(f"old_string must match exactly once (found {text.count(args['old_string'])})")
            p.write_text(text.replace(args["old_string"], args["new_string"]))
            return "edited", False
        if name == "run":
            if not args.get("command"):
                raise ToolError("missing required argument: command")
            try:
                r = subprocess.run(args["command"], shell=True, cwd=work, capture_output=True, text=True, timeout=cmd_timeout)
                return f"exit {r.returncode}\n" + (r.stdout + r.stderr)[-4000:], False
            except subprocess.TimeoutExpired:
                return f"command timed out after {cmd_timeout}s", False
        raise ToolError("unknown tool " + str(name))
    except ToolError as e:
        return "error: " + str(e), True
    except (OSError, UnicodeError) as e:
        return "error: " + str(e), True


def run_loop(m, prompt, work, max_steps=30, timeout_s=600, cmd_timeout=60):
    """-> dict(steps, tool_calls, failed_calls, repeated_calls, tokens_in, tokens_out, api_s, final, status, transcript, error)."""
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    out = dict(steps=0, tool_calls=0, failed_calls=0, repeated_calls=0, tokens_in=0, tokens_out=0, api_s=0.0,
               final="", status="ok", error=None, finish_reason=None)
    t0, seen = time.time(), set()
    while True:
        if time.time() - t0 > timeout_s:
            out["status"] = "timeout"
            break
        if out["steps"] >= max_steps:
            out["status"] = "max_steps"
            break
        r = client.chat(m, messages, tools=TOOLS, stream=False, timeout_s=max(5, timeout_s - (time.time() - t0)))
        out["api_s"] += r["wall_s"]
        if r["error"]:
            out["status"], out["error"] = (r["error_kind"] or "error"), r["error"]
            break
        out["steps"] += 1
        out["tokens_in"] += r["usage"].get("prompt", 0) or 0
        out["tokens_out"] += r["usage"].get("completion", 0) or 0
        out["finish_reason"] = r["finish_reason"]
        msg = {"role": "assistant", "content": r["content"] or None}
        if r["tool_calls"]:
            msg["tool_calls"] = [{"id": c.get("id") or f"call_{out['steps']}_{i}", "type": "function",
                                  "function": {"name": c["name"], "arguments": c["arguments"] or "{}"}}
                                 for i, c in enumerate(r["tool_calls"])]
        messages.append(msg)
        if not r["tool_calls"]:
            out["final"] = r["content"] or ""
            if not out["final"].strip():
                out["status"] = "empty_content"  # typically: thinking used up the token budget
            break
        for c in msg["tool_calls"]:
            out["tool_calls"] += 1
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"]["arguments"] or "{}")
                if not isinstance(args, dict):
                    raise ValueError("arguments not an object")
                sig = json.dumps([name, args], sort_keys=True)
                if sig in seen:
                    out["repeated_calls"] += 1
                seen.add(sig)
                result, is_err = execute(work, name, args, cmd_timeout)
            except ValueError as e:
                result, is_err = f"error: invalid JSON arguments ({e})", True
            if is_err:
                out["failed_calls"] += 1
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
    out["api_s"] = round(out["api_s"], 2)
    out["transcript"] = messages
    return out
