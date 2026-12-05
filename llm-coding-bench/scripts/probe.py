"""Quick probe of an OpenAI-compatible model: hello (latency, tok/s) + a tiny coding prompt.

usage: uv run python scripts/probe.py BASE_URL MODEL [MODEL ...]
"""
import json
import sys
import time
import urllib.request

CODE_PROMPT = ("Write a Python function `fizzbuzz(n: int) -> list[str]` returning the FizzBuzz strings for 1..n. "
               "Reply with one Python code block containing the complete file, nothing else.")


def stream(base, model, prompt, max_tokens, timeout=600):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
            "temperature": 0.2, "stream": True, "stream_options": {"include_usage": True}}
    req = urllib.request.Request(f"{base}/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.monotonic()
    first = None
    chunks = 0
    content, reasoning, usage = "", 0, None
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode().strip()
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            c = json.loads(line[5:])
            usage = c.get("usage") or usage
            for ch in c.get("choices") or []:
                d = ch.get("delta") or {}
                r_ = d.get("reasoning_content") or d.get("reasoning")
                if d.get("content") or r_:
                    chunks += 1
                    first = first or time.monotonic()
                    content += d.get("content") or ""
                    reasoning += bool(r_)
    end = time.monotonic()
    rate = (chunks - 1) / (end - first) if first and end > first and chunks > 1 else None
    return {"ttft_s": round(first - t0, 1) if first else None, "total_s": round(end - t0, 1),
            "tok_s": round(rate, 1) if rate else None, "usage": usage, "reasoning_chunks": reasoning,
            "content": content}


def main():
    base, models = sys.argv[1].rstrip("/"), sys.argv[2:]
    for m in models:
        print(f"=== {m}", flush=True)
        for name, prompt, mt in (("hello", "hello", 400), ("fizzbuzz", CODE_PROMPT, 4000)):
            try:
                r = stream(base, m, prompt, mt)
            except Exception as e:  # noqa: BLE001 - probe reports and moves on
                print(f"  {name}: ERROR {e}", flush=True)
                continue
            u = r["usage"] or {}
            think = (u.get("completion_tokens_details") or {}).get("reasoning_tokens", r["reasoning_chunks"])
            print(f"  {name}: first token {r['ttft_s']}s, total {r['total_s']}s, {r['tok_s']} tok/s, "
                  f"out={u.get('completion_tokens')} think={think}", flush=True)
            print("  " + r["content"].strip().replace("\n", "\n  ")[:900], flush=True)


if __name__ == "__main__":
    main()
