import random
'Tests for SortedList.update, __contains__, discard, remove - exposing bugs at risk points.'
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList

def _ref_contains(seq, value):
    return value in seq

def _ref_discard(seq, value):
    if value in seq:
        seq.remove(value)
    return seq

def _ref_remove(seq, value):
    if value not in seq:
        raise ValueError(f'{value!r} not in list')
    seq.remove(value)
    return seq

def _ref_update(seq, iterable):
    for v in iterable:
        seq.append(v)
    seq.sort()
    return seq

def _ref_len(seq):
    return len(seq)

def _ref_list(seq):
    return list(seq)

def prop_update_single_list_mode(r):
    """Update should work correctly in single-list mode (no _maxes)."""
    sl = SortedList()
    ref = []
    for i in range(10):
        vals = [r.randint(0, 100) for _ in range(r.randint(1, 5))]
        sl.update(vals)
        _ref_update(ref, vals)
        assert list(sl) == ref, f'After update {vals}, sl={list(sl)}, ref={ref}'
        assert len(sl) == len(ref), f'len mismatch: sl={len(sl)}, ref={len(ref)}'
        assert _ref_contains(list(sl), r.randint(0, 100)) == _ref_contains(ref, r.randint(0, 100))

def prop_update_boundary_at_load_factor(r):
    """Test update at the boundary where len(values)*4 >= self._len triggers rebuild."""
    sl = SortedList()
    ref = []
    for v in range(10):
        sl.add(v)
        ref.append(v)
    test_vals = list(range(25, 50))
    sl.update(test_vals)
    _ref_update(ref, test_vals)
    assert list(sl) == ref, f'Update at boundary failed: sl={list(sl)}, ref={ref}'
    assert len(sl) == len(ref)

def prop_update_empty_values(r):
    """Update with empty iterable should be a no-op."""
    sl = SortedList([1, 2, 3])
    ref = [1, 2, 3]
    sl.update([])
    _ref_update(ref, [])
    assert list(sl) == ref
    assert len(sl) == len(ref)

def prop_update_with_duplicates(r):
    """Update should preserve all values including duplicates."""
    sl = SortedList()
    ref = []
    for _ in range(20):
        vals = [r.randint(0, 10) for _ in range(r.randint(1, 5))]
        sl.update(vals)
        _ref_update(ref, vals)
        assert list(sl) == ref, f'Duplicate handling failed: sl={list(sl)}, ref={ref}'
        assert len(sl) == len(ref)

def prop_discard_single_list_mode(r):
    """Discard should work correctly in single-list mode."""
    sl = SortedList()
    ref = []
    for v in range(20):
        sl.add(v)
        ref.append(v)
    for _ in range(10):
        val = r.randint(0, 19)
        sl.discard(val)
        _ref_discard(ref, val)
        assert list(sl) == ref, f'After discard {val}: sl={list(sl)}, ref={ref}'
        assert len(sl) == len(ref)

def prop_discard_nonexistent_single_list_mode(r):
    """Discard of nonexistent value should be a no-op."""
    sl = SortedList([1, 2, 3, 4, 5])
    ref = [1, 2, 3, 4, 5]
    for _ in range(10):
        val = r.randint(10, 20)
        sl.discard(val)
        _ref_discard(ref, val)
        assert list(sl) == ref, f'Discard nonexistent {val}: sl={list(sl)}, ref={ref}'
        assert len(sl) == len(ref)

def prop_discard_with_duplicates_single_list_mode(r):
    """Discard should remove only one instance of duplicate values."""
    sl = SortedList([1, 1, 1, 2, 2, 3])
    ref = [1, 1, 1, 2, 2, 3]
    sl.discard(1)
    _ref_discard(ref, 1)
    assert list(sl) == ref, f'After discard(1): sl={list(sl)}, ref={ref}'
    assert len(sl) == len(ref)
    sl.discard(2)
    _ref_discard(ref, 2)
    assert list(sl) == ref, f'After discard(2): sl={list(sl)}, ref={ref}'

def prop_remove_single_list_mode(r):
    """Remove should work correctly in single-list mode."""
    sl = SortedList()
    ref = []
    for v in range(20):
        sl.add(v)
        ref.append(v)
    for _ in range(10):
        val = r.randint(0, 19)
        sl.remove(val)
        _ref_remove(ref, val)
        assert list(sl) == ref, f'After remove {val}: sl={list(sl)}, ref={ref}'
        assert len(sl) == len(ref)

def prop_remove_nonexistent_single_list_mode(r):
    """Remove of nonexistent value should raise ValueError."""
    sl = SortedList([1, 2, 3, 4, 5])
    ref = [1, 2, 3, 4, 5]
    for _ in range(10):
        val = r.randint(10, 20)
        with pytest.raises(ValueError):
            sl.remove(val)
        assert list(sl) == ref, f"Remove nonexistent {val} didn't raise"
        assert len(sl) == len(ref)

def prop_remove_with_duplicates_single_list_mode(r):
    """Remove should remove only one instance of duplicate values."""
    sl = SortedList([1, 1, 1, 2, 2, 3])
    ref = [1, 1, 1, 2, 2, 3]
    sl.remove(1)
    _ref_remove(ref, 1)
    assert list(sl) == ref, f'After remove(1): sl={list(sl)}, ref={ref}'
    assert len(sl) == len(ref)

def prop_contains_single_list_mode(r):
    """Contains should work correctly in single-list mode."""
    sl = SortedList()
    ref = []
    for v in range(20):
        sl.add(v)
        ref.append(v)
    for _ in range(50):
        val = r.randint(0, 25)
        assert (val in sl) == _ref_contains(ref, val), f'Contains mismatch for {val}: sl={list(sl)}, ref={ref}'

def prop_contains_boundary_at_end_single_list_mode(r):
    """Contains at the boundary (end of list) should work correctly."""
    sl = SortedList(range(100))
    ref = list(range(100))
    for i in range(101):
        val = r.randint(0, 100)
        assert (val in sl) == _ref_contains(ref, val), f'Contains at boundary {val} failed'

def prop_contains_empty_single_list_mode(r):
    """Contains on empty list should always be False."""
    sl = SortedList()
    assert len(sl) == 0
    for _ in range(10):
        val = r.randint(0, 100)
        assert val not in sl, f'Empty list contains {val}'

def prop_update_large_values_single_list_mode(r):
    """Update with large values should work correctly."""
    sl = SortedList()
    ref = []
    for _ in range(5):
        vals = [r.randint(0, 1000000) for _ in range(r.randint(1, 10))]
        sl.update(vals)
        _ref_update(ref, vals)
        assert list(sl) == ref, f'Large values failed: sl={list(sl)}, ref={ref}'

def prop_discard_preserves_order_single_list_mode(r):
    """Discard should preserve sorted order."""
    sl = SortedList(range(100))
    ref = list(range(100))
    for _ in range(50):
        val = r.randint(0, 99)
        sl.discard(val)
        _ref_discard(ref, val)
        assert list(sl) == sorted(sl), f'Order not preserved after discard'
        assert list(sl) == ref, f'Discard order: sl={list(sl)}, ref={ref}'

def prop_remove_preserves_order_single_list_mode(r):
    """Remove should preserve sorted order."""
    sl = SortedList(range(100))
    ref = list(range(100))
    for _ in range(50):
        val = r.randint(0, 99)
        sl.remove(val)
        _ref_remove(ref, val)
        assert list(sl) == sorted(sl), f'Order not preserved after remove'
        assert list(sl) == ref, f'Remove order: sl={list(sl)}, ref={ref}'

def prop_update_consistency_with_add(r):
    """Update should be equivalent to multiple adds."""
    sl = SortedList()
    ref = []
    vals = [r.randint(0, 100) for _ in range(20)]
    sl.update(vals)
    _ref_update(ref, vals)
    assert list(sl) == ref, f'Update vs add: sl={list(sl)}, ref={ref}'
    assert len(sl) == len(ref)

def test_discard_all_duplicates():
    """Discard should remove only one instance."""
    sl = SortedList([1, 1, 1, 1, 1])
    sl.discard(1)
    assert list(sl) == [1, 1, 1, 1]
    assert len(sl) == 4

def test_contains_boundary_values():
    """Contains should work at boundary values."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 1 in sl
    assert 2 in sl
    assert 3 in sl
    assert 4 in sl
    assert 5 in sl
    assert 0 not in sl
    assert 6 not in sl

def test_contains_with_duplicates():
    """Contains should return True for duplicates."""
    sl = SortedList([1, 1, 1, 2, 2, 3])
    assert 1 in sl
    assert 2 in sl
    assert 3 in sl

def test_discard_preserves_sorted_order():
    """Discard should maintain sorted order."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl.discard(5)
    assert list(sl) == [1, 2, 3, 4, 6, 7, 8, 9, 10]
    assert list(sl) == sorted(sl)

def test_update_then_discard():
    """Update followed by discard should work correctly."""
    sl = SortedList()
    sl.update([5, 1, 3, 2, 4])
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]
    assert len(sl) == 4

def test_discard_then_update():
    """Discard followed by update should work correctly."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    sl.update([6, 7])
    assert list(sl) == [1, 2, 4, 5, 6, 7]
    assert len(sl) == 6

def test_discard_and_remove_consistency():
    """Discard and remove should be consistent for existing values."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert 3 not in sl
    sl2 = SortedList([1, 2, 3, 4, 5])
    sl2.remove(3)
    assert 3 not in sl2
    assert list(sl) == list(sl2)

def test_discard_len_consistency():
    """Discard should correctly adjust length."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert len(sl) == 4
    assert list(sl) == [1, 2, 4, 5]

def test_discard_float():
    """Discard should handle floats."""
    sl = SortedList([1.5, 2.5, 3.5])
    sl.discard(2.5)
    assert list(sl) == [1.5, 3.5]
    assert len(sl) == 2

def test_discard_string():
    """Discard should handle strings."""
    sl = SortedList(['apple', 'banana', 'cherry'])
    sl.discard('banana')
    assert list(sl) == ['apple', 'cherry']

def test_prop_discard_single_list_mode_seed0():
    prop_discard_single_list_mode(random.Random(0))

def test_prop_discard_single_list_mode_seed1():
    prop_discard_single_list_mode(random.Random(1))

def test_prop_discard_with_duplicates_single_list_mode_seed0():
    prop_discard_with_duplicates_single_list_mode(random.Random(0))

def test_prop_discard_with_duplicates_single_list_mode_seed1():
    prop_discard_with_duplicates_single_list_mode(random.Random(1))

def test_prop_contains_single_list_mode_seed0():
    prop_contains_single_list_mode(random.Random(0))

def test_prop_contains_single_list_mode_seed1():
    prop_contains_single_list_mode(random.Random(1))

def test_prop_contains_boundary_at_end_single_list_mode_seed0():
    prop_contains_boundary_at_end_single_list_mode(random.Random(0))

def test_prop_contains_boundary_at_end_single_list_mode_seed1():
    prop_contains_boundary_at_end_single_list_mode(random.Random(1))

def test_prop_discard_preserves_order_single_list_mode_seed0():
    prop_discard_preserves_order_single_list_mode(random.Random(0))

def test_prop_discard_preserves_order_single_list_mode_seed1():
    prop_discard_preserves_order_single_list_mode(random.Random(1))
