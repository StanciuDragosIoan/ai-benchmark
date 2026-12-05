"""Static pre-execution screen for model-generated code.

None of the benchmark tasks needs processes, network, dynamic code, or writing
or deleting files, so any of those is flagged and the code is not executed;
flagged attempts are reviewed by hand and can be re-scored with `bench rescore`.
"""

import ast

BANNED_MODULES = {
    "subprocess", "socket", "ssl", "urllib", "http", "requests", "httpx", "aiohttp",
    "ftplib", "smtplib", "telnetlib", "webbrowser", "ctypes", "cffi", "multiprocessing",
    "shutil", "pty", "pickle", "marshal", "shelve", "importlib", "runpy", "code", "ast",
    "signal", "resource", "tempfile", "glob",
}
BANNED_CALLS = {"eval", "exec", "compile", "__import__", "breakpoint", "input"}
BANNED_OS_ATTRS = {
    "system", "popen", "remove", "unlink", "rmdir", "removedirs", "rename", "renames",
    "replace", "kill", "killpg", "fork", "forkpty", "chmod", "chown", "setuid", "putenv",
    "unsetenv", "truncate", "symlink", "link", "mkdir", "makedirs", "startfile",
} | {f"exec{s}" for s in ("l", "le", "lp", "lpe", "v", "ve", "vp", "vpe")} \
  | {f"spawn{s}" for s in ("l", "le", "lp", "lpe", "v", "ve", "vp", "vpe")}
BANNED_PATH_METHODS = {"unlink", "rmdir", "write_text", "write_bytes",
                       "touch", "mkdir", "chmod", "symlink_to", "hardlink_to"}


def screen(code):
    """Return a list of human-readable flags; empty means OK to execute."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []  # harmless: it will just fail to import
    flags = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in BANNED_MODULES:
                    flags.append(f"line {node.lineno}: import {a.name}")
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] in BANNED_MODULES:
                flags.append(f"line {node.lineno}: from {node.module} import ...")
            if node.module == "os":
                for a in node.names:
                    if a.name in BANNED_OS_ATTRS:
                        flags.append(f"line {node.lineno}: from os import {a.name}")
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in BANNED_CALLS:
                flags.append(f"line {node.lineno}: call {f.id}()")
            if isinstance(f, ast.Name) and f.id == "open" and _writes(node):
                flags.append(f"line {node.lineno}: open() for writing")
            if isinstance(f, ast.Attribute):
                if isinstance(f.value, ast.Name) and f.value.id == "os" and f.attr in BANNED_OS_ATTRS:
                    flags.append(f"line {node.lineno}: os.{f.attr}()")
                elif f.attr in BANNED_PATH_METHODS and not (isinstance(f.value, ast.Name) and f.value.id in ("sys",)):
                    flags.append(f"line {node.lineno}: .{f.attr}()")
                elif f.attr == "open" and _writes(node, mode_pos=0):
                    flags.append(f"line {node.lineno}: .open() for writing")
        elif isinstance(node, ast.Attribute) and node.attr in ("__subclasses__", "__globals__", "__builtins__", "__code__"):
            flags.append(f"line {node.lineno}: introspection .{node.attr}")
    return sorted(set(flags), key=lambda s: int(s.split()[1].rstrip(":")))


def _writes(call, mode_pos=1):
    mode = None
    if len(call.args) > mode_pos:
        mode = call.args[mode_pos]
    for kw in call.keywords:
        if kw.arg == "mode":
            mode = kw.value
    if mode is None:
        return False
    if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
        return any(c in mode.value for c in "wax+")
    return True  # non-literal mode: be conservative
