from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_contains_bug_5():
    skl = SortedKeyList([1, 2, 3, 4], key=lambda x: x // 2)
    assert 1 in skl
    assert 2 in skl
    assert 3 in skl
    assert 4 in skl

def test_contains_bug_6():
    skl = SortedKeyList(list(range(20)), key=lambda x: x // 5)
    for i in range(20):
        assert i in skl
