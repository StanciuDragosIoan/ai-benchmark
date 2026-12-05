Write a Python module that will be saved as `solution.py`.

Below is an existing module, `minidb`. Read it, then return the complete module with a new feature added: `GROUP BY` and aggregate functions. Everything that works today must keep working exactly as it does.

Feature specification:

1. A select-list item may now also be an aggregate: `COUNT(*)`, `COUNT(col)`, `SUM(col)`, `MIN(col)`, `MAX(col)`, `AVG(col)`. Function names are case-insensitive. `*` is only allowed with `COUNT`. An unknown function name raises `QueryError`.
2. The key of an aggregate in the result dicts is the function name in uppercase followed by the argument as written in parentheses, without spaces, for example `"COUNT(*)"`, `"SUM(price)"` (also for `sum( price )` in the query). Result dict keys are in select-list order.
3. New optional clause `GROUP BY <column> [, <column> ...]`, placed after `WHERE` and before `ORDER BY`. `GROUP` is a new keyword.
4. Evaluation order: `WHERE` filters rows first. With `GROUP BY`, the remaining rows are grouped by the values of the GROUP BY columns (NULL is a group value like any other) and there is one result row per group, in order of each group's first row. Without `GROUP BY`, a query whose select list or ORDER BY contains an aggregate treats all remaining rows as one group and returns exactly one row, even when no rows remain. Then `ORDER BY`, then `LIMIT`.
5. Aggregates ignore NULL values. `COUNT(*)` counts rows; `COUNT(col)` counts non-NULL values. `SUM`, `MIN`, `MAX`, `AVG` return `None` when there are no non-NULL values. `SUM` returns the Python `sum` of the values (so ints stay ints); `AVG` returns `sum / count` (a float). `SUM` or `AVG` over a non-numeric value raises `QueryError`.
6. In a grouped or aggregated query, every plain column in the select list or in ORDER BY must be one of the GROUP BY columns, otherwise `QueryError`. `SELECT *` is not allowed in such a query (`QueryError`). Unknown columns anywhere (select list, aggregate argument, GROUP BY, ORDER BY) raise `QueryError`.
7. `ORDER BY` items in a grouped or aggregated query may be GROUP BY columns or aggregates (with optional `ASC`/`DESC`). An aggregate in ORDER BY does not have to appear in the select list. Sorting uses the same rules as today (NULL first, stable).
8. Queries with no `GROUP BY` and no aggregate behave exactly as before.

Example:

```python
db = Database()
db.create_table("sales", ["region", "item", "qty", "price"])
db.insert("sales", region="north", item="a", qty=2, price=10)
db.insert("sales", region="south", item="b", qty=1, price=5)
db.insert("sales", region="north", item="b", qty=5, price=None)
db.query("SELECT region, COUNT(*), sum(qty) FROM sales GROUP BY region ORDER BY SUM(qty) DESC")
# [{"region": "north", "COUNT(*)": 2, "SUM(qty)": 7}, {"region": "south", "COUNT(*)": 1, "SUM(qty)": 1}]
```

Existing module:

```python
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


KEYWORDS = {"SELECT", "FROM", "WHERE", "AND", "OR", "ORDER", "BY", "ASC", "DESC", "LIMIT", "NULL"}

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
            columns = [self.expect("name")[1]]
            while self.accept("op", ","):
                columns.append(self.expect("name")[1])
        self.expect("kw", "FROM")
        query = {"columns": columns, "table": self.expect("name")[1],
                 "where": None, "order_by": [], "limit": None}
        if self.accept("kw", "WHERE"):
            query["where"] = self.parse_or()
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

    def parse_order_item(self):
        column = self.expect("name")[1]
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
        for c in columns + [c for c, _ in q["order_by"]]:
            if c not in table["columns"]:
                raise QueryError(f"unknown column {c!r}")
        rows = list(table["rows"])
        if q["where"] is not None:
            rows = [r for r in rows if matches(q["where"], r)]
        try:
            for column, descending in reversed(q["order_by"]):
                rows.sort(key=lambda r: sort_key(r[column]), reverse=descending)
        except TypeError:
            raise QueryError("cannot sort mixed types") from None
        if q["limit"] is not None:
            rows = rows[:q["limit"]]
        return [{c: r[c] for c in columns} for r in rows]
```
