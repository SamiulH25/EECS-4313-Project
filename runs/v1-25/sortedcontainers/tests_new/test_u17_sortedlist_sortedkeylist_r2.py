import random
from operator import neg
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedKeyList

def modulo(val):
    return val % 10

def test_expand_updates_index_correctly():
    """Test that index array updates correctly after expansion."""
    load_factor = 2
    skl = SortedKeyList()
    skl._load = load_factor
    for i in range(5):
        skl.add(i)
    initial_len = len(skl._index)
    assert initial_len >= 1
    skl.add(10)
    assert len(skl._index) == 2, 'Index should have 2 elements after 2 sublists'

def test_clear_resets_all_internal_state():
    """Test clear resets all internal state including index."""
    skl = SortedKeyList([3, 1, 2])
    skl._reset(1000)
    assert skl._len == 0
    assert skl._lists == []
    assert skl._keys == []
    assert skl._maxes == []
    assert skl._index == []
