Write a Python module that will be saved as `solution.py`.

Implement a safe arithmetic expression evaluator:

```python
class EvalError(Exception): ...

def evaluate(expr: str, variables: dict[str, int | float] | None = None) -> int | float: ...
```

Grammar:
- Numbers: integer literals (`42`) and decimal literals (`3.5`, `.5`, `2.`). Integer literals are Python `int`, decimal literals are `float`. No exponent notation, no underscores.
- Identifiers: `[A-Za-z_][A-Za-z0-9_]*`, looked up in `variables`.
- Binary operators `+ - * / // % **`, unary `+` and `-`, parentheses.
- Function calls: `min(a, b, ...)` and `max(a, b, ...)` with one or more arguments, `abs(x)` with exactly one argument.
- Whitespace (spaces and tabs) is allowed between tokens.

Precedence and associativity must match Python: `**` binds tightest and is right-associative, and binds tighter than a unary operator on its left (`-2 ** 2 == -4`) but allows a unary operator on its right (`2 ** -1 == 0.5`); then unary `+ -`; then `* / // %` (left-associative); then `+ -` (left-associative).

For every valid expression the result (value and type) must equal what Python would compute for the same expression.

Raise `EvalError` (and no other exception type) for: empty or whitespace-only input, any syntax error (including implicit multiplication such as `2(3)` or `2 3`), unknown variables, unknown functions, wrong number of arguments, division or modulo by zero, and any other arithmetic error Python would raise (for example overflow).

Do not use `eval`, `exec`, `compile`, or the `ast` module.
