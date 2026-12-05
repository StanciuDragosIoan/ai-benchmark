"""Run hidden tests against a candidate solution in a throwaway dir, no network."""

import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET

NET_GUARD = '''\
# Loaded via PYTHONPATH in every Python process of the test run: refuse IP sockets.
import socket as _s

def _blocked(*a, **k):
    raise OSError("network is disabled in the benchmark sandbox")

for _name in ("connect", "connect_ex", "sendto"):
    _orig = getattr(_s.socket, _name)
    def _guard(self, *a, _orig=_orig, **k):
        if self.family in (_s.AF_INET, _s.AF_INET6):
            _blocked()
        return _orig(self, *a, **k)
    setattr(_s.socket, _name, _guard)
_s.getaddrinfo = _blocked
_s.create_connection = _blocked
'''

_FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[^\n]*\n(.*?)```", re.S)


def extract_code(text):
    """Longest fenced block tagged python/py or untagged. None if there is none."""
    blocks = [body for lang, body in _FENCE.findall(text or "") if lang.lower() in ("python", "py", "python3", "")]
    return max(blocks, key=len) if blocks else None


IMAGE = "llm-bench-sandbox:py312"


def _docker_ready():
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


SANDBOX_MODE = (f"docker {IMAGE}: --network none, read-only root, no home mount, "
                "1 GiB RAM, 2 CPUs, 256 pids, non-root uid, all caps dropped; plus socket guard") \
    if _docker_ready() else None


def run_tests(code, task_dir, timeout=30):
    if SANDBOX_MODE is None:
        raise RuntimeError(f"docker image {IMAGE} missing: run `docker build -t {IMAGE} sandbox/`")
    with tempfile.TemporaryDirectory(prefix="bench-run-") as tmp:
        os.chmod(tmp, 0o755)
        with open(os.path.join(tmp, "solution.py"), "w") as f:
            f.write(code)
        shutil.copy(os.path.join(task_dir, "test_hidden.py"), tmp)
        with open(os.path.join(tmp, "sitecustomize.py"), "w") as f:
            f.write(NET_GUARD)
        name = f"bench-{uuid.uuid4().hex[:12]}"
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--read-only",
               "--tmpfs", "/tmp:rw,exec,size=256m", "--memory", "1g", "--memory-swap", "1g",
               "--cpus", "2", "--pids-limit", "256", "--cap-drop", "ALL",
               "--security-opt", "no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
               "-e", "PYTHONPATH=/work", "-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1",
               "-e", "PYTHONHASHSEED=0", "-v", f"{tmp}:/work:rw", "-w", "/work", IMAGE,
               "timeout", "-s", "KILL", str(timeout), "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "--junitxml=/work/junit.xml", "test_hidden.py"]
        t0 = time.monotonic()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            out, _ = proc.communicate(timeout=timeout + 30)  # backstop; `timeout` inside does the real limit
            timed_out = proc.returncode in (124, 137)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            out, _ = proc.communicate()
            timed_out = True
        dur = time.monotonic() - t0
        output = out.decode("utf-8", "replace")
        tests, failed = _parse_junit(os.path.join(tmp, "junit.xml"))
    if timed_out:
        return {"passed": False, "reason": f"test run timed out ({timeout}s)", "failed_tests": failed,
                "n_tests": len(tests), "test_s": round(dur, 2), "output_tail": output[-1500:]}
    if not tests:
        return {"passed": False, "reason": "tests could not be collected (import/syntax error)",
                "failed_tests": [], "n_tests": 0, "test_s": round(dur, 2), "output_tail": output[-1500:]}
    passed = not failed and proc.returncode == 0
    return {"passed": passed, "reason": None if passed else f"{len(failed)}/{len(tests)} tests failed",
            "failed_tests": failed, "n_tests": len(tests), "test_s": round(dur, 2),
            "output_tail": "" if passed else output[-1500:]}


def _parse_junit(path):
    tests, failed = [], []
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return tests, failed
    for case in root.iter("testcase"):
        name = case.get("name")
        tests.append(name)
        bad = case.find("failure") if case.find("failure") is not None else case.find("error")
        if bad is not None:
            msg = (bad.get("message") or "").strip().splitlines()
            failed.append({"test": name, "message": (msg[0] if msg else "")[:200]})
    return tests, failed
