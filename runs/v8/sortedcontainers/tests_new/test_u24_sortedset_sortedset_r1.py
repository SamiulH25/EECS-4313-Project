from sortedcontainers import *
import random
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st

def negate(value):
    return -value

def modulo(value):
    return value % 10

class TestContainsRiskPoint:
    """Tests targeting L209 risk point in __contains__."""

    def test_contains_true(self):
        """Value exists in set. Should return True."""
        ss = SortedSet([1, 2, 3])
        assert 2 in ss

    def test_contains_false(self):
        """Value does not exist. Should return False."""
        ss = SortedSet([1, 2, 3])
        assert 5 not in ss

    def test_contains_boundary_first(self):
        """Boundary: first element of set."""
        ss = SortedSet([1, 2, 3])
        assert 1 in ss

    def test_contains_boundary_last(self):
        """Boundary: last element of set."""
        ss = SortedSet([1, 2, 3])
        assert 3 in ss

    def test_contains_single_element_set(self):
        """Single element set."""
        ss = SortedSet([42])
        assert 42 in ss
        assert 41 not in ss

    def test_contains_empty_set(self):
        """Empty set contains nothing."""
        ss = SortedSet()
        assert 1 not in ss

    def test_contains_agrees_with_list_membership(self):
        """Cross-check: k in s should agree with k in list(s)."""
        ss = SortedSet([1, 2, 3, 4, 5])
        for i in range(len(ss)):
            val = ss[i]
            assert (val in ss) == (val in list(ss))

class TestDifferentialModelBased:
    """Hypothesis-based differential tests comparing against reference model."""

    @given(st.lists(st.integers(-100, 100), max_size=30))
    def test_contains_matches_reference(self, values):
        """SortedSet.__contains__ should match Python set membership."""
        ss = SortedSet(values)
        for v in values + [-1, 0, 1]:
            assert (v in ss) == (v in set(values))

    @given(st.lists(st.integers(-100, 100), max_size=30))
    def test_contains_after_operations(self, values):
        """Contains should remain consistent after operations."""
        ss = SortedSet(values)
        ops = st.sampled_from(['add', 'discard', 'remove', 'clear'])
        for _ in range(20):
            if len(ss) == 0 and ops == 'remove':
                continue
            if ops == 'add':
                new_val = random.randint(-100, 100)
                ss.add(new_val)
            elif ops == 'discard':
                val = random.choice(list(ss)) if ss else None
                if val is not None:
                    ss.discard(val)
            elif ops == 'remove':
                val = random.choice(list(ss)) if ss else None
                if val is not None:
                    ss.remove(val)
            elif ops == 'clear':
                ss.clear()
            builtin_set = set(ss)
            for v in ss:
                assert (v in ss) == (v in builtin_set)

class TestKeyFunctionIntegration:
    """Tests for key function integration across methods."""

    @given(st.lists(st.integers(-100, 100), max_size=30))
    def test_key_function_with_contains(self, values):
        """Key function should work with __contains__."""
        ss = SortedSet(values, key=negate)
        for v in values:
            assert v in ss

class TestEdgeCases:
    """Edge case tests for boundary conditions."""

    def test_delitem_then_contains(self):
        """After deletion, membership check should reflect reality."""
        ss = SortedSet([1, 2, 3])
        del ss[1]
        assert 2 not in ss
        assert 1 in ss
        assert 3 in ss

    def test_getitem_then_delitem(self):
        """Reading then deleting should work correctly."""
        ss = SortedSet([1, 2, 3, 4, 5])
        val = ss[2]
        del ss[2]
        assert val == 3
        assert 3 not in ss
        assert list(ss) == [1, 2, 4, 5]
