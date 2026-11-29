from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_bisect_left_empty_list():
    sl = SortedList()
    assert sl.bisect_left(0) == 0
