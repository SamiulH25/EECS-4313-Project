"""Test for SortedList method behaviors."""

import pytest
from sortedcontainers import SortedList


def test_append_raises_not_implemented():
    """append() should raise NotImplementedError as documented."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.append(4)


def test_extend_raises_not_implemented():
    """extend() should raise NotImplementedError as documented."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.extend([4, 5])


def test_insert_raises_not_implemented():
    """insert() should raise NotImplementedError as documented."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.insert(1, 4)


def test_reverse_raises_not_implemented():
    """reverse() should raise NotImplementedError as documented."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.reverse()


def test_copy_creates_shallow_copy():
    """copy() should create a shallow copy of the sorted list."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl_copy = sl.copy()
    
    # The copy should be independent
    assert sl_copy == [1, 2, 3, 4, 5]
    
    # Modifying the original should not affect the copy
    sl.add(6)
    assert sl_copy == [1, 2, 3, 4, 5], "Copy was affected by modification to original"
    
    # Modifying the copy should not affect the original
    sl_copy.add(7)
    assert sl == [1, 2, 3, 4, 5], "Original was affected by modification to copy"


def test_irange_inclusive_default():
    """irange() with no arguments should return all elements."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    result = list(sl.irange())
    assert result == ['a', 'b', 'c', 'd', 'e']


def test_irange_empty_list():
    """irange() on empty list should return empty iterator."""
    sl = SortedList()
    result = list(sl.irange())
    assert result == []


def test_islice_empty_list():
    """islice() on empty list should return empty iterator."""
    sl = SortedList()
    result = list(sl.islice(0, 10))
    assert result == []


def test_islice_default_bounds():
    """islice() with None bounds should return all elements."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    result = list(sl.islice())
    assert result == ['a', 'b', 'c', 'd', 'e']


def test_index_with_negative_indices():
    """index() should support negative indices."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    
    # Positive index
    assert sl.index('c') == 2
    
    # Negative index - this might fail if not properly supported
    try:
        idx = sl.index('c', -10, None)
        assert idx == 2, f"Expected index 2 but got {idx}"
    except Exception as e:
        pytest.fail(f"Negative indices not supported: {e}")


def test_count_with_duplicates():
    """count() should correctly count duplicates."""
    sl = SortedList([1, 1, 1, 2, 2, 3])
    assert sl.count(1) == 3
    assert sl.count(2) == 2
    assert sl.count(3) == 1
    assert sl.count(4) == 0


def test_clear_resets_internal_state():
    """clear() should reset internal state properly."""
    sl = SortedList(range(100))
    sl._reset(10)
    sl.clear()
    
    assert len(sl) == 0
    assert sl._lists == []
    assert sl._maxes == []
    assert sl._index == []
    assert sl._offset == 0
