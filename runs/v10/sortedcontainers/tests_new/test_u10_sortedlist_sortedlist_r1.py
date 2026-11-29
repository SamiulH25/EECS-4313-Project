from sortedcontainers import *
import pytest
from sortedcontainers import SortedList
from hypothesis import given, strategies as st
import random

class TestBisectMethods:
    """Tests for bisect_left and bisect_right."""

    def test_bisect_left_empty(self):
        """Test bisect_left on empty list."""
        sl = SortedList()
        assert sl.bisect_left(5) == 0
