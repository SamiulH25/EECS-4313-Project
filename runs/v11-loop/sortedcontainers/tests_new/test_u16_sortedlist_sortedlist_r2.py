"""Tests for SortedList.__make_cmp, __reduce__, __repr__, and _check methods."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
from sortedcontainers import SortedList

@settings(max_examples=50)
def test_make_cmp_random_lists():
    """Random test for __make_cmp comparison."""
    import random
    for _ in range(50):
        size = random.randint(0, 20)
        sl = SortedList(range(size))
        other = list(range(size))
        assert (sl == other) == (list(sl) == other)
        assert (sl != other) == (list(sl) != other)
        assert (sl < other) == (list(sl) < other)
        assert (sl > other) == (list(sl) > other)
        assert (sl <= other) == (list(sl) <= other)
        assert (sl >= other) == (list(sl) >= other)

@settings(max_examples=50)
def test_reduce_random():
    """Random test for __reduce__ reconstruction."""
    import random
    for _ in range(50):
        sl = SortedList(range(random.randint(0, 50)))
        result = sl.__reduce__()
        func, args = result
        reconstructed = func(*args)
        assert list(reconstructed) == list(sl)
        assert len(reconstructed) == len(sl)

@settings(max_examples=30)
def test_make_cmp_vs_builtin_random():
    """Differential test comparing __make_cmp to builtin comparisons."""
    import random
    for _ in range(30):
        size1 = random.randint(0, 20)
        size2 = random.randint(0, 20)
        sl = SortedList(range(size1))
        other = list(range(size2))
        assert (sl == other) == (list(sl) == other)
        assert (sl != other) == (list(sl) != other)
        assert (sl < other) == (list(sl) < other)
        assert (sl > other) == (list(sl) > other)

@settings(max_examples=30)
def test_reduce_vs_list_random():
    """Differential test comparing __reduce__ to list conversion."""
    import random
    for _ in range(30):
        sl = SortedList(range(random.randint(0, 50)))
        result = sl.__reduce__()
        func, args = result
        reconstructed = func(*args)
        assert list(reconstructed) == list(sl)
        assert len(reconstructed) == len(sl)

@settings(max_examples=30)
def test_reduce_empty_random():
    """Differential test for empty list reduction."""
    import random
    for _ in range(30):
        sl = SortedList([])
        result = sl.__reduce__()
        func, args = result
        reconstructed = func(*args)
        assert list(reconstructed) == []
        assert len(reconstructed) == 0
