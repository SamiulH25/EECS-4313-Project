from sortedcontainers import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sortedcontainers import SortedList
from itertools import chain

@settings(max_examples=100)
@given(st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=20).map(sorted))
def test_differential_delitem_slice(hypothesis_list):
    """Differential test for __delitem__ with slices"""
    sl = SortedList(hypothesis_list.copy())
    ref_list = list(hypothesis_list.copy())
    for start in range(-len(hypothesis_list), len(hypothesis_list) + 1):
        for stop in range(-len(hypothesis_list), len(hypothesis_list) + 1):
            for step in [-2, -1, 1, 2]:
                try:
                    del sl[start:stop:step]
                    del ref_list[start:stop:step]
                    assert list(sl) == ref_list, f'Mismatch after del [{start}:{stop}:{step}]'
                except IndexError:
                    pass
