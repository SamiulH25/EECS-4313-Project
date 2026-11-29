from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestBisectLeft:

    def test_bisect_left_empty(self):
        sl = SortedList()
        assert sl.bisect_left(42) == 0
