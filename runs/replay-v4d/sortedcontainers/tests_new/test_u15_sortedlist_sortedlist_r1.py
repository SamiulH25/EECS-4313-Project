from sortedcontainers import *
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
        raise AssertionError(f'Expected {exc_type.__name__} to be raised')

def test_index_negative_indices():
    """Test index with negative indices for start and stop."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    assert sl.index('d', start=-2) == 3
    assert sl.index('c', start=-3) == 2
    assert sl.index('c', stop=-2) == 2
    assert sl.index('b', stop=-1) == 1
    assert sl.index('b', start=-4, stop=-1) == 1
