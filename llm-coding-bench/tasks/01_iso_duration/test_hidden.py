import pytest
from solution import parse_duration


@pytest.mark.parametrize("s,expected", [
    ("PT0S", 0),
    ("P1D", 86400),
    ("PT1H30M", 5400),
    ("P1W", 604800),
    ("P1Y2M", (365 + 60) * 86400),
    ("PT1.5S", 1.5),
    ("PT0,5H", 1800),
    ("P1DT2H3M4S", 86400 + 7200 + 180 + 4),
    ("-PT5M", -300),
    ("P0.5D", 43200),
    ("P1Y2M3W4DT5H6M7.25S", 365 * 86400 + 60 * 86400 + 21 * 86400 + 4 * 86400 + 5 * 3600 + 360 + 7.25),
    ("PT36H", 129600),
    ("P0D", 0),
])
def test_valid(s, expected):
    assert parse_duration(s) == pytest.approx(expected)


@pytest.mark.parametrize("s", [
    "", "P", "PT", "P1DT", "-P", "PT1.5H30M", "P1.5DT1H", "P1H", "PT1D", "P1M1Y",
    "p1d", "P1d", " P1D", "P1D ", "P-1D", "P1D1D", "PT1M1M", "P1.D", "P.5D", "1D",
    "PT1S2M", "P1DT1H2", "--P1D", "P1W1Y",
])
def test_invalid(s):
    with pytest.raises(ValueError):
        parse_duration(s)


def test_returns_number():
    assert isinstance(parse_duration("PT1S"), (int, float))
