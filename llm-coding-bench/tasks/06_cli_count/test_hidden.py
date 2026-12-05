import subprocess
import sys
from pathlib import Path

import pytest

SOL = str(Path(__file__).with_name("solution.py"))


def run(args, stdin=b"", cwd=None):
    p = subprocess.run([sys.executable, SOL, *args], input=stdin, capture_output=True, cwd=cwd, timeout=10)
    return p.returncode, p.stdout.decode(), p.stderr.decode()


@pytest.fixture
def files(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"hello world\nfoo\n")
    (tmp_path / "b.txt").write_bytes(b"one two  three\tfour")
    (tmp_path / "e.txt").write_bytes(b"")
    return tmp_path


def test_single_file_all(files):
    code, out, err = run(["a.txt"], cwd=files)
    assert code == 0
    assert out == "2 3 16 a.txt\n"


def test_stdin_implicit():
    code, out, _ = run([], stdin=b"a b\nc\n")
    assert code == 0
    assert out == "2 3 6\n"


def test_stdin_dash(files):
    code, out, _ = run(["-l", "-"], stdin=b"x\ny\n", cwd=files)
    assert out == "2 -\n"


def test_selected_order(files):
    code, out, _ = run(["-c", "-l", "a.txt"], cwd=files)
    assert out == "2 16 a.txt\n"
    code, out, _ = run(["--words", "b.txt"], cwd=files)
    assert out == "4 b.txt\n"


def test_multiple_files_total_auto(files):
    code, out, _ = run(["a.txt", "b.txt", "e.txt"], cwd=files)
    assert code == 0
    assert out.splitlines() == ["2 3 16 a.txt", "0 4 19 b.txt", "0 0 0 e.txt", "2 7 35 total"]


def test_total_always_never(files):
    _, out, _ = run(["--total", "always", "-w", "a.txt"], cwd=files)
    assert out.splitlines() == ["3 a.txt", "3 total"]
    _, out, _ = run(["--total=never", "a.txt", "b.txt"], cwd=files)
    assert out.splitlines() == ["2 3 16 a.txt", "0 4 19 b.txt"]
    _, out, _ = run(["--total", "always"], stdin=b"z")
    assert out.splitlines() == ["0 1 1", "0 1 1 total"]


def test_missing_file(files):
    code, out, err = run(["a.txt", "nope.txt", "b.txt"], cwd=files)
    assert code == 1
    assert out.splitlines() == ["2 3 16 a.txt", "0 4 19 b.txt", "2 7 35 total"]
    assert err.strip() == "count: nope.txt: No such file or directory"


def test_directory_error(files):
    (files / "d").mkdir()
    code, out, err = run(["d", "a.txt"], cwd=files)
    assert code == 1
    assert err.startswith("count: d: ")
    assert "a.txt" in out


def test_bad_option(files):
    code, _, _ = run(["--bogus", "a.txt"], cwd=files)
    assert code == 2
    code, _, _ = run(["--total", "sometimes", "a.txt"], cwd=files)
    assert code == 2


def test_binary_and_unicode(files):
    (files / "u.bin").write_bytes("ă î\n".encode() + b"\xff\xfe\x00 x\n")
    _, out, _ = run(["u.bin"], cwd=files)
    assert out == "2 4 12 u.bin\n"


def test_main_in_process(files, monkeypatch, capsys):
    import io
    import importlib.util
    spec = importlib.util.spec_from_file_location("solution_mod", SOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.chdir(files)
    assert mod.main(["-l", "a.txt"]) == 0
    assert capsys.readouterr().out == "2 a.txt\n"
    assert mod.main(["missing"]) == 1
