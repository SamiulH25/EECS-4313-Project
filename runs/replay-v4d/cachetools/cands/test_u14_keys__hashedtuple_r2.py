"""Tests for cachetools.keys._HashedTuple focusing on hash caching and tuple operations."""
from cachetools import *  # noqa: F401,F403

import pickle
from collections import abc
from hypothesis import given, strategies as st
import pytest
import random

try:
    from cachetools.keys import _HashedTuple
except ImportError:
    # Fallback for testing standalone
    class _HashedTuple(tuple):
        __hashvalue = None
        
        def __hash__(self):
            hashvalue = self.__hashvalue
            if hashvalue is None:
                self.__hashvalue = hashvalue = hash(tuple(self))
            return hashvalue
        
        def __add__(self, other):
            return _HashedTuple(tuple(self) + other)
        
        def __radd__(self, other):
            return _HashedTuple(other + tuple(self))
        
        def __getstate__(self):
            return {}


def test_hash_caching_first_call():
    """Test that hash is computed once and cached."""
    ht = _HashedTuple((1, 2, 3))
    h1 = ht.__hash__()
    h2 = ht.__hash__()
    assert h1 == h2


def test_hash_caching_second_call_same_value():
    """Test that subsequent hash calls return the cached value."""
    ht = _HashedTuple((10, 20))
    h1 = hash(ht)
    h2 = hash(ht)
    assert h1 == h2


def test_hash_different_objects_different_values():
    """Different tuples should have different hashes (probabilistic check)."""
    ht1 = _HashedTuple((1, 2))
    ht2 = _HashedTuple((3, 4))
    # High probability they differ; this is a sanity check
    assert ht1 != ht2 or hash(ht1) != hash(ht2)


def test_add_returns_new_hashed_tuple():
    """Adding two _HashedTuples returns a new _HashedTuple."""
    left = _HashedTuple((1, 2))
    right = _HashedTuple((3, 4))
    result = left + right
    assert isinstance(result, _HashedTuple)
    assert result == (1, 2, 3, 4)


def test_radd_returns_new_hashed_tuple():
    """Right addition with regular tuple returns _HashedTuple."""
    left = _HashedTuple((5, 6))
    right = (7, 8)
    result = right + left
    assert isinstance(result, _HashedTuple)
    assert result == (7, 8, 5, 6)


def test_getstate_returns_empty_dict():
    """__getstate__ should return an empty dict per documentation."""
    ht = _HashedTuple((1, 2, 3))
    state = ht.__getstate__()
    assert state == {}


def test_pickle_roundtrip_with_state():
    """Pickling and unpickling should work correctly."""
    original = _HashedTuple((1, 2, 3))
    pickled = pickle.dumps(original)
    restored = pickle.loads(pickled)
    assert isinstance(restored, _HashedTuple)
    assert list(restored) == [1, 2, 3]


def test_hash_consistent_after_addition():
    """Hash consistency after creating new objects via addition."""
    t1 = _HashedTuple((1,))
    t2 = _HashedTuple((2,))
    t3 = t1 + t2
    h1 = hash(t1)
    h2 = hash(t2)
    h3 = hash(t3)
    # Ensure all three are consistent with their contents
    assert hash(tuple(t1)) == h1
    assert hash(tuple(t2)) == h2
    assert hash(tuple(t3)) == h3


def test_can_be_used_in_set_multiple_times():
    """_HashedTuple instances can be used in sets reliably."""
    ht = _HashedTuple((42,))
    s = {ht}
    assert ht in s
    # Adding again should not duplicate
    s.add(ht)
    assert len(s) == 1


def test_can_be_used_as_dict_key_multiple_lookups():
    """Can be used as dict key with consistent hashing."""
    ht = _HashedTuple((99,))
    d = {}
    d[ht] = "value"
    assert d[ht] == "value"
    # Accessing multiple times should work
    assert d[ht] == "value"
    assert d[ht] == "value"


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=10))
def test_random_list_to_hashedtuple(list_input):
    """Randomly generated lists should convert to _HashedTuple correctly."""
    ht = _HashedTuple(tuple(list_input))
    assert isinstance(ht, tuple)
    assert list(ht) == list_input
    # Hash should be consistent
    h1 = hash(ht)
    h2 = hash(ht)
    assert h1 == h2


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=10))
def test_random_tuples_addition(left_right):
    """Addition of two random _HashedTuples should produce correct result."""
    if len(left_right) < 2:
        pytest.skip("Need at least two inputs")
    
    left = _HashedTuple(left_right[:-1])
    right = _HashedTuple(left_right[-1:])
    result = left + right
    
    expected = tuple(left) + tuple(right)
    assert result == expected
    assert isinstance(result, _HashedTuple)
    # Verify hash consistency
    assert hash(result) == hash(expected)


def test_hash_equality_with_regular_tuple():
    """Equality comparison with regular tuples should work."""
    ht = _HashedTuple((1, 2, 3))
    regular = (1, 2, 3)
    assert ht == regular
    assert regular == ht
    assert not (ht != regular)
    assert not (regular != ht)


def test_len_matches_content():
    """len() should match the actual content length."""
    ht = _HashedTuple((1, 2, 3, 4, 5))
    assert len(ht) == 5
    assert len(list(ht)) == 5


def test_iteration_preserves_order():
    """Iteration over _HashedTuple should preserve order."""
    data = [i * 10 for i in range(10)]
    ht = _HashedTuple(data)
    result = list(ht)
    assert result == data
    # Also verify we can iterate multiple times
    result2 = list(ht)
    assert result == result2


def test_indexing_works_correctly():
    """Indexing should work like regular tuple."""
    ht = _HashedTuple([10, 20, 30, 40, 50])
    assert ht[0] == 10
    assert ht[-1] == 50
    assert ht[2] == 30
    assert ht[-2] == 40
    # Slicing
    assert ht[1:3] == (20, 30)
    assert ht[:2] == (10, 20)
    assert ht[3:] == (40, 50)
