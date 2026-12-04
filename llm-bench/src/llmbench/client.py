"""OpenAI-compatible chat client (stdlib only). Streaming gives first-token time and decode tok/s."""
import json
import socket
import time
import urllib.error
import urllib.request

from .config import api_key


def _classify(code, body):
    low = (body or "").lower()
    if code == 429 or "usage limit" in low or "rate limit" in low or "quota" in low:
        return "rate_limited"
    return "http_error"


def chat(m, messages, tools=None, stream=False, timeout_s=None):
    """Returns dict: content, reasoning, tool_calls[{id,name,arguments(str)}], finish_reason,
    usage{prompt,completion,reasoning,estimated}, wall_s, first_token_s, error, error_kind."""
    url = m["base_url"].rstrip("/") + "/chat/completions"
    body = {"model": m["model"], "messages": messages}
    if m.get("max_tokens"):
        body["max_tokens"] = m["max_tokens"]
    if m.get("temperature") is not None:
        body["temperature"] = m["temperature"]
    if m.get("reasoning_effort"):
        body["reasoning_effort"] = m["reasoning_effort"]
    if tools:
        body["tools"] = tools
    if stream:
        body["stream"] = True
        body["stream_options"] = {"include_usage": True}
    body.update(m.get("extra_body") or {})
    headers = {"Content-Type": "application/json"}
    key = api_key(m)
    if key:
        headers["Authorization"] = "Bearer " + key
    timeout = timeout_s or m.get("timeout_s") or 600
    res = dict(content="", reasoning="", tool_calls=[], finish_reason=None, usage={}, wall_s=0.0,
               first_token_s=None, error=None, error_kind=None)
    t0 = time.time()
    try:
        req = urllib.request.Request(url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if stream:
                _read_stream(resp, res, t0, t0 + timeout)
            else:
                _read_plain(resp, res, timeout)
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")[:400]
        res["error"] = f"HTTP {e.code}: {text}"
        res["error_kind"] = _classify(e.code, text)
    except (socket.timeout, TimeoutError):
        res["error"], res["error_kind"] = "timeout", "timeout"
    except urllib.error.URLError as e:
        res["error"] = f"connect: {e.reason}"
        res["error_kind"] = "timeout" if isinstance(e.reason, socket.timeout) else "connect_error"
    except Exception as e:  # malformed JSON etc.
        res["error"], res["error_kind"] = f"{type(e).__name__}: {e}", "bad_response"
    res["wall_s"] = round(time.time() - t0, 3)
    u = res["usage"]
    if res["error"] is None and not u.get("completion"):
        u["completion"] = max(1, len(res["content"] + res["reasoning"]) // 4) if (res["content"] or res["reasoning"]) else 0
        u["estimated"] = True
    return res


def _usage(d):
    u = d.get("usage") or {}
    det = u.get("completion_tokens_details") or {}
    return {"prompt": u.get("prompt_tokens", 0), "completion": u.get("completion_tokens", 0),
            "reasoning": det.get("reasoning_tokens")}


def _read_plain(resp, res, timeout):
    d = json.loads(resp.read().decode("utf-8"))
    ch = (d.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    res["content"] = msg.get("content") or ""
    res["reasoning"] = msg.get("reasoning_content") or msg.get("reasoning") or ""
    res["finish_reason"] = ch.get("finish_reason")
    for tc in msg.get("tool_calls") or []:
        f = tc.get("function") or {}
        res["tool_calls"].append({"id": tc.get("id"), "name": f.get("name"), "arguments": f.get("arguments") or ""})
    res["usage"] = _usage(d)


def _read_stream(resp, res, t0, deadline):
    calls = {}
    for raw in resp:
        if time.time() > deadline:
            raise socket.timeout()
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        d = json.loads(payload)
        if d.get("usage"):
            res["usage"] = _usage(d)
        for ch in d.get("choices") or []:
            delta = ch.get("delta") or {}
            c = delta.get("content") or ""
            r = delta.get("reasoning_content") or delta.get("reasoning") or ""
            if (c or r) and res["first_token_s"] is None:
                res["first_token_s"] = round(time.time() - t0, 3)
            res["content"] += c
            res["reasoning"] += r
            for tc in delta.get("tool_calls") or []:
                slot = calls.setdefault(tc.get("index", 0), {"id": None, "name": "", "arguments": ""})
                slot["id"] = tc.get("id") or slot["id"]
                f = tc.get("function") or {}
                slot["name"] += f.get("name") or ""
                slot["arguments"] += f.get("arguments") or ""
            if ch.get("finish_reason"):
                res["finish_reason"] = ch["finish_reason"]
    res["tool_calls"] = [calls[k] for k in sorted(calls)]
