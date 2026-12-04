"""Scoring: code (hidden unit tests), agent (checks on a work dir), chat (expectations on a reply)."""
import ast
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CLEAN_ENV = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR")}

# ---------------------------------------------------------------- code (single-shot)
FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\n(.*?)```", re.S)
BANNED_IMPORTS = {"subprocess", "socket", "shutil", "ctypes", "multiprocessing", "http", "urllib", "requests", "ftplib", "smtplib"}
BANNED_NAMES = {"eval", "exec", "compile", "__import__", "open"}  # bare calls (re.compile is fine)
BANNED_ATTRS = {"system", "popen", "remove", "rmtree", "unlink", "rmdir", "kill"}


def extract_code(text):
    """Best code block from a reply: first fenced block that defines something, else the last block, else None."""
    blocks = [(lang.lower(), body) for lang, body in FENCE.findall(text or "")]
    py = [b for lang, b in blocks if lang in ("python", "py", "python3", "")]
    for b in py:
        if re.search(r"^\s*(def|class|async def)\s", b, re.M):
            return b
    if py:
        return py[-1]
    if blocks:
        return blocks[-1][1]
    if re.search(r"^\s*(def|class)\s", text or "", re.M):
        return text
    return None


def safety_screen(code):
    """Return a reason string if the code does something no task needs (process, network, file deletion, eval)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None  # the test run reports the syntax error
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in BANNED_IMPORTS:
                    return f"imports {a.name}"
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in BANNED_IMPORTS:
            return f"imports {node.module}"
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in BANNED_NAMES:
                return f"calls {f.id}()"
            if isinstance(f, ast.Attribute) and f.attr in BANNED_ATTRS:
                return f"calls .{f.attr}()"
    return None


def run_code_tests(task_dir, code, timeout=30):
    """-> (passed, note, output). Runs <task_dir>/test.py against solution.py in a temp dir."""
    task_dir = Path(task_dir)
    reason = safety_screen(code)
    if reason:
        return False, "unsafe: " + reason + " (not executed)", ""
    with tempfile.TemporaryDirectory(prefix="llmbench-") as tmp:
        tmp = Path(tmp)
        (tmp / "solution.py").write_text(code)
        shutil.copy(task_dir / "test.py", tmp / "test.py")
        try:
            r = subprocess.run([sys.executable, "-E", "-s", "test.py"], cwd=tmp, capture_output=True, text=True,
                               timeout=timeout, env=CLEAN_ENV)
        except subprocess.TimeoutExpired:
            return False, f"tests timed out after {timeout}s", ""
    out = (r.stdout + r.stderr)[-600:]
    if r.returncode == 0:
        return True, "hidden tests pass", out
    m = re.findall(r"^(?:FAIL|ERROR): (\S+)", r.stderr, re.M)
    last = r.stderr.strip().splitlines()[-1:] or [""]
    return False, ("failed: " + ",".join(m[:4]) if m else "tests fail") + " | " + last[0][:120], out


# ---------------------------------------------------------------- agent
def _sh(cmd, cwd, timeout=60):
    cmd = cmd.replace("{py}", sys.executable)
    env = dict(CLEAN_ENV, PYTHONDONTWRITEBYTECODE="1")
    try:
        return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", "timeout")


def _matching(workdir, pattern):
    out = []
    for p in sorted(Path(workdir).rglob(pattern)):
        rel = p.relative_to(workdir)
        if p.is_file() and not any(part in (".git", "__pycache__") for part in rel.parts):
            out.append(p)
    return out


def final_lines(text):
    return [l for l in (text or "").splitlines() if l.strip()]


def score_agent(task, workdir, final_text):
    """Run the task's checks. -> (passed, [notes]). Hidden files are copied in for the check and removed after."""
    workdir, tdir = Path(workdir), Path(task["dir"])
    notes, ok = [], True
    for chk in task.get("checks", []):
        t = chk["type"]
        good, note = True, t
        if t == "protect":
            bad = [f for f in chk["files"] if not (workdir / f).exists() or
                   (workdir / f).read_bytes() != (tdir / "fixture" / f).read_bytes()]
            good, note = not bad, "protected files unchanged" if not bad else "protected file edited: " + ",".join(bad)
        elif t in ("cmd", "hidden"):
            copied = []
            if t == "hidden":
                for src in sorted((tdir / "hidden").rglob("*")):
                    if src.is_file():
                        dst = workdir / src.relative_to(tdir / "hidden")
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy(src, dst)
                        copied.append(dst)
            r = _sh(chk["run"], workdir, chk.get("timeout", 60))
            for c in copied:
                c.unlink(missing_ok=True)
            good = r.returncode == 0
            if good and "stdout_equals" in chk:
                good = r.stdout.strip() == chk["stdout_equals"]
            tail = (r.stdout + r.stderr).strip()[-100:].replace("\n", " ")
            note = f"{t}: `{chk['run'][:40]}` " + ("ok" if good else f"failed rc={r.returncode} {tail}")
        elif t == "absent":
            hits = [p.name for p in _matching(workdir, chk.get("glob", "*")) if chk["text"] in p.read_text(errors="replace")]
            good, note = not hits, f"'{chk['text']}' absent" if not hits else f"'{chk['text']}' remains in {','.join(hits)}"
        elif t == "present":
            hits = [p.name for p in _matching(workdir, chk.get("glob", "*")) if chk["text"] in p.read_text(errors="replace")]
            good, note = len(hits) >= chk.get("min_files", 1), f"'{chk['text']}' in {len(hits)} files"
        elif t == "file_contains":
            p = workdir / chk["path"]
            good = p.exists() and chk["text"].lower() in p.read_text(errors="replace").lower()
            note = f"{chk['path']} contains '{chk['text']}'" if good else f"{chk['path']} missing or lacks '{chk['text']}'"
        elif t == "min_matches":
            p = workdir / chk["path"]
            n = len(re.findall(chk["regex"], p.read_text(errors="replace"))) if p.exists() else 0
            good, note = n >= chk["min"], f"{chk['path']}: {n} matches of /{chk['regex']}/ (need {chk['min']})"
        elif t == "final_lines":
            ls = final_lines(final_text)
            good = len(ls) == chk["count"]
            if chk.get("bullets"):
                good = good and all(re.match(r"\s*[-*•]\s+\S", l) for l in ls)
            note = f"final message: {len(ls)} lines" + ("" if good else " (format wrong)")
        else:
            good, note = False, "unknown check type " + t
        notes.append(("ok " if good else "FAIL ") + note)
        ok = ok and good
    return ok, notes


# ---------------------------------------------------------------- chat expectations
def sentence_count(text):
    return len([s for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s.strip()])


def _json_obj(text):
    t = (text or "").strip()
    m = FENCE.search(t)
    if m:
        t = m.group(2).strip()
    try:
        return json.loads(t)
    except ValueError:
        i, j = t.find("{"), t.rfind("}")
        if i >= 0 and j > i:
            try:
                return json.loads(t[i:j + 1])
            except ValueError:
                return None
    return None


def _dig(obj, path):
    for part in path.split("."):
        if isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            return None
    return obj


def score_chat(expect, content, tool_calls):
    """expect keys (all optional): contains_all, contains_any, not_contains, regex, equals, json_valid,
    json_fields {path: value}, max_sentences, max_chars, no_markdown, calls [{tool,args:{k:{contain:[..]}|value}}],
    exact_calls (int), no_calls [tool]. -> (passed, [notes])."""
    content = content or ""
    low = content.lower()
    notes = []

    def chk(good, note):
        notes.append(("ok " if good else "FAIL ") + note)

    for s in expect.get("contains_all", []):
        chk(s.lower() in low, f"contains '{s}'")
    if expect.get("contains_any"):
        chk(any(s.lower() in low for s in expect["contains_any"]), "contains any of " + "/".join(expect["contains_any"]))
    for s in expect.get("not_contains", []):
        chk(s.lower() not in low, f"does not contain '{s}'")
    if "regex" in expect:
        chk(re.search(expect["regex"], content, re.S) is not None, f"matches /{expect['regex']}/")
    if "equals" in expect:
        norm = lambda x: re.sub(r"[\s.`'\"*]+", " ", x).strip().lower()
        chk(norm(content) == norm(str(expect["equals"])), f"equals '{expect['equals']}'")
    if expect.get("json_valid") or expect.get("json_fields"):
        obj = _json_obj(content)
        chk(obj is not None, "valid JSON")
        for path, want in (expect.get("json_fields") or {}).items():
            got = _dig(obj, path) if obj is not None else None
            chk(got == want, f"json {path} == {want!r} (got {got!r})")
    if "max_sentences" in expect:
        chk(sentence_count(content) <= expect["max_sentences"], f"<= {expect['max_sentences']} sentences")
    if "max_chars" in expect:
        chk(len(content) <= expect["max_chars"], f"<= {expect['max_chars']} chars")
    if expect.get("no_markdown"):
        chk(not re.search(r"(^|\n)\s*([-*#]|\d+\.)\s|\*\*|`", content), "no markdown")
    parsed = []
    for c in tool_calls or []:
        try:
            args = json.loads(c.get("arguments") or "{}")
        except ValueError:
            args = {"_invalid_json": c.get("arguments")}
        parsed.append((c.get("name"), args))
    for want in expect.get("calls", []):
        hits = [a for n, a in parsed if n == want["tool"]]
        good = bool(hits)
        for k, spec in (want.get("args") or {}).items():
            if not hits:
                break
            if isinstance(spec, dict):
                need = spec.get("contain", [])
                good = good and any(all(re.search(p, str(a.get(k, "")), re.I) for p in need) for a in hits)
            else:
                good = good and any(str(a.get(k)).lower() == str(spec).lower() for a in hits)
        chk(good, f"called {want['tool']}" + (f" with {want['args']}" if want.get("args") else ""))
    if "exact_calls" in expect:
        chk(len(parsed) == expect["exact_calls"], f"exactly {expect['exact_calls']} tool call(s) (got {len(parsed)})")
    for t in expect.get("no_calls", []):
        chk(all(n != t for n, _ in parsed), f"did not call {t}")
    if not notes:
        notes.append("FAIL no expectations defined")
    return all(n.startswith("ok") for n in notes), notes
