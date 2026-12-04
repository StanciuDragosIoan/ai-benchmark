"""Offline tests: mini YAML, scoring, selftest of all tasks, event parsers, and full runs against a fake server."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fake_server  # noqa: E402
from llmbench import cli, extagents, miniyaml, report, runner, score  # noqa: E402
from llmbench.config import load_models, load_tasks  # noqa: E402


@pytest.fixture(scope="module")
def server():
    srv = fake_server.start(0)
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1"
    srv.shutdown()


@pytest.fixture()
def models_file(tmp_path, server):
    names = ["fake-good", "fake-bad", "fake-empty", "fake-limit"]
    lines = ["models:"]
    for n in names:
        lines += [f"  {n}:", f"    base_url: {server}", f"    model: {n}", "    context: 8192", "    timeout_s: 30",
                  "    price_in_per_mtok: 1.0", "    price_out_per_mtok: 2.0",
                  "    notes:", "      quant: Q4_K_M", "      params_total_b: 30", "      params_active_b: 3", "      hardware: test box"]
    p = tmp_path / "models.yaml"
    p.write_text("\n".join(lines) + "\n")
    return str(p)


# ---------------------------------------------------------------- yaml / config
def test_miniyaml_nested_and_scalars():
    d = miniyaml.loads("""
# comment
models:
  a:
    base_url: http://localhost:8080/v1   # trailing
    context: 32768
    temperature: 0.2
    flag: true
    nothing: null
    extra_body: {thinking_budget: 2048, x: "y z"}
    tags: [a, b, 3]
    notes:
      quant: "Q4_K_M"
""")
    a = d["models"]["a"]
    assert a["base_url"] == "http://localhost:8080/v1"
    assert a["context"] == 32768 and a["temperature"] == 0.2 and a["flag"] is True and a["nothing"] is None
    assert a["extra_body"] == {"thinking_budget": 2048, "x": "y z"}
    assert a["tags"] == ["a", "b", 3]
    assert a["notes"]["quant"] == "Q4_K_M"


def test_example_models_file_loads():
    m = load_models(ROOT / "models.example.yaml")
    assert len(m) >= 3
    assert all(v["api_key_env"] is None or v["api_key_env"].isupper() for v in m.values())


def test_unknown_model_key_rejected(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text("models:\n  x:\n    api_key: not-a-key\n")
    with pytest.raises(ValueError):
        load_models(p)


# ---------------------------------------------------------------- scoring
def test_extract_code_and_safety():
    assert "def f" in score.extract_code("text\n```python\ndef f():\n    pass\n```\nmore")
    assert score.extract_code("no code here") is None
    assert score.safety_screen("import subprocess\n") == "imports subprocess"
    assert score.safety_screen("import re\nre.compile('x')\n") is None
    assert "eval" in score.safety_screen("eval('1')")


def test_unsafe_code_is_not_run(tmp_path):
    suites = load_tasks([ROOT / "suites"])
    t = suites["code"]["tasks"]["01_roman"]
    marker = tmp_path / "ran"
    ok, note, _ = score.run_code_tests(t["dir"], f"import os\nos.system('touch {marker}')\n")
    assert not ok and note.startswith("unsafe") and not marker.exists()


def test_chat_expectations():
    ok, _ = score.score_chat({"json_fields": {"tier": "low"}}, '```json\n{"tier": "low"}\n```', [])
    assert ok
    ok, notes = score.score_chat({"calls": [{"tool": "t", "args": {"x": {"contain": ["ab"]}}}], "no_calls": ["u"]},
                                 "", [{"name": "t", "arguments": '{"x": "xxABxx"}'}])
    assert ok, notes
    ok, _ = score.score_chat({"no_markdown": True}, "- a bullet", [])
    assert not ok
    ok, _ = score.score_chat({"max_sentences": 1}, "One. Two.", [])
    assert not ok


def test_selftest_all_tasks_valid(capsys):
    assert cli.main(["selftest"]) == 0
    assert "all tasks valid" in capsys.readouterr().out


# ---------------------------------------------------------------- event parsers
def test_parse_opencode_events():
    ev = [json.dumps(e) for e in [
        {"type": "tool_use", "part": {"tool": "edit", "state": {"status": "completed", "input": {"a": 1}}}},
        {"type": "tool_use", "part": {"tool": "edit", "state": {"status": "error", "input": {"a": 1}}}},
        {"type": "step_finish", "part": {"tokens": {"input": 100, "output": 10, "reasoning": 5}}},
        {"type": "text", "part": {"text": "done"}}]] + ["not json"]
    r = extagents.parse_opencode_events(ev)
    assert (r["steps"], r["tool_calls"], r["failed_calls"], r["tokens_in"], r["tokens_out"], r["repeated_calls"], r["final"]) == (1, 2, 1, 100, 15, 1, "done")


def test_parse_claude_events():
    ev = [json.dumps(e) for e in [
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True}]}},
        {"type": "result", "result": "ok", "total_cost_usd": 0.01, "num_turns": 2, "usage": {"input_tokens": 10, "output_tokens": 5}}]]
    r = extagents.parse_claude_events(ev)
    assert (r["tool_calls"], r["failed_calls"], r["steps"], r["cost_usd"], r["final"]) == (1, 1, 2, 0.01, "ok")


# ---------------------------------------------------------------- full runs against the fake server
def _run(models_file, tmp_path, *extra):
    res = tmp_path / "results"
    rc = cli.main(["run", "--models", models_file, "--results", str(res), *extra])
    assert rc == 0
    return res, runner.load_records(res)


def test_code_suite_good_vs_bad(models_file, tmp_path):
    res, recs = _run(models_file, tmp_path, "--model", "fake-good,fake-bad", "--suite", "code", "--repeats", "2")
    good = [r for r in recs if r["model"] == "fake-good"]
    bad = [r for r in recs if r["model"] == "fake-bad"]
    assert len(good) == 16 and all(r["passed"] for r in good)
    assert not any(r["passed"] for r in bad)
    r = good[0]
    assert r["tokens_in"] == 100 and r["tokens_out"] > 0 and r["cost_usd"] > 0 and r["first_token_s"] is not None
    d = runner.run_dir(res, "fake-good", {"suite": "code", "id": "01_roman"}, 1)
    assert (d / "response.txt").exists() and (d / "solution.py").exists() and (d / "raw_response.json").exists()


def test_resume_skips_finished(models_file, tmp_path, capsys):
    _run(models_file, tmp_path, "--model", "fake-good", "--suite", "quick")
    capsys.readouterr()
    _run(models_file, tmp_path, "--model", "fake-good", "--suite", "quick")
    assert "finished 0 new runs" in capsys.readouterr().out


def test_chat_suites_pass_with_oracle(models_file, tmp_path):
    _, recs = _run(models_file, tmp_path, "--model", "fake-good", "--suite", "voice,labeling,quick")
    assert len(recs) == 12 + 12 + 6
    assert all(r["passed"] for r in recs), [(r["task"], r["note"]) for r in recs if not r["passed"]]


def test_agent_loop_good_and_failed_calls(models_file, tmp_path):
    _, recs = _run(models_file, tmp_path, "--model", "fake-good,fake-bad", "--suite", "agent")
    good = [r for r in recs if r["model"] == "fake-good"]
    assert len(good) == 5 and all(r["passed"] for r in good), [(r["task"], r["note"]) for r in good if not r["passed"]]
    assert all(r["failed_calls"] == 1 for r in good)  # the deliberately malformed edit_file call
    assert all(r["steps"] == 2 for r in good)
    assert not any(r["passed"] for r in recs if r["model"] == "fake-bad")


def test_empty_content_and_rate_limit(models_file, tmp_path):
    _, recs = _run(models_file, tmp_path, "--model", "fake-empty", "--suite", "quick")
    assert recs and all(r["status"] == "empty_content" and not r["passed"] for r in recs)
    _, recs = _run(models_file, tmp_path / "x", "--model", "fake-limit", "--suite", "quick")
    assert len(recs) == 1 and recs[0]["status"] == "rate_limited"  # the rest of its runs are not attempted


def test_max_parallel_default_is_one(models_file, tmp_path):
    fake_server.STATS.update(max_inflight=0)
    _run(models_file, tmp_path, "--model", "fake-good", "--suite", "quick")
    assert fake_server.STATS["max_inflight"] == 1


def test_rescore_and_report(models_file, tmp_path):
    res, recs = _run(models_file, tmp_path, "--model", "fake-good", "--suite", "code,agent", "--tasks", "01_roman,a1_bugfix_median")
    assert cli.main(["score", "--results", str(res)]) == 0
    assert all(r["rescored"] for r in runner.load_records(res))
    assert cli.main(["report", "--results", str(res)]) == 0
    md = (res / "report.md").read_text()
    html = (res / "report.html").read_text()
    assert "fake-good" in md and "Q4_K_M" in md and "hint" in md
    assert "viewport" in html and "<table" in html and "fake-good" in html


def test_list_and_dry_run(models_file, capsys):
    assert cli.main(["list", "--models", models_file]) == 0
    out = capsys.readouterr().out
    assert "code [code] 8 tasks" in out and "voice [chat]" in out and "fake-good" in out
    assert cli.main(["run", "--models", models_file, "--dry-run", "--suite", "agent"]) == 0
