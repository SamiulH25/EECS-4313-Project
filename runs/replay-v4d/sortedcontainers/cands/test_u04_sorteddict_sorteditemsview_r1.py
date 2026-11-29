from sortedcontainers import SortedItemsView
from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict, SortedItemsView


def test_from_iterable_basic():
    """Test _from_iterable creates a SortedItemsView from an iterable."""
    it = [(1, 'a'), (2, 'b'), (3, 'c')]
    view = SortedItemsView._from_iterable(it)
    assert list(view) == [(1, 'a'), (2, 'b'), (3, 'c')]


def test_getitem_positive_index():
    """Test __getitem__ with positive index returns correct item."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    assert siv[0] == ('a', 1)
    assert siv[1] == ('b', 2)
    assert siv[2] == ('c', 3)


def test_getitem_negative_index():
    """Test __getitem__ with negative index returns correct item."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    assert siv[-1] == ('c', 3)
    assert siv[-2] == ('b', 2)
    assert siv[-3] == ('a', 1)


def test_getitem_boundary_first():
    """Test __getitem__ at first element (index 0)."""
    sd = SortedDict({'a': 1})
    siv = sd.items()
    assert siv[0] == ('a', 1)


def test_getitem_boundary_last():
    """Test __getitem__ at last element (index len-1)."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    assert siv[-1] == ('c', 3)
    assert siv[len(siv)-1] == ('c', 3)


def test_getitem_slice_full():
    """Test __getitem__ slice returns all items."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    assert siv[:] == [('a', 1), ('b', 2), ('c', 3)]


def test_getitem_slice_partial():
    """Test __getitem__ slice returns partial items correctly."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4, 'e': 5})
    siv = sd.items()
    assert siv[1:3] == [('b', 2), ('c', 3)]
    assert siv[::2] == [('a', 1), ('c', 3), ('e', 5)]


def test_getitem_out_of_range_raises():
    """Test __getitem__ raises IndexError for out of range index."""
    sd = SortedDict({'a': 1})
    siv = sd.items()
    with pytest.raises(IndexError):
        siv[100]


def test_differential_random_operations():
    """Differential test: random operations on both unit and reference agree."""
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    def test(data):
        sd = SortedDict(list(data))
        siv = sd.items()
        ref_list = list(siv)
        
        # Test all indices in the current view
        for i in range(len(ref_list)):
            assert siv[i] == ref_list[i], f"Failed at index {i}"
        
        # Test negative indices
        for i in range(1, len(ref_list)+1):
            assert siv[-i] == ref_list[-i], f"Failed at negative index -{i}"
        
        # Test slicing
        for start in range(len(ref_list)+1):
            for end in range(start, len(ref_list)+1):
                assert siv[start:end] == ref_list[start:end]
    
    test()


def test_cross_method_consistency_at_boundaries():
    """Cross-method consistency: len, iteration, indexing agree at boundaries."""
    sd = SortedDict({f'key{i}': i for i in range(10)})
    siv = sd.items()
    
    assert len(siv) == 10
    assert list(siv) == list(sd.items())
    
    # Check that indexing is consistent with length
    for i in range(len(siv)):
        assert siv[i] == list(siv)[i]
    
    # Negative index boundary
    assert siv[-len(siv)] == siv[0]
    assert siv[-1] == siv[len(siv)-1]


def test_metamorphic_insert_remove_order():
    """Metamorphic: order of insertions doesn't affect sorted view."""
    base_items = [(1, 'one'), (2, 'two'), (3, 'three')]
    
    variations = [
        base_items,
        base_items[::-1],
        list(reversed(base_items)),
        [(3, 'three'), (1, 'one'), (2, 'two')],
    ]
    
    for var in variations:
        sd = SortedDict(var)
        siv = sd.items()
        expected = sorted([(k, v) for k, v in var])
        assert list(siv) == expected, f"Failed for variation: {var}"


def test_empty_view():
    """Test behavior with empty sorted dict."""
    sd = SortedDict()
    siv = sd.items()
    
    assert len(siv) == 0
    assert list(siv) == []
    
    with pytest.raises(IndexError):
        siv[0]
    
    with pytest.raises(IndexError):
        siv[-1]
    
    assert siv[:] == []


def test_large_view_performance_and_correctness():
    """Test large view maintains correctness."""
    n = 1000
    data = {str(i): i for i in range(n)}
    sd = SortedDict(data)
    siv = sd.items()
    
    ref = list(siv)
    assert len(ref) == n
    
    # Check random access points
    for i in [0, n//2, n-1]:
        assert siv[i] == ref[i]
    
    # Check slicing
    mid_start = n // 4
    mid_end = 3 * n // 4
    assert siv[mid_start:mid_end] == ref[mid_start:mid_end]
