"""Tests for SortedList.index, __add__, __iadd__, __mul__, __imul__ risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, example
from hypothesis.strategies import integers, lists, text
from sortedcontainers import SortedList
import random

def test_index_stop_equals_left():
    """When stop equals left, should return left (left <= stop is true)."""
    sl = SortedList(['a', 'b', 'c', 'c', 'd'])
    assert sl.index('c', start=0, stop=2) == 2
