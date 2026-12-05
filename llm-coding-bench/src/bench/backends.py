"""Model backends. Each returns a dict describing one completion attempt."""

import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request


class InfraError(Exception):
    """The backend could not be reached at all (not a model failure)."""


class OpenAIBackend:
    """OpenAI-compatible /chat/completions over SSE streaming (LM Studio, llama.cpp, vLLM...).

    Thinking models: the answer is only taken from `content`; `reasoning_content`
    is recorded (token count) but never parsed as the answer.
    """

    kind = "openai"

    def __init__(self, base_url, model, temperature, max_tokens, timeout, sampling=None):
        self.sampling = {k: v for k, v in (sampling or {}).items() if v is not None}
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        # Hosted endpoints (OpenRouter) need a key; local servers don't.
        key = os.environ.get("BENCH_API_KEY")
        self.auth = {"Authorization": f"Bearer {key}"} if key else {}

    def describe(self):
        return {"backend": self.kind, "base_url": self.base_url, "model": self.model,
                "temperature": self.temperature, "max_tokens": self.max_tokens,
                "timeout_s": self.timeout, **self.sampling}

    def check(self):
        try:
            req = urllib.request.Request(f"{self.base_url}/models", headers=self.auth)
            with urllib.request.urlopen(req, timeout=15) as r:
                ids = [m["id"] for m in json.load(r)["data"]]
        except (urllib.error.URLError, OSError) as e:
            raise InfraError(f"cannot list models at {self.base_url}: {e}") from e
        if self.model not in ids:
            raise InfraError(f"model {self.model!r} not listed; available: {ids}")

    def complete(self, prompt):
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
            **self.sampling,
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", **self.auth},
        )
        t0 = time.monotonic()
        deadline = t0 + self.timeout
        content, reasoning = [], []
        reasoning_chunks = 0
        usage, finish = None, None
        status = "ok"
        try:
            resp = urllib.request.urlopen(req, timeout=120)
        except (urllib.error.URLError, OSError) as e:
            raise InfraError(f"request failed: {e}") from e
        try:
            with resp:
                for raw in resp:
                    if time.monotonic() > deadline:
                        status = "timeout"
                        break
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    chunk = json.loads(data)
                    if chunk.get("usage"):
                        usage = chunk["usage"]
                    for choice in chunk.get("choices") or []:
                        delta = choice.get("delta") or {}
                        if delta.get("content"):
                            content.append(delta["content"])
                        r = delta.get("reasoning_content") or delta.get("reasoning")
                        if r:
                            reasoning.append(r)
                            reasoning_chunks += 1
                        if choice.get("finish_reason"):
                            finish = choice["finish_reason"]
        except TimeoutError:
            status = "timeout"
        except (urllib.error.URLError, OSError) as e:
            if time.monotonic() > deadline:
                status = "timeout"
            else:
                raise InfraError(f"stream broken: {e}") from e
        wall = time.monotonic() - t0
        text = "".join(content)
        out_tokens = reasoning_tokens = None
        token_source = "estimated (stream chunks)"
        if usage:
            out_tokens = usage.get("completion_tokens")
            details = usage.get("completion_tokens_details") or {}
            reasoning_tokens = details.get("reasoning_tokens")
            token_source = "usage"
        if reasoning_tokens is None:
            reasoning_tokens = reasoning_chunks
        if out_tokens is None:
            out_tokens = reasoning_chunks + len(content)
        if status == "ok" and not text.strip():
            status = "empty_content"  # ran out of budget while thinking
        return {
            "status": status,
            "content": text,
            "finish_reason": finish,
            "wall_s": round(wall, 2),
            "output_tokens": out_tokens,
            "reasoning_tokens": reasoning_tokens,
            "reasoning_chars": sum(map(len, reasoning)),
            "reasoning_text": "".join(reasoning),  # saved for diagnosis only, never scored
            "token_source": token_source,
        }


class ClaudeCLIBackend:
    """`claude -p` headless, from an empty temp dir, no tools, no settings/CLAUDE.md/MCP."""

    kind = "claude-cli"

    def __init__(self, model, timeout):
        self.model = model
        self.timeout = timeout
        self.binary = shutil.which("claude") or "claude"

    def describe(self):
        return {"backend": self.kind, "model": self.model, "timeout_s": self.timeout,
                "temperature": "CLI default (claude -p has no temperature flag)",
                "flags": self._flags()}

    def _flags(self):
        return ["-p", "--model", self.model, "--tools", "", "--setting-sources", "",
                "--strict-mcp-config", "--disable-slash-commands",
                "--no-session-persistence", "--output-format", "json"]

    def check(self):
        if not shutil.which("claude"):
            raise InfraError("claude CLI not found on PATH")

    def complete(self, prompt):
        t0 = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="bench-claude-") as cwd:
            try:
                p = subprocess.run([self.binary, *self._flags()], input=prompt, text=True,
                                   capture_output=True, cwd=cwd, timeout=self.timeout,
                                   env={**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})
            except subprocess.TimeoutExpired:
                return {"status": "timeout", "content": "", "wall_s": round(time.monotonic() - t0, 2),
                        "output_tokens": None, "reasoning_tokens": None}
        wall = time.monotonic() - t0
        try:
            d = json.loads(p.stdout)
        except json.JSONDecodeError as e:
            raise InfraError(f"claude CLI exit {p.returncode}: {p.stderr[-500:] or p.stdout[-500:]}") from e
        if d.get("is_error"):
            raise InfraError(f"claude CLI error: {str(d.get('result'))[:500]}")
        usage = d.get("usage") or {}
        details = usage.get("output_tokens_details") or {}
        text = d.get("result") or ""
        return {
            "status": "ok" if text.strip() else "empty_content",
            "content": text,
            "wall_s": round(wall, 2),
            "output_tokens": usage.get("output_tokens"),
            "reasoning_tokens": details.get("thinking_tokens"),
            "model_ids": sorted((d.get("modelUsage") or {}).keys()),
            "token_source": "usage",
        }
