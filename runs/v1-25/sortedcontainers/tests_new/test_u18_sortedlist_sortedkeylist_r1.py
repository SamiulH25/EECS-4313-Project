import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

class TestSortedKeyListDiscard:

    def test_discard_all_occurrences(self):
        skl = SortedKeyList([1, 1, 1])
        skl.discard(1)
        assert list(skl) == []

@pytest.mark.parametrize('items', [[1, 2, 3], [1, 1, 2, 2, 3], [-5, -3, -1, 0, 5]])
def test_remove_all_occurrences(items):
    skl = SortedKeyList(items)
    unique_items = sorted(set(items))
    for item in unique_items:
        skl.remove(item)
    assert list(skl) == []
