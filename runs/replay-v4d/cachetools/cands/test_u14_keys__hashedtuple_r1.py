import pickle
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools.keys import _HashedTuple


class Test_HashedTuple_Basic:
    def test_hash_computed_once(self):
        obj = _HashedTuple((1, 2, 3))
        h1 = hash(obj)
        h2 = hash(obj)
        assert h1 == h2

    def test_hash_different_for_different_values(self):
        a = _HashedTuple((1, 2, 3))
        b = _HashedTuple((1, 2, 4))
        assert hash(a) != hash(b)

    def test_add_returns_hashed_tuple(self):
        a = _HashedTuple((1, 2))
        b = _HashedTuple((3, 4))
        c = a + b
        assert isinstance(c, _HashedTuple)
        assert tuple(c) == (1, 2, 3, 4)

    def test_radd_returns_hashed_tuple(self):
        a = _HashedTuple((1, 2))
        b = (3, 4)
        c = b + a
        assert isinstance(c, _HashedTuple)
        assert tuple(c) == (3, 4, 1, 2)

    def test_getstate_returns_empty_dict(self):
        obj = _HashedTuple((1, 2, 3))
        state = obj.__getstate__()
        assert state == {}


class Test_HashedTuple_Equality_and_Hash_Consistency:
    def test_equality_with_regular_tuple(self):
        ht = _HashedTuple((1, 2, 3))
        reg = (1, 2, 3)
        assert ht == reg

    def test_hash_consistent_with_equality(self):
        ht = _HashedTuple((1, 2, 3))
        reg = (1, 2, 3)
        assert hash(ht) == hash(reg)

    def test_can_be_used_in_set(self):
        s = { _HashedTuple((1, 2)) }
        assert len(s) == 1

    def test_can_be_used_as_dict_key(self):
        d = { _HashedTuple((1, 2)): "value" }
        assert d[_HashedTuple((1, 2))] == "value"


class Test_HashedTuple_Empty_and_Boundary:
    def test_empty_tuple_hash(self):
        ht = _HashedTuple(())
        h = hash(ht)
        assert isinstance(h, int)

    def test_empty_tuple_add(self):
        a = _HashedTuple(())
        b = _HashedTuple((1, 2))
        c = a + b
        assert tuple(c) == (1, 2)

    def test_one_element_hash(self):
        ht = _HashedTuple((5,))
        assert hash(ht) == hash((5,))

    def test_add_boundary_empty_right(self):
        a = _HashedTuple((1, 2))
        b = _HashedTuple(())
        c = a + b
        assert tuple(c) == (1, 2)

    def test_add_boundary_empty_left(self):
        a = _HashedTuple(())
        b = _HashedTuple((3, 4))
        c = a + b
        assert tuple(c) == (3, 4)


class Test_HashedTuple_Metamorphic:
    def test_add_associativity(self):
        a = _HashedTuple((1,))
        b = _HashedTuple((2,))
        c = _HashedTuple((3,))
        left = (a + b) + c
        right = a + (b + c)
        assert tuple(left) == tuple(right)

    def test_add_identity_empty(self):
        a = _HashedTuple((1, 2, 3))
        empty = _HashedTuple(())
        assert tuple(a + empty) == tuple(a)
        assert tuple(empty + a) == tuple(a)

    def test_add_reversibility_via_radd(self):
        a = _HashedTuple((1, 2))
        b = _HashedTuple((3, 4))
        ab = a + b
        ba = b + a
        assert tuple(ab) == tuple(ba)


class Test_HashedTuple_Pickle_Compatibility:
    @pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
    def test_pickle_roundtrip(self, protocol):
        original = _HashedTuple((1, 2, 3))
        pickled = pickle.dumps(original, protocol=protocol)
        restored = pickle.loads(pickled)
        assert isinstance(restored, _HashedTuple)
        assert tuple(restored) == (1, 2, 3)
        assert hash(original) == hash(restored)


class Test_HashedTuple_Randomized:
    @given(st.lists(st.integers(), max_size=10))
    def test_random_list_to_hashedtuple(self, lst):
        ht = _HashedTuple(tuple(lst))
        assert tuple(ht) == lst
        assert hash(ht) == hash(tuple(lst))

    @given(st.lists(st.integers(), max_size=8).flatmap(lambda l: st.tuples(*l)))
    def test_random_tuples_addition(self, t1, t2):
        a = _HashedTuple(t1)
        b = _HashedTuple(t2)
        c = a + b
        expected = tuple(t1) + tuple(t2)
        assert tuple(c) == expected
        assert isinstance(c, _HashedTuple)


class Test_HashedTuple_Identity_and_Type:
    def test_is_instance_of_tuple(self):
        ht = _HashedTuple((1, 2, 3))
        assert isinstance(ht, tuple)

    def test_has_all_tuple_methods(self):
        ht = _HashedTuple((1, 2, 3))
        assert hasattr(ht, 'index')
        assert hasattr(ht, 'count')
        assert hasattr(ht, '__len__')

    def test_len_matches_content(self):
        for size in range(10):
            ht = _HashedTuple(tuple(range(size)))
            assert len(ht) == size


if __name__ == "__main__":
    pytest.main([__file__, "-v"])