from sortedcontainers import *
from sortedcontainers import SortedKeyList
from random import Random

def test_contains_with_string_key():
    sl = SortedKeyList(['apple', 'banana', 'cherry'], key=len)
    assert sl.__contains__('apple') == True
    assert sl.__contains__('banana') == True
    assert sl.__contains__('cherry') == True
    assert sl.__contains__('test') == False

def test_discard_duplicate_with_key():
    sl = SortedKeyList([1, 3, 5], key=lambda x: x % 2)
    sl.discard(3)
    assert 3 not in sl
    assert len(sl) == 2

def test_contains_with_string_key():
    sl = SortedKeyList(['hello', 'world', 'test'], key=len)
    assert sl.__contains__('hello') == True
    assert sl.__contains__('world') == True
    assert sl.__contains__('test') == True
    assert sl.__contains__('hi') == False

def test_contains_with_key_and_duplicates():
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x % 3)
    assert sl.__contains__(1) == True
    assert sl.__contains__(2) == True
    assert sl.__contains__(3) == True
    assert sl.__contains__(4) == True
    assert sl.__contains__(5) == True
    assert sl.__contains__(0) == False
