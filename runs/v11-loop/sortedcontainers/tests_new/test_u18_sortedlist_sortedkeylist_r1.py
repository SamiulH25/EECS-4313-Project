"""Tests for SortedKeyList.__contains__, discard, and remove methods.
Focus on boundary conditions and cross-method consistency.
"""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from operator import neg, itemgetter
from sortedcontainers import SortedKeyList

class TestDifferential:
    """Differential tests comparing SortedKeyList with reference implementation."""

    def test_contains_differential_random(self):
        """Contains agrees with reference implementation."""
        for _ in range(100):
            n = st.integers(0, 20).example()
            values = st.lists(st.integers(-10, 10), min_size=0, max_size=10).example()
            key_func = st.sampled_from([lambda x: x, lambda x: x % 3, neg]).example()
            skl = SortedKeyList(values, key=key_func)
            ref = sorted(values, key=key_func)
            for v in values:
                assert (v in skl) == (v in ref)
