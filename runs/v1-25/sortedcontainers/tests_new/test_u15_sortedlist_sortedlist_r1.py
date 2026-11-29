from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import random

def test_index_start_stop_defaults():
    sl = SortedList('aaaabbbbccccddddeeeeffffgggghhhhiiiii')
    assert sl.index('a') == 0
    assert sl.index('e') == 15
    assert sl.index('i') == 29

def test_index_multiple_occurrences_first():
    sl = SortedList(['a', 'b', 'c', 'b', 'd'])
    sl._reset(1000)
    assert sl.index('b') == 0
