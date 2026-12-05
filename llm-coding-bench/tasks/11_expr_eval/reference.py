import re


class EvalError(Exception):
    pass


_TOKEN = re.compile(r"\s*(?:(\d+\.\d*|\.\d+)|(\d+)|([A-Za-z_][A-Za-z0-9_]*)|(\*\*|//|[-+*/%(),]))")
_FUNCS = {"min": (1, None, min), "max": (1, None, max), "abs": (1, 1, abs)}


def _tokenize(s):
    pos, out = 0, []
    s = s.rstrip(" \t")
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m:
            raise EvalError(f"bad character at {pos}")
        pos = m.end()
        f, i, name, op = m.groups()
        if f is not None:
            out.append(("num", float(f)))
        elif i is not None:
            out.append(("num", int(i)))
        elif name is not None:
            out.append(("name", name))
        else:
            out.append(("op", op))
    out.append(("end", None))
    return out


class _P:
    def __init__(self, toks, variables):
        self.t = toks
        self.i = 0
        self.v = variables

    def peek(self):
        return self.t[self.i]

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, op):
        tok = self.take()
        if tok != ("op", op):
            raise EvalError(f"expected {op!r}")

    def expr(self):
        val = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            rhs = self.term()
            val = val + rhs if op == "+" else val - rhs
        return val

    def term(self):
        val = self.unary()
        while self.peek() in (("op", "*"), ("op", "/"), ("op", "//"), ("op", "%")):
            op = self.take()[1]
            rhs = self.unary()
            if op == "*":
                val = val * rhs
            elif op == "/":
                val = val / rhs
            elif op == "//":
                val = val // rhs
            else:
                val = val % rhs
        return val

    def unary(self):
        if self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            val = self.unary()
            return +val if op == "+" else -val
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == ("op", "**"):
            self.take()
            exp = self.unary()
            return base ** exp
        return base

    def atom(self):
        kind, val = self.take()
        if kind == "num":
            return val
        if kind == "name":
            if self.peek() == ("op", "("):
                self.take()
                if val not in _FUNCS:
                    raise EvalError(f"unknown function {val}")
                args = [self.expr()]
                while self.peek() == ("op", ","):
                    self.take()
                    args.append(self.expr())
                self.expect(")")
                lo, hi, fn = _FUNCS[val]
                if len(args) < lo or (hi is not None and len(args) > hi):
                    raise EvalError("wrong number of arguments")
                return fn(args) if val != "abs" else fn(args[0])
            if self.v is None or val not in self.v:
                raise EvalError(f"unknown variable {val}")
            return self.v[val]
        if (kind, val) == ("op", "("):
            inner = self.expr()
            self.expect(")")
            return inner
        raise EvalError("unexpected token")


def evaluate(expr, variables=None):
    if not isinstance(expr, str):
        raise EvalError("not a string")
    toks = _tokenize(expr)
    p = _P(toks, variables)
    if p.peek()[0] == "end":
        raise EvalError("empty")
    try:
        val = p.expr()
    except EvalError:
        raise
    except (ArithmeticError, ValueError, TypeError) as e:
        raise EvalError(str(e)) from e
    if p.peek()[0] != "end":
        raise EvalError("trailing input")
    if isinstance(val, complex):
        raise EvalError("complex result")
    return val
