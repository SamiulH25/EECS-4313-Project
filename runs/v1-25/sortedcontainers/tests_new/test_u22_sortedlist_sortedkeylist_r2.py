import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList, SortedList

@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_differential_add_model(test_list):
    """Differential test for __add__ against reference model."""
    skl = SortedKeyList(test_list, key=lambda x: x)
    ref_result = sorted(skl) + sorted(SortedList(test_list))
    result = skl + SortedList(test_list)
    assert list(result) == ref_result
    assert isinstance(result, SortedKeyList)
