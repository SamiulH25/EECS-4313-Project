from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import copy
from cachetools.keys import _HashedTuple


class TestHashedTupleHash:
    def test_hash_first_call_computes_and_caches(self):
        obj = _HashedTuple((1, 2, 3))
        h1 = obj.__hash__()
        h2 = obj.__hash__()
        assert h1 == h2

    def test_hash_second_call_returns_cached_value(self):
        obj = _HashedTuple((1, 2, 3))
        h1 = hash(obj)
        h2 = obj.__hash__()
        assert h1 == h2

    def test_hash_consistency_with_tuple(self):
        data = (1, 2, 3)
        hashed = _HashedTuple(data)
        assert hash(hashed) == hash(data)

    def test_hash_different_objects_same_data(self):
        t1 = _HashedTuple((1, 2, 3))
        t2 = _HashedTuple((1, 2, 3))
        assert hash(t1) == hash(t2)

    def test_hash_empty_tuple(self):
        obj = _HashedTuple(())
        assert hash(obj) == hash(())

    def test_hash_single_element(self):
        for val in [0, 1, -1, "a", None]:
            obj = _HashedTuple((val,))
            assert hash(obj) == hash((val,))


class TestHashedTupleAdd:
    def test_add_right_side(self):
        obj = _HashedTuple((1, 2))
        result = obj + (3,)
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (1, 2, 3)

    def test_add_left_side(self):
        obj = _HashedTuple((1, 2))
        result = (0,) + obj
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (0, 1, 2)

    def test_add_empty_left(self):
        obj = _HashedTuple((1, 2))
        result = () + obj
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (1, 2)

    def test_add_empty_right(self):
        obj = _HashedTuple((1, 2))
        result = obj + ()
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (1, 2)

    def test_add_two_hashed_tuples(self):
        t1 = _HashedTuple((1, 2))
        t2 = _HashedTuple((3, 4))
        result = t1 + t2
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (1, 2, 3, 4)

    def test_add_with_non_tuple(self):
        obj = _HashedTuple((1, 2))
        result = obj + [3]
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (1, 2, 3)


class TestHashedTupleRadd:
    def test_radd_with_int(self):
        obj = _HashedTuple((1, 2))
        result = 0 + obj
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == (0, 1, 2)

    def test_radd_with_string(self):
        obj = _HashedTuple((1, 2))
        result = "" + obj
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == ("", 1, 2)

    def test_radd_with_list(self):
        obj = _HashedTuple((1, 2))
        result = [] + obj
        assert isinstance(result, _HashedTuple)
        assert tuple(result) == ([], 1, 2)

    def test_radd_preserves_order(self):
        obj = _HashedTuple((1, 2, 3))
        result = "prefix" + obj
        assert tuple(result) == ("prefix", 1, 2, 3)


class TestHashedTupleGetState:
    def test_getstate_returns_dict(self):
        obj = _HashedTuple((1, 2, 3))
        state = obj.__getstate__()
        assert isinstance(state, dict)

    def test_getstate_is_empty(self):
        obj = _HashedTuple((1, 2, 3))
        state = obj.__getstate__()
        assert state == {}

    def test_getstate_for_empty_tuple(self):
        obj = _HashedTuple(())
        state = obj.__getstate__()
        assert state == {}

    def test_pickle_roundtrip(self):
        original = _HashedTuple((1, 2, 3))
        pickled = copy.deepcopy(original)
        assert tuple(pickled) == tuple(original)


@given(st.lists(st.integers(), min_size=0, max_size=10).flatmap(lambda lst: st.builds(_HashedTuple, (lst,))))
def test_hash_consistency_random_input(obj):
    """Test that hash is consistent across multiple calls."""
    h1 = obj.__hash__()
    h2 = obj.__hash__()
    h3 = hash(obj)
    assert h1 == h2 == h3


@given(st.lists(st.booleans(), min_size=0, max_size=10).flatmap(lambda lst: st.builds(_HashedTuple, (lst,))))
def test_add_consistency_random_input(left, right):
    """Test that addition produces consistent results."""
    left_obj = _HashedTuple(left)
    right_obj = _HashedTuple(right)
    
    # Test left + right
    result1 = left_obj + right_obj
    expected1 = tuple(left) + tuple(right)
    assert tuple(result1) == expected1
    
    # Test right + left
    result2 = right_obj + left_obj
    expected2 = tuple(right) + tuple(left)
    assert tuple(result2) == expected2
    
    # Test radd
    result3 = () + left_obj
    expected3 = tuple(left)
    assert tuple(result3) == expected3
    
    result4 = right_obj + ()
    expected4 = tuple(right)
    assert tuple(result4) == expected4
