from sortedcontainers import SortedSet
import pytest
import hypothesis
from hypothesis import given, strategies as st

@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=30))
def test_count_invariant(values):
    ss = SortedSet()
    for v in values:
        ss.add(v)
    counts = {}
    for v in values:
        c = ss.count(v)
        if v in counts:
            counts[v] += c
        else:
            counts[v] = c
    assert all((c == 1 for c in counts.values()))
