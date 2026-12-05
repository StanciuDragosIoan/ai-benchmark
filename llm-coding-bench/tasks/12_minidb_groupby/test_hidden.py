import pytest
from solution import Database, QueryError


@pytest.fixture
def db():
    d = Database()
    d.create_table("sales", ["region", "item", "qty", "price"])
    rows = [
        ("north", "a", 2, 10),
        ("south", "b", 1, 5),
        ("north", "b", 5, None),
        ("east", "a", 3, 7.5),
        ("south", "a", 4, 5),
        (None, "c", 1, 1),
        ("north", "c", None, 2),
    ]
    for r, i, q, p in rows:
        d.insert("sales", region=r, item=i, qty=q, price=p)
    d.create_table("people", ["name", "age"])
    for n, a in [("ann", 31), ("bob", 25), ("cid", None), ("dan", 25), ("o'neil", 40)]:
        d.insert("people", name=n, age=a)
    return d


# ---- existing behaviour ----
def test_select_star(db):
    assert db.query("select * from people limit 2") == [{"name": "ann", "age": 31}, {"name": "bob", "age": 25}]


def test_where_and_or(db):
    out = db.query("SELECT name FROM people WHERE age > 24 AND age < 31 OR name = 'o''neil'")
    assert out == [{"name": "bob"}, {"name": "dan"}, {"name": "o'neil"}]
    out = db.query("SELECT name FROM people WHERE age >= 25 AND (name = 'bob' OR name = 'ann')")
    assert out == [{"name": "ann"}, {"name": "bob"}]


def test_null_handling(db):
    assert db.query("SELECT name FROM people WHERE age = NULL") == [{"name": "cid"}]
    assert len(db.query("SELECT name FROM people WHERE age != NULL")) == 4
    assert db.query("SELECT name FROM people WHERE age < 100 AND name = 'cid'") == []
    with pytest.raises(QueryError):
        db.query("SELECT name FROM people WHERE age > NULL")


def test_order_by_multi(db):
    out = db.query("SELECT name, age FROM people ORDER BY age DESC, name")
    assert [r["name"] for r in out] == ["o'neil", "ann", "bob", "dan", "cid"]
    out = db.query("SELECT name FROM people ORDER BY age ASC LIMIT 3")
    assert [r["name"] for r in out] == ["cid", "bob", "dan"]


def test_existing_errors(db):
    for q in [
        "SELECT nope FROM people",
        "SELECT name FROM nope",
        "SELECT name FROM people WHERE",
        "SELECT name FROM people LIMIT -1",
        "SELECT name FROM people ORDER BY nope",
        "SELECT name people",
        "SELECT name FROM people WHERE nope = 1",
        "SELECT name FROM people extra",
    ]:
        with pytest.raises(QueryError):
            db.query(q)


def test_create_and_insert_errors(db):
    with pytest.raises(QueryError):
        db.create_table("people", ["x"])
    with pytest.raises(QueryError):
        db.insert("people", nope=1)


# ---- new feature ----
def test_example_from_spec():
    db = Database()
    db.create_table("sales", ["region", "item", "qty", "price"])
    db.insert("sales", region="north", item="a", qty=2, price=10)
    db.insert("sales", region="south", item="b", qty=1, price=5)
    db.insert("sales", region="north", item="b", qty=5, price=None)
    out = db.query("SELECT region, COUNT(*), sum(qty) FROM sales GROUP BY region ORDER BY SUM(qty) DESC")
    assert out == [{"region": "north", "COUNT(*)": 2, "SUM(qty)": 7}, {"region": "south", "COUNT(*)": 1, "SUM(qty)": 1}]
    assert list(out[0]) == ["region", "COUNT(*)", "SUM(qty)"]


def test_group_first_appearance_order_and_null_group(db):
    out = db.query("SELECT region, COUNT(*) FROM sales GROUP BY region")
    assert out == [
        {"region": "north", "COUNT(*)": 3},
        {"region": "south", "COUNT(*)": 2},
        {"region": "east", "COUNT(*)": 1},
        {"region": None, "COUNT(*)": 1},
    ]


def test_aggregates_ignore_null(db):
    out = db.query("SELECT region, COUNT(qty), COUNT(price), SUM(price), MIN(price), MAX(qty), AVG(price) FROM sales GROUP BY region")
    north = out[0]
    assert north == {"region": "north", "COUNT(qty)": 2, "COUNT(price)": 2, "SUM(price)": 12,
                     "MIN(price)": 2, "MAX(qty)": 5, "AVG(price)": 6.0}
    assert type(north["SUM(price)"]) is int
    assert type(north["AVG(price)"]) is float


def test_all_null_group_gives_none():
    db = Database()
    db.create_table("t", ["g", "v"])
    db.insert("t", g=1, v=None)
    out = db.query("SELECT g, SUM(v), MIN(v), MAX(v), AVG(v), COUNT(v), COUNT(*) FROM t GROUP BY g")
    assert out == [{"g": 1, "SUM(v)": None, "MIN(v)": None, "MAX(v)": None, "AVG(v)": None, "COUNT(v)": 0, "COUNT(*)": 1}]


def test_aggregate_without_group_by(db):
    assert db.query("SELECT COUNT(*), SUM(qty) FROM sales") == [{"COUNT(*)": 7, "SUM(qty)": 16}]
    assert db.query("SELECT COUNT(*), SUM(qty), MAX(item) FROM sales WHERE qty > 100") == [
        {"COUNT(*)": 0, "SUM(qty)": None, "MAX(item)": None}
    ]
    assert db.query("SELECT avg(age) FROM people") == [{"AVG(age)": 121 / 4}]


def test_group_by_empty_result(db):
    assert db.query("SELECT region, COUNT(*) FROM sales WHERE qty > 100 GROUP BY region") == []


def test_where_before_group(db):
    out = db.query("SELECT region, SUM(qty) FROM sales WHERE item = 'a' GROUP BY region")
    assert out == [{"region": "north", "SUM(qty)": 2}, {"region": "east", "SUM(qty)": 3}, {"region": "south", "SUM(qty)": 4}]


def test_multi_column_group(db):
    out = db.query("SELECT item, region, COUNT(*) FROM sales WHERE region != NULL GROUP BY region, item ORDER BY item, region")
    assert out == [
        {"item": "a", "region": "east", "COUNT(*)": 1},
        {"item": "a", "region": "north", "COUNT(*)": 1},
        {"item": "a", "region": "south", "COUNT(*)": 1},
        {"item": "b", "region": "north", "COUNT(*)": 1},
        {"item": "b", "region": "south", "COUNT(*)": 1},
        {"item": "c", "region": "north", "COUNT(*)": 1},
    ]


def test_group_by_column_not_selected(db):
    out = db.query("SELECT COUNT(*) FROM sales GROUP BY item")
    assert out == [{"COUNT(*)": 3}, {"COUNT(*)": 2}, {"COUNT(*)": 2}]


def test_order_by_aggregate_not_selected_and_limit(db):
    out = db.query("SELECT region FROM sales GROUP BY region ORDER BY count(*) DESC, region LIMIT 3")
    assert out == [{"region": "north"}, {"region": "south"}, {"region": None}]
    assert list(out[0]) == ["region"]


def test_case_and_spacing_of_aggregate_keys(db):
    out = db.query("select region, Max( qty ) , count ( * ) from sales group by region limit 1")
    assert out == [{"region": "north", "MAX(qty)": 5, "COUNT(*)": 3}]


def test_order_by_null_first_in_groups(db):
    out = db.query("SELECT region, MIN(price) FROM sales GROUP BY region ORDER BY MIN(price)")
    assert [r["region"] for r in out] == [None, "north", "south", "east"]


@pytest.mark.parametrize("q", [
    "SELECT region, item FROM sales GROUP BY region",
    "SELECT * FROM sales GROUP BY region",
    "SELECT *, COUNT(*) FROM sales",
    "SELECT region, COUNT(*) FROM sales",
    "SELECT SUM(*) FROM sales",
    "SELECT MEDIAN(qty) FROM sales",
    "SELECT SUM(nope) FROM sales",
    "SELECT COUNT(*) FROM sales GROUP BY nope",
    "SELECT region FROM sales GROUP BY region ORDER BY item",
    "SELECT SUM(item) FROM sales",
    "SELECT AVG(region) FROM sales WHERE region != NULL",
    "SELECT COUNT(*) FROM sales GROUP region",
    "SELECT COUNT(qty FROM sales",
    "SELECT region FROM sales ORDER BY region GROUP BY region",
])
def test_feature_errors(db, q):
    with pytest.raises(QueryError):
        db.query(q)
