from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


class TestSortedList_DelItem_Slice:
    """Tests for __delitem__ with slicing operations."""

    def test_delete_middle_element(self):
        sl = SortedList('abcde')
        del sl[2]
        assert list(sl) == ['a', 'b', 'd', 'e']

    def test_delete_prefix_slice(self):
        sl = SortedList('abcde')
        del sl[:2]
        assert list(sl) == ['d', 'e']

    def test_delete_suffix_slice(self):
        sl = SortedList('abcde')
        del sl[3:]
        assert list(sl) == ['a', 'b', 'c']

    def test_delete_full_list(self):
        sl = SortedList('abcde')
        del sl[:]
        assert len(sl) == 0
        assert sl._lists == []

    def test_delete_empty_list(self):
        sl = SortedList()
        with pytest.raises(IndexError):
            del sl[:]

    def test_delete_step_positive(self):
        sl = SortedList(range(10))
        del sl[::2]
        assert list(sl) == [1, 3, 5, 7, 9]

    def test_delete_step_negative(self):
        sl = SortedList(range(10))
        del sl[::-2]
        # Should remove indices 8, 6, 4, 2, 0 (values at those positions before deletion)
        expected = list(range(10))[1::2][::-1]  # [9, 7, 5, 3, 1]
        assert list(sl) == expected


class TestSortedList_GetItem_Slice:
    """Tests for __getitem__ with slicing operations."""

    def test_get_item_single(self):
        sl = SortedList('abcde')
        assert sl[1] == 'b'

    def test_get_item_negative(self):
        sl = SortedList('abcde')
        assert sl[-1] == 'e'

    def test_get_item_slice_full(self):
        sl = SortedList('abcde')
        assert sl[:] == ['a', 'b', 'c', 'd', 'e']

    def test_get_item_slice_partial(self):
        sl = SortedList('abcde')
        assert sl[2:5] == ['c', 'd', 'e']

    def test_get_item_slice_reverse(self):
        sl = SortedList('abcde')
        assert sl[::-1] == ['e', 'd', 'c', 'b', 'a']

    def test_get_item_slice_step(self):
        sl = SortedList(range(10))
        assert sl[::2] == [0, 2, 4, 6, 8]
        assert sl[::-2] == [9, 7, 5, 3, 1]

    def test_get_item_slice_empty(self):
        sl = SortedList('abcde')
        assert sl[5:5] == []
        assert sl[0:0] == []
        assert sl[5:10] == []


class TestSortedList_GetItem_Index:
    """Tests for __getitem__ with single index operations."""

    def test_get_first(self):
        sl = SortedList('abcde')
        assert sl[0] == 'a'

    def test_get_last(self):
        sl = SortedList('abcde')
        assert sl[-1] == 'e'

    def test_get_negative_one(self):
        sl = SortedList('abcde')
        assert sl[-1] == 'e'

    def test_get_out_of_range_positive(self):
        sl = SortedList('abcde')
        with pytest.raises(IndexError):
            sl[5]

    def test_get_out_of_range_negative(self):
        sl = SortedList('abcde')
        with pytest.raises(IndexError):
            sl[-5]

    def test_get_with_duplicates(self):
        sl = SortedList([1, 1, 1, 2, 2])
        assert sl[0] == 1
        assert sl[1] == 1
        assert sl[2] == 1
        assert sl[3] == 2


class TestSortedList_Iteration:
    """Tests for __iter__ and __reversed__ methods."""

    def test_iter_normal(self):
        sl = SortedList('dcba')
        result = list(sl)
        assert result == ['a', 'b', 'c', 'd']

    def test_iter_empty(self):
        sl = SortedList()
        result = list(sl)
        assert result == []

    def test_reversed_normal(self):
        sl = SortedList('abcd')
        result = list(reversed(sl))
        assert result == ['d', 'c', 'b', 'a']

    def test_reversed_empty(self):
        sl = SortedList()
        result = list(reversed(sl))
        assert result == []

    def test_iter_with_duplicates(self):
        sl = SortedList([1, 1, 2, 2, 3])
        result = list(sl)
        assert result == [1, 1, 2, 2, 3]


class TestSortedList_SetItem:
    """Tests for __setitem__ method."""

    def test_setitem_raises_not_implemented(self):
        sl = SortedList('abcde')
        with pytest.raises(NotImplementedError):
            sl[0] = 'x'

    def test_setitem_slice_raises_not_implemented(self):
        sl = SortedList('abcde')
        with pytest.raises(NotImplementedError):
            sl[:] = ['x', 'y', 'z']


class TestSortedList_Boundary_Values:
    """Tests focusing on boundary values and edge cases."""

    def test_delete_at_boundary_start(self):
        sl = SortedList('abcde')
        del sl[0]
        assert list(sl) == ['b', 'c', 'd', 'e']

    def test_delete_at_boundary_end(self):
        sl = SortedList('abcde')
        del sl[-1]
        assert list(sl) == ['a', 'b', 'c', 'd']

    def test_delete_all_but_one(self):
        sl = SortedList('abcde')
        del sl[1:-1]
        assert list(sl) == ['a', 'e']

    def test_get_at_exact_bounds(self):
        sl = SortedList(range(100))
        assert sl[0] == 0
        assert sl[99] == 99
        assert sl[-1] == 99
        assert sl[-100] == 0

    def test_slice_at_exact_bounds(self):
        sl = SortedList(range(100))
        assert sl[0:100] == list(range(100))
        assert sl[0:0] == []
        assert sl[100:100] == []


class TestSortedList_Consistency_Model:
    """Differential tests comparing against reference model."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_add_remove_consistency(self, data):
        """Test that adding then removing in same order restores state."""
        ref = sorted(data)
        sl = SortedList(ref)
        
        # Randomly remove some elements
        indices_to_remove = set(range(len(sl)))
        if len(indices_to_remove) > 0:
            indices_to_remove = random.sample(list(indices_to_remove), 
                                              min(3, len(indices_to_remove)))
        
        for idx in sorted(indices_to_remove, reverse=True):
            del sl[idx]
        
        # Check remaining elements match reference minus removed ones
        removed_values = [ref[i] for i in sorted(indices_to_remove)]
        expected = [v for v in ref if v not in removed_values or removed_values.count(v) < ref.count(v)]
        assert list(sl) == expected

    @given(st.lists(st.text(), min_size=0, max_size=15))
    def test_slice_consistency(self, data):
        """Test slice operations produce correct results."""
        ref = sorted(data)
        sl = SortedList(ref)
        
        # Test various slices
        for start in range(len(ref) + 1):
            for stop in range(start, len(ref) + 1):
                expected = ref[start:stop]
                actual = sl[start:stop]
                assert actual == expected, f"Slice [{start}:{stop}] mismatch: {actual} != {expected}"
            
            for step in [1, -1]:
                if step == 1:
                    for end in range(start, len(ref) + 1):
                        expected = ref[start:end:step]
                        actual = sl[start:end:step]
                        assert actual == expected
                else:
                    for end in range(len(ref), start - 1, -1):
                        expected = ref[start:end:step]
                        actual = sl[start:end:step]
                        assert actual == expected


class TestSortedList_Large_Data:
    """Tests with large datasets to exercise internal thresholds."""

    def test_large_list_operations(self):
        """Test operations on a large sorted list."""
        sl = SortedList(range(10000))
        
        # Test getitem
        assert sl[0] == 0
        assert sl[9999] == 9999
        assert sl[-1] == 9999
        
        # Test slicing
        assert sl[0:1000] == list(range(1000))
        assert sl[9000:10000] == list(range(9000, 10000))
        
        # Test delete
        del sl[5000]
        assert sl[5000] == 5001
        assert len(sl) == 9999
        
        # Test iteration
        count = sum(1 for x in sl if x % 2 == 0)
        assert count == 4999

    def test_many_small_slices(self):
        """Test many small slice operations."""
        sl = SortedList(range(1000))
        
        for i in range(100):
            for j in range(i, min(i + 10, 1000)):
                expected = list(range(i, j))
                actual = sl[i:j]
                assert actual == expected, f"Slice [{i}:{j}] failed"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
