"""minidb: a tiny in-memory database with a SQL-like query language.

Query syntax (keywords are case-insensitive):

    SELECT <columns> FROM <table>
        [WHERE <condition>]
        [ORDER BY <column> [ASC|DESC] [, ...]]
        [LIMIT <n>]

<columns> is `*` or a comma-separated list of column names.
<condition> combines comparisons `<column> <op> <value>` with AND / OR and
parentheses; AND binds tighter than OR. <op> is one of = != < <= > >=.
<value> is a number, a 'single-quoted string' ('' escapes a quote) or NULL
(NULL only with = and !=). A comparison where the row value is NULL is false,
except for `= NULL` and `!= NULL`. NULL sorts before every other value.
"""

import re


class QueryError(Exception):
    """Raised for any invalid query or table operation."""


KEYWORDS = {"SELECT", "FROM", "WHERE", "AND", "OR", "ORDER", "BY", "ASC", "DESC", "LIMIT", "NULL", "GROUP"}
AGGREGATES = {"COUNT", "SUM", "MIN", "MAX", "AVG"}

_TOKEN_RE = re.compile(r"""
    \s*(?:
        (?P<num>-?\d+(?:\.\d+)?)
      | '(?P<str>(?:[^']|'')*)'
      | (?P<op><=|>=|!=|=|<|>|\*|,|\(|\))
      | (?P<word>[A-Za-z_][A-Za-z0-9_]*)
    )""", re.VERBOSE)

COMPARATORS = {
    "=": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}


def tokenize(sql):
    tokens = []
    pos = 0
    sql = sql.strip()
    while pos < len(sql):
        m = _TOKEN_RE.match(sql, pos)
        if not m:
            raise QueryError(f"unexpected character at {pos}: {sql[pos]!r}")
        pos = m.end()
        if m.group("num") is not None:
            text = m.group("num")
            tokens.append(("num", float(text) if "." in text else int(text)))
        elif m.group("str") is not None:
            tokens.append(("str", m.group("str").replace("''", "'")))
        elif m.group("op") is not None:
            tokens.append(("op", m.group("op")))
        elif m.group("word").upper() in KEYWORDS:
            tokens.append(("kw", m.group("word").upper()))
        else:
            tokens.append(("name", m.group("word")))
    tokens.append(("end", None))
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def next(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def accept(self, kind, value=None):
        tok = self.peek()
        if tok[0] == kind and (value is None or tok[1] == value):
            self.pos += 1
            return tok
        return None

    def expect(self, kind, value=None):
        tok = self.accept(kind, value)
        if tok is None:
            raise QueryError(f"expected {value or kind}, got {self.peek()[1]!r}")
        return tok

    def parse_select(self):
        self.expect("kw", "SELECT")
        if self.accept("op", "*"):
            columns = None
        else:
            columns = [self.parse_item()]
            while self.accept("op", ","):
                columns.append(self.parse_item())
        self.expect("kw", "FROM")
        query = {"columns": columns, "table": self.expect("name")[1],
                 "where": None, "group_by": [], "order_by": [], "limit": None}
        if self.accept("kw", "WHERE"):
            query["where"] = self.parse_or()
        if self.accept("kw", "GROUP"):
            self.expect("kw", "BY")
            query["group_by"].append(self.expect("name")[1])
            while self.accept("op", ","):
                query["group_by"].append(self.expect("name")[1])
        if self.accept("kw", "ORDER"):
            self.expect("kw", "BY")
            query["order_by"].append(self.parse_order_item())
            while self.accept("op", ","):
                query["order_by"].append(self.parse_order_item())
        if self.accept("kw", "LIMIT"):
            n = self.expect("num")[1]
            if not isinstance(n, int) or n < 0:
                raise QueryError("LIMIT must be a non-negative integer")
            query["limit"] = n
        self.expect("end")
        return query

    def parse_item(self):
        name = self.expect("name")[1]
        if not self.accept("op", "("):
            return name
        func = name.upper()
        if func not in AGGREGATES:
            raise QueryError(f"unknown function {name!r}")
        if self.accept("op", "*"):
            if func != "COUNT":
                raise QueryError(f"{func}(*) is not allowed")
            arg = "*"
        else:
            arg = self.expect("name")[1]
        self.expect("op", ")")
        return Aggregate(func, arg)

    def parse_order_item(self):
        column = self.parse_item()
        if self.accept("kw", "DESC"):
            return (column, True)
        self.accept("kw", "ASC")
        return (column, False)

    def parse_or(self):
        node = self.parse_and()
        while self.accept("kw", "OR"):
            node = ("or", node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_comparison()
        while self.accept("kw", "AND"):
            node = ("and", node, self.parse_comparison())
        return node

    def parse_comparison(self):
        if self.accept("op", "("):
            node = self.parse_or()
            self.expect("op", ")")
            return node
        column = self.expect("name")[1]
        op = self.expect("op")[1]
        if op not in COMPARATORS:
            raise QueryError(f"bad operator {op!r}")
        tok = self.next()
        if tok[0] in ("num", "str"):
            value = tok[1]
        elif tok == ("kw", "NULL") and op in ("=", "!="):
            value = None
        else:
            raise QueryError(f"expected a value, got {tok[1]!r}")
        return ("cmp", column, op, value)


def matches(node, row):
    if node[0] == "and":
        return matches(node[1], row) and matches(node[2], row)
    if node[0] == "or":
        return matches(node[1], row) or matches(node[2], row)
    _, column, op, value = node
    if column not in row:
        raise QueryError(f"unknown column {column!r}")
    actual = row[column]
    if value is None or actual is None:
        return op in ("=", "!=") and COMPARATORS[op](actual, value)
    try:
        return COMPARATORS[op](actual, value)
    except TypeError:
        raise QueryError(f"cannot compare {column!r} with {value!r}") from None


class Aggregate(str):
    """An aggregate select item; its string value is the output key."""

    def __new__(cls, func, arg):
        obj = super().__new__(cls, f"{func}({arg})")
        obj.func = func
        obj.arg = arg
        return obj

    def compute(self, rows):
        if self.arg == "*":
            return len(rows)
        values = [r[self.arg] for r in rows if r[self.arg] is not None]
        if self.func == "COUNT":
            return len(values)
        if not values:
            return None
        if self.func in ("SUM", "AVG"):
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
                raise QueryError(f"{self} needs numeric values")
            return sum(values) if self.func == "SUM" else sum(values) / len(values)
        try:
            return min(values) if self.func == "MIN" else max(values)
        except TypeError:
            raise QueryError(f"cannot compare values in {self}") from None


def sort_key(value):
    return (value is not None, value)


class Database:
    def __init__(self):
        self.tables = {}

    def create_table(self, name, columns):
        if name in self.tables:
            raise QueryError(f"table {name!r} already exists")
        if not columns or len(set(columns)) != len(columns):
            raise QueryError("columns must be non-empty and unique")
        self.tables[name] = {"columns": list(columns), "rows": []}

    def insert(self, table, **values):
        t = self._table(table)
        unknown = set(values) - set(t["columns"])
        if unknown:
            raise QueryError(f"unknown columns {sorted(unknown)}")
        t["rows"].append({c: values.get(c) for c in t["columns"]})

    def _table(self, name):
        if name not in self.tables:
            raise QueryError(f"no such table {name!r}")
        return self.tables[name]

    def query(self, sql):
        q = Parser(tokenize(sql)).parse_select()
        table = self._table(q["table"])
        columns = q["columns"] or table["columns"]
        order_items = [c for c, _ in q["order_by"]]
        for c in columns + order_items + q["group_by"]:
            name = c.arg if isinstance(c, Aggregate) else c
            if name != "*" and name not in table["columns"]:
                raise QueryError(f"unknown column {name!r}")
        rows = list(table["rows"])
        if q["where"] is not None:
            rows = [r for r in rows if matches(q["where"], r)]
        grouped = q["group_by"] or any(isinstance(c, Aggregate) for c in columns + order_items)
        if grouped:
            if q["columns"] is None:
                raise QueryError("SELECT * cannot be used with GROUP BY or aggregates")
            for c in columns + order_items:
                if not isinstance(c, Aggregate) and c not in q["group_by"]:
                    raise QueryError(f"column {c!r} must appear in GROUP BY")
            groups = {}
            for r in rows:
                groups.setdefault(tuple(r[c] for c in q["group_by"]), []).append(r)
            if not q["group_by"]:
                groups = {(): rows}
            rows = []
            for key, members in groups.items():
                out = dict(zip(q["group_by"], key))
                for c in columns + order_items:
                    if isinstance(c, Aggregate) and c not in out:
                        out[c] = c.compute(members)
                rows.append(out)
        try:
            for column, descending in reversed(q["order_by"]):
                rows.sort(key=lambda r: sort_key(r[column]), reverse=descending)
        except TypeError:
            raise QueryError("cannot sort mixed types") from None
        if q["limit"] is not None:
            rows = rows[:q["limit"]]
        return [{str(c): r[c] for c in columns} for r in rows]
