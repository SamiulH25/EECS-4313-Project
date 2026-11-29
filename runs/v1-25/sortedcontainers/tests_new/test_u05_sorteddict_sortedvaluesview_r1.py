"""Tests for SortedValuesView.__getitem__ in sortedcontainers."""
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict

def test_boundary_first_and_last():
    """Test boundary conditions at first and last positions."""
    sd = SortedDict({'first': 100, 'middle': 200, 'last': 300})
    svv = sd.values()
    assert svv[0] == 100
    assert svv[-3] == 100
    assert svv[-1] == 300
    assert svv[2] == 300
    assert svv[1] == 200
    assert svv[-2] == 200
