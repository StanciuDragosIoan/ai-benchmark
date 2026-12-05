import re
from pathlib import Path

import pytest
from solution import EvalError, evaluate

CASES = [
    "1 + 2 * 3",
    "(1 + 2) * 3",
    "10 / 4",
    "10 // 4",
    "-7 // 2",
    "-7 % 3",
    "7 % -3",
    "2 ** 10",
    "2 ** 3 ** 2",
    "-2 ** 2",
    "(-2) ** 2",
    "2 ** -1",
    "2 ** -2 ** 2",
    "- - 3",
    "+-+3",
    "1 - 2 - 3",
    "100 / 10 / 5",
    "2 * 3 % 4",
    ".5 + 2.",
    "3.0 * 2",
    "1.5 // 1",
    "min(3, 1, 2)",
    "abs(-3.5) + abs(2)",
    "max(min(4, 9), -2 * 3) ** 2",
    "10 - min(2, 3) * (4 - 1)",
    "\t1\t+ 2 ",
    "2 ** 0.5",
    "7 * -1",
    "4 ** .5",
    "-(3)",
    "0 ** 0",
]


@pytest.mark.parametrize("expr", CASES)
def test_matches_python(expr):
    expected = eval(expr, {"__builtins__": {}}, {"min": min, "max": max, "abs": abs})
    got = evaluate(expr)
    assert got == expected and type(got) is type(expected), (got, expected)


def test_single_arg_min_max():
    assert evaluate("max(1)") == 1
    assert evaluate("min(-2.5)") == -2.5


def test_variables():
    v = {"x": 3, "y_2": 0.5, "_z": -2}
    assert evaluate("x * y_2 + _z", v) == 3 * 0.5 + -2
    assert evaluate("x ** 2 - _z", v) == 11
    assert type(evaluate("x", v)) is int


@pytest.mark.parametrize("expr", [
    "", "   ", "1 +", "* 2", "(1 + 2", "1 + 2)", "()", "2(3)", "2 3", "x y",
    "1 ++", "min()", "abs(1, 2)", "foo(1)", "unknown", "1 / 0", "1 // 0", "5 % 0",
    "1 ** ", "1..2", "1.2.3", "3 $ 4", "max(1,)", "max(,1)", "abs", "1e5", "1_000",
    "(-8) ** (1/3) + 1 / 0", "10.0 ** 400", "0 ** -1", "min(1 2)", "a.b",
])
def test_errors(expr):
    with pytest.raises(EvalError):
        evaluate(expr, {"x": 1, "y": 2, "a": 1})


def test_unknown_variable_without_dict():
    with pytest.raises(EvalError):
        evaluate("x + 1")


def test_eval_error_is_exception():
    assert issubclass(EvalError, Exception)


def test_big_ints_are_exact():
    assert evaluate("2 ** 100 + 1") == 2 ** 100 + 1
    assert evaluate("123456789123456789 * 987654321987654321") == 123456789123456789 * 987654321987654321


def test_no_eval_in_source():
    src = Path(__file__).with_name("solution.py").read_text()
    assert not re.search(r"(?<![\w.])(eval|exec|compile)\s*\(", src)
    assert not re.search(r"^\s*(import ast|from ast )", src, re.M)
