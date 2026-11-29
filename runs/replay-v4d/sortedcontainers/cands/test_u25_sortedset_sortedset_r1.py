from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet


def test_add_absent_value():
    """Test that adding a value not in the set works correctly."""
    ss = SortedSet()
    assert 3 not in ss
    ss.add(3)
    assert 3 in ss
    assert len(ss) == 1
    assert list(ss) == [3]


def test_add_present_value_no_duplicate():
    """Test that adding an already-present value does not create a duplicate."""
    ss = SortedSet([1, 2, 3])
    assert 2 in ss
    ss.add(2)
    assert len(ss) == 3  # Should still be 3, not 4
    assert list(ss) == [1, 2, 3]


def test_count_returns_one_for_present():
    """Test that count returns 1 for values present in the set."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(2) == 1


def test_count_returns_zero_for_absent():
    """Test that count returns 0 for values not in the set."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(4) == 0


def test_discard_when_present():
    """Test that discard removes the value when present."""
    ss = SortedSet([1, 2, 3])
    ss.discard(2)
    assert 2 not in ss
    assert len(ss) == 2
    assert list(ss) == [1, 3]


def test_discard_when_absent_no_error():
    """Test that discard does nothing when value is absent (no error)."""
    ss = SortedSet([1, 2, 3])
    initial_len = len(ss)
    ss.discard(99)
    assert len(ss) == initial_len
    assert 99 not in ss


def test_discard_non_member_does_not_change_set():
    """Test that discarding a non-member doesn't change the set."""
    ss = SortedSet(['a', 'b', 'c'])
    ss.discard('z')
    assert list(ss) == ['a', 'b', 'c']


def test_pop_default_index_removes_last():
    """Test that pop() without index removes and returns last element."""
    ss = SortedSet([1, 2, 3])
    val = ss.pop()
    assert val == 3
    assert len(ss) == 2
    assert list(ss) == [1, 2]


def test_pop_negative_index():
    """Test that pop with negative index works correctly."""
    ss = SortedSet([1, 2, 3, 4, 5])
    val = ss.pop(-2)
    assert val == 4
    assert list(ss) == [1, 2, 3, 5]


def test_pop_empty_raises_indexerror():
    """Test that pop on empty set raises IndexError."""
    ss = SortedSet()
    with pytest.raises(IndexError):
        ss.pop()


def test_pop_out_of_bounds_raises_indexerror():
    """Test that pop with out-of-bounds index raises IndexError."""
    ss = SortedSet([1, 2, 3])
    with pytest.raises(IndexError):
        ss.pop(10)


def test_init_and_operations_consistency_positive():
    """Hypothesis test: operations on SortedSet should stay consistent with reference model."""
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test(values):
        ref_set = set(values)
        ss = SortedSet(values)
        
        # Test add
        for v in range(-100, 101):
            if v not in ref_set:
                ref_set.add(v)
                ss.add(v)
            elif v in ref_set:
                ref_set.discard(v)  # Already there, no change
                ss.discard(v)  # Already there, no change
        
        # Test clear
        ref_set.clear()
        ss.clear()
        assert len(ref_set) == len(ss) == 0
        
        # Test discard
        for v in range(-100, 101):
            if v in ref_set:
                ref_set.discard(v)
                ss.discard(v)
        
        # Test pop
        while len(ref_set) > 0:
            ref_val = sorted(list(ref_set))[-1]
            ref_set.remove(ref_val)
            ss_val = ss.pop()
            assert ref_val == ss_val
        
        # Verify final state
        assert len(ref_set) == len(ss) == 0
    
    test()


def test_init_and_operations_consistency_negative():
    """Hypothesis test: operations on SortedSet should stay consistent with reference model (negative values)."""
    @given(st.lists(st.integers(-1000, -1), min_size=0, max_size=30))
    def test(values):
        ref_set = set(values)
        ss = SortedSet(values)
        
        # Test add
        for v in range(-1001, -100):
            if v not in ref_set:
                ref_set.add(v)
                ss.add(v)
            else:
                ref_set.discard(v)
                ss.discard(v)
        
        # Test clear
        ref_set.clear()
        ss.clear()
        assert len(ref_set) == len(ss) == 0
        
        # Test discard
        for v in range(-1001, -100):
            if v in ref_set:
                ref_set.discard(v)
                ss.discard(v)
        
        # Test pop
        while len(ref_set) > 0:
            ref_val = sorted(list(ref_set))[-1]
            ref_set.remove(ref_val)
            ss_val = ss.pop()
            assert ref_val == ss_val
        
        # Verify final state
        assert len(ref_set) == len(ss) == 0
    
    test()


def test_count_with_large_values():
    """Test count with large integer values."""
    ss = SortedSet([1000000, 2000000, 3000000])
    assert ss.count(2000000) == 1
    assert ss.count(1000000) == 1
    assert ss.count(4000000) == 0


def test_discard_boundary_single_element():
    """Test discard on single-element set."""
    ss = SortedSet([42])
    ss.discard(42)
    assert len(ss) == 0
    assert list(ss) == []
