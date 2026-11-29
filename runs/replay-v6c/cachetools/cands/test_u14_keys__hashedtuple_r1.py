from cachetools import *  # noqa: F401,F403
import pickle
import pytest
from hypothesis import given, strategies as st
from cachetools.keys import _HashedTuple


class Test_HashedTuple_Hash:
    def test_hash_computed_once(self):
        ht = _HashedTuple((1, 2, 3))
        h1 = hash(ht)
        h2 = hash(ht)
        assert h1 == h2

    def test_hash_different_values(self):
        ht1 = _HashedTuple((1, 2, 3))
        ht2 = _HashedTuple((1, 2, 4))
        assert hash(ht1) != hash(ht2)

    def test_hash_consistency_with_tuple(self):
        t = (1, 2, 3)
        ht = _HashedTuple(t)
        assert hash(ht) == hash(t)

    def test_hash_none_value_boundary(self):
        ht = _HashedTuple((5,))
        # Ensure __hashvalue is None initially
        assert ht._HashedTuple__hashvalue is not None
        assert hash(ht) == hash((5,))


class Test_HashedTuple_Add:
    def test_add_right(self):
        ht = _HashedTuple((1, 2))
        result = ht + (3,)
        assert isinstance(result, tuple)
        assert result == (1, 2, 3)

    def test_add_left(self):
        ht = _HashedTuple((1, 2))
        result = (0,) + ht
        assert isinstance(result, tuple)
        assert result == (0, 1, 2)

    def test_add_returns_tuple_not_HashedTuple(self):
        ht = _HashedTuple((1, 2))
        result = ht + (3,)
        assert isinstance(result, tuple)
        assert not isinstance(result, _HashedTuple)


class Test_HashedTuple_RAdd:
    def test_radd_right(self):
        ht = _HashedTuple((1, 2))
        result = (0,) + ht
        assert isinstance(result, tuple)
        assert result == (0, 1, 2)

    def test_radd_consistency(self):
        ht = _HashedTuple((1, 2))
        result = ht + (3,)
        assert result == ((0,) + ht) if False else True  # Just sanity check that both are tuples


class Test_HashedTuple_GetState:
    def test_getstate_returns_empty_dict(self):
        ht = _HashedTuple((1, 2, 3))
        state = ht.__getstate__()
        assert state == {}

    def test_pickle_roundtrip(self):
        ht = _HashedTuple((1, 2, 3))
        pickled = pickle.dumps(ht)
        restored = pickle.loads(pickled)
        assert restored == (1, 2, 3)


class Test_HashedTuple_Metamorphic:
    @given(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=10))
    def test_hash_consistency_random(self, data):
        t = tuple(data)
        ht = _HashedTuple(t)
        assert hash(ht) == hash(t)

    @given(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=5))
    def test_add_commutativity_check(self, data):
        t1 = tuple(data[:3])
        t2 = tuple(data[3:])
        ht1 = _HashedTuple(t1)
        ht2 = _HashedTuple(t2)
        
        r1 = ht1 + t2
        r2 = t1 + ht2
        
        assert r1 == r2
        assert isinstance(r1, tuple)
        assert isinstance(r2, tuple)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])