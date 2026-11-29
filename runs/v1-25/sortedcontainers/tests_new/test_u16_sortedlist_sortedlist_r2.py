import random
import pickle
from itertools import chain
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_check_maxes_boundary_cases():
    """Test _maxes invariant at various list states."""
    sl = SortedList()
    sl._check()
    sl.add(5)
    sl._check()
    sl.add(3)
    sl._check()
    sl.add(1)
    sl._check()
    sl._reset(1)
    sl.add(10)
    sl.add(20)
    sl._check()
