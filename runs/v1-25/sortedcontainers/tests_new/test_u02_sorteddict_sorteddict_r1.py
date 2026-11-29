import random
from hypothesis import given, settings, strategies as st
import pytest
from sortedcontainers import SortedDict

def test_update_boundary_condition():
    """Test update threshold condition at boundary."""
    sd = SortedDict(range(100))
    pairs = {'a': 1}
    sd.update(pairs)
    assert 'a' in sd
    assert sd['a'] == 1
