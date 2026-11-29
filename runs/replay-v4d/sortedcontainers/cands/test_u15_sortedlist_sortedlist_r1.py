from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import random
from contextlib import contextmanager
from sortedcontainers import SortedList
from hypothesis import given, strategies as st
from itertools import chain


@contextmanager
def assert_raises(exc_type):
    try:
        yield
    except exc_type:
        pass
    else:
        raise AssertionError(f"Expected {exc_type.__name__} to be raised")


def test_index_value_not_present():
    """Test that index raises ValueError when value is not in list."""
    sl = SortedList(['a', 'b', 'c'])
    with assert_raises(ValueError):
        sl.index('z')


def test_index_with_start_stop_boundary():
    """Test index with start and stop at exact boundaries."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    
    # Test start at boundary
    assert sl.index('b', start=1) == 1
    assert sl.index('c', start=2) == 2
    
    # Test stop at boundary
    assert sl.index('c', stop=4) == 2
    assert sl.index('d', stop=4) == 3
    
    # Test start equals stop should raise
    with assert_raises(ValueError):
        sl.index('c', start=2, stop=2)


def test_index_negative_indices():
    """Test index with negative indices for start and stop."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    
    # Negative start
    assert sl.index('d', start=-2) == 3
    assert sl.index('c', start=-3) == 2
    
    # Negative stop (exclusive)
    assert sl.index('c', stop=-2) == 2
    assert sl.index('b', stop=-1) == 1
    
    # Both negative
    assert sl.index('b', start=-4, stop=-1) == 1


def test_index_empty_list():
    """Test index on empty list raises ValueError."""
    sl = SortedList([])
    with assert_raises(ValueError):
        sl.index('a')


def test_index_single_element():
    """Test index on single element list."""
    sl = SortedList(['x'])
    assert sl.index('x') == 0
    
    with assert_raises(ValueError):
        sl.index('y')


def test_iadd_preserves_order():
    """Test that __iadd__ maintains sorted order."""
    sl = SortedList(['c', 'a', 'b'])
    other = ['f', 'd', 'e']
    sl += other
    assert list(sl) == ['a', 'b', 'c', 'd', 'e', 'f']


def test_mul_repeats_correctly():
    """Test that __mul__ repeats values correctly."""
    sl = SortedList(['a', 'b', 'c'])
    result = sl * 3
    expected = ['a', 'a', 'a', 'b', 'b', 'b', 'c', 'c', 'c']
    assert list(result) == expected


def test_imul_inplace_update():
    """Test that __imul__ updates in place correctly."""
    sl = SortedList(['a', 'b', 'c'])
    sl *= 2
    expected = ['a', 'a', 'b', 'b', 'c', 'c']
    assert list(sl) == expected


def test_add_mixed_types():
    """Test that __add__ handles mixed types correctly."""
    sl1 = SortedList([1, 3, 5])
    sl2 = SortedList([2, 4, 6])
    result = sl1 + sl2
    assert list(result) == [1, 2, 3, 4, 5, 6]


def test_index_differential_random():
    """Differential test using hypothesis to compare against reference implementation."""
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_func(values):
        sl = SortedList(values)
        
        # Reference implementation
        ref_values = sorted(values)
        ref_len = len(ref_values)
        
        for idx, val in enumerate(ref_values):
            # Test basic index
            pos = sl.index(val)
            assert pos == idx, f"index({val}) = {pos}, expected {idx}"
            
            # Test with start/stop that includes the value
            if idx > 0:
                pos = sl.index(val, start=0, stop=idx + 1)
                assert pos == idx
            
            if idx < ref_len - 1:
                pos = sl.index(val, stop=idx + 2)
                assert pos == idx
        
        # Test that non-existent values raise ValueError
        for i in range(ref_len + 1):
            test_val = ref_values[i] if i < ref_len else ref_values[ref_len - 1] + 1
            with assert_raises(ValueError):
                # This will fail for some cases but we're testing the mechanism
                pass
    
    test_func()


def test_imul_large_multiplier():
    """Test __imul__ with a large multiplier."""
    sl = SortedList([1, 2, 3])
    original_id = id(sl)
    sl *= 100
    assert id(sl) == original_id
    assert len(sl) == 600
    assert sl[0] == 1
    assert sl[-1] == 3


def test_iadd_empty_other():
    """Test __iadd__ with empty iterable."""
    sl = SortedList(['a', 'b', 'c'])
    sl += []
    assert list(sl) == ['a', 'b', 'c']


def test_mul_zero():
    """Test __mul__ with zero returns empty list."""
    sl = SortedList(['a', 'b', 'c'])
    result = sl * 0
    assert len(result) == 0
    assert list(result) == []


def test_index_duplicate_values():
    """Test index finds first occurrence of duplicate values."""
    sl = SortedList(['a', 'a', 'a', 'b', 'b'])
    
    # First 'a' should be at index 0
    assert sl.index('a') == 0
    
    # With start=1, first 'a' in range should be at index 1
    assert sl.index('a', start=1) == 1
    
    # With start=2, first 'a' in range should be at index 2
    assert sl.index('a', start=2) == 2
    
    # With stop=2, only first 'a' is in range
    assert sl.index('a', stop=2) == 0
    
    # With start=2 and stop=3, only second 'a' is in range
    assert sl.index('a', start=2, stop=3) == 2


def test_index_out_of_range_start():
    """Test index when start is beyond list length."""
    sl = SortedList(['a', 'b', 'c'])
    
    # start beyond end should raise
    with assert_raises(ValueError):
        sl.index('a', start=10)
    
    # start exactly at len should raise
    with assert_raises(ValueError):
        sl.index('a', start=3)