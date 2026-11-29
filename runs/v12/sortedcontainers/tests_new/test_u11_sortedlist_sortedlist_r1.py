"""Tests for SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__."""
from sortedcontainers import *
import random
from hypothesis import given, settings, strategies as st
import pytest
from sortedcontainers import SortedList

def prop_delitem_empty_slice(r: random.Random):
    """Empty slice delitem should raise IndexError."""
    sl = SortedList(range(100))
    start = r.randint(0, 100)
    stop = start
    with pytest.raises(IndexError):
        del sl[start:stop]

def prop_delitem_full_slice(r: random.Random):
    """Full slice delitem should clear the list."""
    sl = SortedList(range(100))
    start = 0
    stop = sl._len
    del sl[start:stop]
    assert sl._len == 0

def prop_delitem_single_element(r: random.Random):
    """Deleting single element at boundary should work."""
    sl = SortedList(range(100))
    for i in [0, 1, 2, 99, 100]:
        if i < sl._len:
            del sl[i]
            assert sl._len == 99
            break

def prop_getitem_empty_slice(r: random.Random):
    """Empty slice getitem should return empty list."""
    sl = SortedList(range(100))
    start = r.randint(0, 100)
    stop = start
    result = sl[start:stop]
    assert result == []

def prop_getitem_full_slice(r: random.Random):
    """Full slice getitem should return all elements."""
    sl = SortedList(range(100))
    start = 0
    stop = sl._len
    result = sl[start:stop]
    assert result == list(range(100))

def prop_getitem_single_element(r: random.Random):
    """Getting single element at boundary should work."""
    sl = SortedList(range(100))
    for i in [0, 1, 2, 99, 100]:
        if i < sl._len:
            result = sl[i]
            assert result == i
            break

def prop_getitem_negative_index(r: random.Random):
    """Negative index getitem should work correctly."""
    sl = SortedList(range(100))
    for neg_idx in [-1, -2, -50, -99]:
        pos_idx = sl._len + neg_idx
        if 0 <= pos_idx < sl._len:
            result = sl[neg_idx]
            assert result == pos_idx

def prop_iter_order(r: random.Random):
    """Iteration order should be sorted."""
    sl = SortedList([r.randint(0, 1000) for _ in range(50)])
    result = list(sl)
    assert result == sorted(result)

def prop_reversed_order(r: random.Random):
    """Reversed iteration should be reverse sorted."""
    sl = SortedList([r.randint(0, 1000) for _ in range(50)])
    result = list(reversed(sl))
    assert result == sorted(result, reverse=True)

def prop_setitem_raises(r: random.Random):
    """Setitem should raise NotImplementedError."""
    sl = SortedList(range(100))
    with pytest.raises(NotImplementedError):
        sl[0] = 5

@given(r=st.randoms())
@settings(max_examples=50)
def prop_differential_delitem(r: random.Random):
    """Differential test: __delitem__ should match reference model."""
    size = r.randint(1, 30)
    sl = SortedList(range(size))
    ref = list(range(size))
    for _ in range(r.randint(0, 10)):
        if r.random() < 0.3 and len(ref) > 0:
            idx = r.randint(0, len(ref) - 1)
            del sl[idx]
            ref.pop(idx)
        elif r.random() < 0.3:
            idx = r.randint(0, len(ref) - 1)
            ref.pop(idx)
        elif r.random() < 0.3:
            if len(ref) > 0:
                idx = r.randint(0, len(ref) - 1)
                del sl[idx]
        elif r.random() < 0.3:
            idx = r.randint(0, len(ref) - 1)
            del sl[idx]
            ref.pop(idx)
    assert list(sl) == ref

@given(r=st.randoms())
@settings(max_examples=50)
def prop_differential_getitem(r: random.Random):
    """Differential test: __getitem__ should match reference model."""
    size = r.randint(1, 30)
    sl = SortedList(range(size))
    ref = list(range(size))
    for _ in range(r.randint(0, 10)):
        if r.random() < 0.3:
            idx = r.randint(0, len(ref) - 1)
            assert sl[idx] == ref[idx]
        elif r.random() < 0.3:
            start = r.randint(0, len(ref))
            stop = r.randint(start, len(ref) + 1)
            assert sl[start:stop] == ref[start:stop]
        elif r.random() < 0.3:
            neg_idx = r.randint(-len(ref), -1)
            pos_idx = len(ref) + neg_idx
            if 0 <= pos_idx < len(ref):
                assert sl[neg_idx] == ref[pos_idx]

@given(r=st.randoms())
@settings(max_examples=50)
def prop_differential_iter(r: random.Random):
    """Differential test: __iter__ should match reference model."""
    size = r.randint(1, 30)
    sl = SortedList(range(size))
    ref = list(range(size))
    for _ in range(r.randint(0, 10)):
        if r.random() < 0.3:
            result = list(sl)
            assert result == ref
    assert list(sl) == ref

@given(r=st.randoms())
@settings(max_examples=50)
def prop_differential_reversed(r: random.Random):
    """Differential test: __reversed__ should match reference model."""
    size = r.randint(1, 30)
    sl = SortedList(range(size))
    ref = list(range(size))
    for _ in range(r.randint(0, 10)):
        if r.random() < 0.3:
            result = list(reversed(sl))
            assert result == ref[::-1]
    assert list(reversed(sl)) == ref[::-1]

def test_delitem_boundary_stop():
    """Test deleting at exact stop boundary."""
    sl = SortedList([1, 2, 3, 4, 5])
    del sl[4:5]
    assert sl == [1, 2, 3, 4]
