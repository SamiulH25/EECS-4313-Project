from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

def test_index_with_negative_start_and_stop():
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl.index(4, start=-2, stop=-1) == 3
