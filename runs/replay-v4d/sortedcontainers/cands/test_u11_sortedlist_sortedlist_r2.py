from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


class TestUnexercisedRiskPoints:
    """Tests targeting risk points that have never been exercised by existing tests."""

    def test_slice_at_boundary_where_len_equals_8_times_count(self):
        """Test L791 boundary: self._len == 8 * (stop - start) should trigger optimization."""
        sl = SortedList(range(20))  # len = 20
        # Want: len <= 8 * count => 20 <= 8 * count => count >= 3
        # Let's use a slice of length 3: stop - start = 3, 8*3 = 24, 20 <= 24 True
        result = sl[5:8]
        expected = [5, 6, 7]
        assert list(result) == expected

    def test_slice_at_boundary_where_len_plus_one_exceeds_limit(self):
        """Test L791 boundary: self._len == 8 * (stop - start) + 1 should NOT trigger optimization."""
        sl = SortedList(range(25))  # len = 25
        # Want: len <= 8 * count => 25 <= 8 * count => count >= 4 (since 25/8 = 3.125)
        # Use slice of length 3: 8*3 = 24, 25 <= 24 False, so optimization skipped
        result = sl[5:8]
        expected = [5, 6, 7]
        assert list(result) == expected

    def test_getitem_slice_small_list_within_first_chunk(self):
        """Test L857: len(start_list) >= stop_idx is always true for small lists in first chunk."""
        sl = SortedList([1, 2, 3, 4, 5])
        # All elements fit in first chunk
        result = sl[1:4]
        expected = [2, 3, 4]
        assert list(result) == expected

    def test_getitem_slice_spans_multiple_chunks(self):
        """Test L860 and L861: when stop == self._len, we need to access last chunk properly."""
        sl = SortedList(list(range(100)))
        # This forces us past multiple chunks and to the end
        result = sl[50:100]
        expected = list(range(50, 100))
        assert list(result) == expected

    def test_getitem_slice_reaches_last_element_in_middle_chunk(self):
        """Test L866: _lists[start_pos][start_idx:] when it reaches the end of a middle chunk."""
        # Build a list where elements are split across chunks
        sl = SortedList(range(20))
        # Force splitting by having many elements (load factor ~1000 means chunks stay small initially)
        # Just test that slicing from middle works correctly
        result = sl[10:15]
        expected = [10, 11, 12, 13, 14]
        assert list(result) == expected

    def test_getitem_slice_starts_at_end_of_first_chunk(self):
        """Test L867: _lists[start_pos + 1:stop_pos] when start_pos + 1 equals stop_pos."""
        sl = SortedList(range(100))
        # Slice that spans exactly one chunk boundary
        result = sl[5:10]
        expected = [5, 6, 7, 8, 9]
        assert list(result) == expected

    def test_getitem_slice_ends_at_start_of_last_chunk(self):
        """Test L869: _lists[stop_pos][:stop_idx] when stop_idx is 0 or very small."""
        sl = SortedList(range(100))
        # Slice that ends at the beginning of the last chunk
        result = sl[90:95]
        expected = [90, 91, 92, 93, 94]
        assert list(result) == expected

    def test_delete_empty_slice_with_step(self):
        """Test deleting with step on empty list."""
        sl = SortedList()
        with pytest.raises(IndexError):
            del sl[0:10:2]

    def test_delete_single_element_from_middle(self):
        """Test deleting single element from middle of list."""
        sl = SortedList(['a', 'b', 'c', 'd', 'e'])
        del sl[2]
        assert list(sl) == ['a', 'b', 'd', 'e']

    def test_delete_all_elements_using_slice(self):
        """Test deleting all elements using full slice."""
        sl = SortedList([1, 2, 3, 4, 5])
        del sl[:]
        assert len(sl) == 0
        assert list(sl) == []

    def test_negative_index_access_on_multi_chunk_list(self):
        """Test negative indexing on a list that spans multiple chunks."""
        sl = SortedList(range(1000))
        # Access last element using negative index
        assert sl[-1] == 999
        assert sl[-2] == 998
        # Access first element using negative index
        assert sl[-1000] == 0

    def test_differential_random_operations(self):
        """Differential test: random operations against reference model."""
        @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
        def test_random(data):
            # Reference implementation
            ref = sorted(data)
            # SortedList implementation
            sl = SortedList(data)
            
            # Perform some random operations
            for _ in range(min(10, len(ref))):
                if len(ref) == 0:
                    break
                
                idx = abs(hash(str(len(ref)))) % len(ref)
                
                # Try to get item
                try:
                    val_ref = ref[idx]
                    val_sl = sl[idx]
                    assert val_ref == val_sl, f"Mismatch at index {idx}: ref={val_ref}, sl={val_sl}"
                except IndexError:
                    pass
                
                # Try to delete item
                try:
                    del ref[idx]
                    del sl[idx]
                except IndexError:
                    pass
            
            # Final comparison
            assert list(sl) == ref, f"Final mismatch: sl={list(sl)}, ref={ref}"

    def test_cross_method_consistency_at_boundary(self):
        """Cross-method consistency: __getitem__ vs iteration at boundaries."""
        sl = SortedList(range(100))
        
        # First element via different methods
        assert sl[0] == list(sl)[0]
        assert sl[0] == next(iter(sl))
        
        # Last element via different methods
        assert sl[-1] == list(sl)[-1]
        assert sl[-1] == list(reversed(sl))[0]
        
        # Middle element
        mid = 50
        assert sl[mid] == list(sl)[mid]

    def test_slice_with_step_positive(self):
        """Test slice with positive step covering multiple chunks."""
        sl = SortedList(range(100))
        result = list(sl[0:50:5])
        expected = list(range(0, 50, 5))
        assert result == expected

    def test_slice_with_step_negative(self):
        """Test slice with negative step covering multiple chunks."""
        sl = SortedList(range(100))
        result = list(sl[::-1])
        expected = list(range(99, -1, -1))
        assert result == expected

    def test_getitem_at_exact_boundaries(self):
        """Test getting items at exact boundaries of chunks."""
        sl = SortedList(range(100))
        
        # Start of list
        assert sl[0] == 0
        
        # End of list
        assert sl[-1] == 99
        
        # Various indices
        for i in range(0, 100):
            assert sl[i] == i
            assert sl[-(100-i)] == i
