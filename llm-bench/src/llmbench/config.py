"""Model config and suite/task loading."""
import json
import os
from pathlib import Path

from . import miniyaml

PKG_ROOT = Path(__file__).resolve().parents[2]  # repo root when run from a checkout
MODEL_DEFAULTS = {
    "kind": "openai",        # openai | opencode | claude (agent arms can use opencode/claude)
    "base_url": None,        # OpenAI-compatible, ends in /v1
    "model": None,           # model id sent to the endpoint
    "api_key_env": None,     # NAME of an environment variable. Never the key itself.
    "context": None,         # context window you configured (reports show it)
    "max_tokens": 8192,
    "temperature": 0.2,
    "reasoning_effort": None,  # sent as reasoning_effort when set (low|medium|high|none)
    "extra_body": {},        # merged into the request body (thinking budget etc.)
    "timeout_s": 600,        # per request
    "price_in_per_mtok": None,
    "price_out_per_mtok": None,
    "opencode_model": None,  # provider/model for the opencode arm
    "claude_model": None,    # alias or id for the claude arm
    "notes": {},             # free text for reports: quant, params_total_b, params_active_b, hardware, server
}


def load_models(path):
    raw = miniyaml.load_file(path) or {}
    models = raw.get("models", raw)
    out = {}
    for name, cfg in models.items():
        cfg = cfg or {}
        m = dict(MODEL_DEFAULTS)
        unknown = set(cfg) - set(MODEL_DEFAULTS)
        if unknown:
            raise ValueError(f"model {name}: unknown keys {sorted(unknown)}")
        m.update({k: v for k, v in cfg.items() if v is not None or k in ("notes",)})
        m["notes"] = dict(cfg.get("notes") or {})
        m["name"] = str(name)
        out[str(name)] = m
    return out


def api_key(m):
    env = m.get("api_key_env")
    if not env:
        return None
    return os.environ.get(env)


def public_model_info(m):
    """What goes into records and reports: everything except secrets (there are none, only an env var name)."""
    keep = ("kind", "model", "context", "max_tokens", "temperature", "reasoning_effort", "extra_body",
            "price_in_per_mtok", "price_out_per_mtok", "opencode_model", "claude_model", "notes")
    return {k: m.get(k) for k in keep}


def default_suite_dirs(extra=None):
    dirs = [Path(d) for d in (extra or [])]
    if not dirs:
        env = os.environ.get("LLMBENCH_SUITES")
        if env:
            dirs = [Path(p) for p in env.split(os.pathsep) if p]
        else:
            dirs = [PKG_ROOT / "suites", PKG_ROOT / "private" / "suites"]
    return [d for d in dirs if d.is_dir()]


def load_tasks(suite_dirs):
    """-> {suite_name: {"meta": {...}, "tasks": {task_id: task_dict}}}"""
    suites = {}
    for root in suite_dirs:
        for sdir in sorted(p for p in Path(root).iterdir() if p.is_dir()):
            meta_path = sdir / "suite.json"
            meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"kind": "code"}
            s = suites.setdefault(sdir.name, {"meta": meta, "tasks": {}})
            for tdir in sorted(p for p in sdir.iterdir() if p.is_dir() and (p / "task.json").exists()):
                t = json.loads((tdir / "task.json").read_text())
                t.setdefault("id", tdir.name)
                t["dir"] = str(tdir)
                t["suite"] = sdir.name
                t["kind"] = t.get("kind") or meta.get("kind", "code")
                for k in ("system", "tools"):  # suite-level defaults for chat tasks
                    if k in meta and k not in t:
                        t[k] = meta[k]
                p = tdir / "prompt.md"
                if "prompt" not in t and p.exists():
                    t["prompt"] = p.read_text().strip()
                s["tasks"][t["id"]] = t
    return suites
