import pytest
from solution import gaps, merge_intervals, total_covered


def test_merge_basic():
    assert merge_intervals([(1, 3), (2, 6), (8, 10), (15, 18)]) == [(1, 6), (8, 10), (15, 18)]


def test_merge_touching():
    assert merge_intervals([(3, 5), (1, 3)]) == [(1, 5)]


def test_merge_contained():
    assert merge_intervals([(1, 10), (2, 3), (4, 5)]) == [(1, 10)]


def test_merge_returns_tuples():
    out = merge_intervals([[5, 6], [1, 2]])
    assert out == [(1, 2), (5, 6)]
    assert all(type(x) is tuple for x in out)


def test_merge_does_not_modify_input():
    data = [(5, 6), (1, 2), (2, 3)]
    copy = list(data)
    merge_intervals(data)
    assert data == copy


def test_merge_accepts_generator_and_tuple():
    assert merge_intervals((x, x + 1) for x in (4, 0, 2)) == [(0, 1), (2, 3), (4, 5)]
    assert merge_intervals(((1, 2), (2, 2))) == [(1, 2)]


def test_merge_empty_and_point():
    assert merge_intervals([]) == []
    assert merge_intervals([(1, 1)]) == [(1, 1)]


def test_merge_invalid():
    with pytest.raises(ValueError):
        merge_intervals([(1, 2), (5, 4)])


def test_total_covered():
    assert total_covered([(1, 5), (2, 3), (4, 8), (10, 11)]) == 8
    assert total_covered([]) == 0


def test_gaps_basic():
    assert gaps([(2, 3), (5, 6)], 0, 10) == [(0, 2), (3, 5), (6, 10)]


def test_gaps_contained_interval():
    assert gaps([(1, 10), (2, 3)], 0, 12) == [(0, 1), (10, 12)]


def test_gaps_outside_range():
    assert gaps([(-5, 1), (9, 20)], 0, 10) == [(1, 9)]
    assert gaps([(-5, -1), (20, 30)], 0, 10) == [(0, 10)]
    assert gaps([(-5, 50)], 0, 10) == []


def test_gaps_overlapping_unsorted():
    assert gaps([(6, 8), (1, 4), (3, 5)], 0, 10) == [(0, 1), (5, 6), (8, 10)]
