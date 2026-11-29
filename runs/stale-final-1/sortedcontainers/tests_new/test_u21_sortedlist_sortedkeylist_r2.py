"""Tests for SortedKeyList bisect_key_right, count, copy, and index."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from operator import neg, itemgetter
from sortedcontainers import SortedKeyList

class TestIndex:
    """Tests for index method."""

    def test_index_value_at_stop_boundary(self):
        """Value exactly at stop boundary should be excluded."""
        skl = SortedKeyList([1, 2, 3, 4, 5])
        with pytest.raises(ValueError, match='is not in list'):
            skl.index(5, stop=4)
        assert skl.index(5, stop=5) == 4

class TestRandomized:
    """Randomized tests with hypothesis."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    @settings(max_examples=50)
    def test_index_with_bounds_random(self, values):
        """Index with bounds should work correctly."""
        skl = SortedKeyList(values, key=neg)
        for val in values:
            for start in range(len(skl) + 1):
                for stop in range(len(skl) + 1):
                    if start < stop:
                        try:
                            idx = skl.index(val, start=start, stop=stop)
                            assert start <= idx < stop
                        except ValueError:
                            pass
