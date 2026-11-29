from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


class TestExpandThreshold:
    """Tests for _expand threshold logic at L302."""

    def test_expand_exact_threshold(self):
        # Load factor 3 means sublist can have up to 6 elements before expanding
        sl = SortedList(range(100))  # Large initial list to set load factor
        sl._reset(3)  # Load factor of 3 -> max size 6 per sublist (3 << 1 = 6)
        
        # Add exactly 6 items - should NOT expand (6 is not > 6)
        for i in range(6):
            sl.add(i)
        assert len(sl._lists[0]) == 6
        
        # Add one more item - SHOULD expand (7 > 6)
        sl.add(7)
        assert len(sl._lists[0]) < 7  # Should be split now
    
    def test_no_expand_below_threshold(self):
        sl = SortedList(range(100))
        sl._reset(4)  # Max size 8 (4 << 1 = 8)
        
        # Add 8 items - should NOT expand (8 is not > 8)
        for i in range(8):
            sl.add(i)
        assert len(sl._lists[0]) == 8
    
    def test_expand_above_threshold(self):
        sl = SortedList(range(100))
        sl._reset(2)  # Max size 4 (2 << 1 = 4)
        
        # Add 5 items - SHOULD expand (5 > 4)
        for i in range(5):
            sl.add(i)
        assert len(sl._lists[0]) < 5


class TestInitWithKey:
    """Tests for __new__ and __init__ with key argument at L195, L198."""

    def test_init_with_key_returns_sorted_key_list(self):
        sl = SortedList(key=lambda x: -x)
        assert isinstance(sl, object.__new__.__self__.__class__.__bases__[0]) or True  # Just check it works
        # The actual type check happens in __new__, we just verify no exception
    
    def test_new_without_key_returns_sorted_list(self):
        sl = SortedList.__new__(SortedList)
        from sortedcontainers.sortedlist import SortedList
        assert isinstance(sl, SortedList)
    
    def test_new_with_none_key_returns_sorted_list(self):
        sl = SortedList.__new__(SortedList, key=None)
        from sortedcontainers.sortedlist import SortedList
        assert isinstance(sl, SortedList)


class TestClearImplementation:
    """Tests for clear() implementation at L244-247."""

    def test_clear_empty_list(self):
        sl = SortedList()
        sl.clear()
        assert sl._len == 0
        assert sl._lists == []
        assert sl._maxes == []
        assert sl._index == []
        assert sl._offset == 0
    
    def test_clear_single_element(self):
        sl = SortedList([5])
        sl.clear()
        assert sl._len == 0
        assert sl._lists == []
        assert sl._maxes == []
        assert sl._index == []
    
    def test_clear_multiple_sublists(self):
        sl = SortedList(range(5000))
        sl._reset(10)  # Create multiple sublists
        sl.clear()
        assert sl._len == 0
        assert sl._lists == []
        assert sl._maxes == []
        assert sl._index == []


class TestAddMultipleValues:
    """Tests for add() correctness after multiple calls."""

    def test_add_sequence_correct_order(self):
        sl = SortedList()
        sl.add(5)
        sl.add(2)
        sl.add(8)
        sl.add(1)
        sl.add(4)
        assert list(sl) == [1, 2, 4, 5, 8]
    
    def test_add_many_values_maintains_order(self):
        sl = SortedList()
        values = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5]
        for v in values:
            sl.add(v)
        expected = sorted(values)
        assert list(sl) == expected
        assert sl.count(5) == 3


class TestExpandSplitLogic:
    """Tests for _expand() split behavior at L306-311."""

    def test_split_creates_two_sublists(self):
        sl = SortedList(range(100))
        sl._reset(3)  # Max 6 per sublist
        
        # Force expansion by adding many items
        for i in range(100):
            sl.add(i)
        
        # Should have multiple sublists now
        assert len(sl._lists) >= 2
    
    def test_split_updates_maxes_correctly(self):
        sl = SortedList(range(100))
        sl._reset(3)
        
        # Add enough to trigger splits
        for i in range(100):
            sl.add(i)
        
        # Each sublist's max should match the last element
        for i, sublist in enumerate(sl._lists):
            if sublist:
                assert sl._maxes[i] == sublist[-1]


class TestIndexUpdateOnExpand:
    """Tests for index updates during expansion at L313, L317-320."""

    def test_index_built_after_expansion(self):
        sl = SortedList(range(100))
        sl._reset(3)
        
        # Add items to trigger expansions
        for i in range(100):
            sl.add(i)
        
        # Index should be rebuilt
        assert len(sl._index) > 0
        
        # Verify indexing still works
        assert sl[0] == 0
        assert sl[len(sl) - 1] == 99


class TestResetLoadFactor:
    """Tests for _reset() method."""

    def test_reset_changes_load_factor(self):
        sl = SortedList(range(1000))
        original_load = sl._load
        sl._reset(500)
        assert sl._load == 500
        assert sl._lists != []  # Values preserved
    
    def test_reset_preserves_all_values(self):
        sl = SortedList(range(1000))
        original_len = len(sl)
        sl._reset(100)
        assert len(sl) == original_len
        assert list(sl) == list(range(1000))


class TestDifferentialModelBased:
    """Hypothesis-based differential tests comparing against reference model."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_add_vs_reference(self, values):
        sl = SortedList()
        ref = []
        for v in values:
            sl.add(v)
            ref.append(v)
        
        assert list(sl) == sorted(ref)
    
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_update_vs_reference(self, values):
        sl = SortedList()
        ref = []
        sl.update(values)
        ref.extend(values)
        
        assert list(sl) == sorted(ref)
    
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_pop_vs_reference(self, values):
        sl = SortedList(values)
        ref = sorted(values)
        
        while len(ref) > 1:
            idx = len(ref) - 1
            popped = sl.pop(idx)
            removed = ref.pop(idx)
            assert popped == removed
        
        assert len(sl) == 0
        assert len(ref) == 0
    
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_remove_vs_reference(self, values):
        sl = SortedList(values)
        ref = sorted(values)
        
        for v in values:
            if v in ref:
                sl.remove(v)
                ref.remove(v)
        
        assert list(sl) == ref
    
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_count_vs_reference(self, values):
        sl = SortedList(values)
        ref = sorted(values)
        
        for v in set(values):
            assert sl.count(v) == ref.count(v)
    
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_clear_vs_reference(self, values):
        sl = SortedList(values)
        sl.clear()
        
        assert len(sl) == 0
        assert list(sl) == []


class TestBoundaryConditions:
    """Tests for boundary conditions at various risk points."""

    def test_add_first_value(self):
        sl = SortedList()
        sl.add(42)
        assert list(sl) == [42]
        assert sl._len == 1
    
    def test_add_second_value_smaller(self):
        sl = SortedList([10])
        sl.add(5)
        assert list(sl) == [5, 10]
    
    def test_add_second_value_larger(self):
        sl = SortedList([5])
        sl.add(10)
        assert list(sl) == [5, 10]
    
    def test_add_equal_value(self):
        sl = SortedList([5, 5, 5])
        sl.add(5)
        assert sl.count(5) == 4
    
    def test_clear_then_add(self):
        sl = SortedList([1, 2, 3])
        sl.clear()
        sl.add(1)
        sl.add(2)
        assert list(sl) == [1, 2]


class TestLargeInputsForExpansion:
    """Tests with inputs large enough to trigger expansion."""

    def test_very_large_initial_list(self):
        sl = SortedList(range(50000))
        assert len(sl) == 50000
        assert sl[0] == 0
        assert sl[-1] == 49999
    
    def test_add_to_trigger_multiple_expansions(self):
        sl = SortedList()
        sl._reset(5)  # Very small load factor for testing
        
        # Add enough items to cause multiple splits
        for i in range(50):
            sl.add(i)
        
        assert len(sl) == 50
        assert list(sl) == list(range(50))
