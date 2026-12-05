import time

import pytest
from solution import CycleError, MissingDependency, resolve


def test_simple_chain():
    assert resolve({"a": ["b"], "b": ["c"], "c": []}, ["a"]) == ["c", "b", "a"]


def test_exact_dfs_order():
    pk = {
        "app": ["web", "db", "log"],
        "web": ["http", "log"],
        "db": ["log", "net"],
        "http": ["net"],
        "net": [],
        "log": [],
        "unused": ["net"],
    }
    assert resolve(pk, ["app"]) == ["net", "http", "log", "web", "db", "app"]


def test_multiple_targets_and_duplicates():
    pk = {"a": ["c"], "b": ["c", "d"], "c": [], "d": [], "e": []}
    assert resolve(pk, ["b", "a", "b", "e"]) == ["c", "d", "b", "a", "e"]


def test_empty_targets():
    assert resolve({"a": []}, []) == []


def test_missing_target():
    with pytest.raises(MissingDependency) as ei:
        resolve({"a": []}, ["a", "zzz"])
    assert ei.value.package == "zzz" and ei.value.required_by is None


def test_missing_dependency():
    with pytest.raises(MissingDependency) as ei:
        resolve({"a": ["b"], "b": ["c", "x"], "c": []}, ["a"])
    assert ei.value.package == "x" and ei.value.required_by == "b"


def test_self_cycle():
    with pytest.raises(CycleError) as ei:
        resolve({"a": ["a"]}, ["a"])
    assert ei.value.cycle == ["a", "a"]


def test_cycle_path():
    pk = {"a": ["b"], "b": ["c"], "c": ["d"], "d": ["b"]}
    with pytest.raises(CycleError) as ei:
        resolve(pk, ["a"])
    assert ei.value.cycle == ["b", "c", "d", "b"]


def test_diamond_is_not_a_cycle():
    pk = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}
    assert resolve(pk, ["a"]) == ["d", "b", "c", "a"]


def test_error_reported_in_walk_order():
    # cycle is reached before the missing package
    pk = {"a": ["b", "m"], "b": ["b"]}
    with pytest.raises(CycleError):
        resolve(pk, ["a"])
    pk = {"a": ["m", "b"], "b": ["b"]}
    with pytest.raises(MissingDependency):
        resolve(pk, ["a"])


def test_cycle_found_via_second_target():
    pk = {"x": [], "a": ["x", "b"], "b": ["c"], "c": ["a"]}
    with pytest.raises(CycleError) as ei:
        resolve(pk, ["x", "a"])
    assert ei.value.cycle == ["a", "b", "c", "a"]


def test_exceptions_are_exceptions():
    assert issubclass(MissingDependency, Exception)
    assert issubclass(CycleError, Exception)


def test_deep_chain_no_recursion_error():
    n = 100_000
    pk = {f"p{i}": [f"p{i + 1}"] for i in range(n)}
    pk[f"p{n}"] = []
    t0 = time.perf_counter()
    out = resolve(pk, ["p0"])
    assert out[0] == f"p{n}" and out[-1] == "p0" and len(out) == n + 1
    assert time.perf_counter() - t0 < 5


def test_deep_cycle():
    n = 50_000
    pk = {f"p{i}": [f"p{i + 1}"] for i in range(n)}
    pk[f"p{n}"] = ["p10"]
    with pytest.raises(CycleError) as ei:
        resolve(pk, ["p0"])
    assert ei.value.cycle[0] == "p10" and ei.value.cycle[-1] == "p10"
    assert len(ei.value.cycle) == n - 10 + 2


def test_wide_graph_performance():
    n = 3000
    pk = {f"n{i}": [f"n{j}" for j in range(max(0, i - 30), i)] for i in range(n)}
    t0 = time.perf_counter()
    out = resolve(pk, [f"n{n - 1}"])
    assert out == [f"n{i}" for i in range(n)]
    assert time.perf_counter() - t0 < 5
