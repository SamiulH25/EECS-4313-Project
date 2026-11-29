"""Tests for SortedKeyList.irange_key and bisect_key_left methods."""
from sortedcontainers import *
from operator import neg, itemgetter
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

@given(st.lists(st.integers(-10, 10), max_size=20))
def test_irange_key_random_values(values):
    """Random test for irange_key with various values."""
    if not values:
        skl = SortedKeyList()
        assert list(skl.irange_key(0, 10)) == []
        return
    skl = SortedKeyList(values)
    for min_val in [-15, 0, 15, min(values), max(values)]:
        for max_val in [-15, 0, 15, min(values), max(values)]:
            for inclusive in [(True, True), (True, False), (False, True), (False, False)]:
                result = list(skl.irange_key(min_val, max_val, inclusive=inclusive))
                assert result == sorted(result), f'result not sorted: {result}'
