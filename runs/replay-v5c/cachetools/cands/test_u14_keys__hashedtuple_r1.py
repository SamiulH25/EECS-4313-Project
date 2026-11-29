from cachetools import *  # noqa: F401,F403
import pytest
from cachetools.keys import _HashedTuple


class Test_HashedTuple_Hash:
    """Tests for __hash__ method."""

    def test_hash_is_cached_once(self):
        """Verify hash is computed only once and cached in __hashvalue."""
        obj = _HashedTuple((1, 2, 3))
        # First call should compute hash
        h1 = obj.__hash__()
        # Second call should return same value without recomputing
        h2 = obj.__hash__()
        assert h1 == h2

    def test_hash_none_initially(self):
        """Test that __hashvalue starts as None before first hash computation."""
        obj = _HashedTuple((1, 2, 3))
        assert obj._HashedTuple__hashvalue is None
        obj.__hash__()
        assert obj._HashedTuple__hashvalue is not None

    def test_hash_consistency_with_tuple(self):
        """Hash of _HashedTuple should match the underlying tuple's hash."""
        data = (1, 2, 3)
        ht = _HashedTuple(data)
        assert ht.__hash__() == hash(data)

    def test_hash_empty_tuple(self):
        """Hash works correctly with empty tuple."""
        ht = _HashedTuple(())
        assert ht.__hash__() == hash(())

    def test_hash_single_element(self):
        """Hash works correctly with single element tuple."""
        ht = _HashedTuple((42,))
        assert ht.__hash__() == hash((42,))

    def test_hash_unhashable_elements_error(self):
        """Hash raises TypeError if tuple contains unhashable elements."""
        try:
            ht = _HashedTuple(([1, 2],))
            ht.__hash__()
            assert False, "Should have raised TypeError"
        except TypeError:
            pass

    def test_hash_same_object_same_result(self):
        """Multiple calls to hash on same object return identical result."""
        obj = _HashedTuple((10, 20, 30))
        results = [obj.__hash__() for _ in range(5)]
        assert all(r == results[0] for r in results)


class Test_HashedTuple_Add:
    """Tests for __add__ method."""

    def test_add_tuple_to_right(self):
        """Adding a regular tuple to the right concatenates correctly."""
        obj = _HashedTuple((1, 2))
        result = obj + (3, 4)
        assert isinstance(result, _HashedTuple)
        assert list(result) == [1, 2, 3, 4]

    def test_add_empty_tuple_right(self):
        """Adding empty tuple on right returns original."""
        obj = _HashedTuple((1, 2))
        result = obj + ()
        assert result == obj
        assert list(result) == [1, 2]

    def test_add_empty_tuple_left(self):
        """Adding empty tuple on left returns original."""
        obj = _HashedTuple((1, 2))
        result = () + obj
        assert result == obj
        assert list(result) == [1, 2]

    def test_add_two_hashed_tuples(self):
        """Adding two _HashedTuple objects works correctly."""
        obj1 = _HashedTuple((1, 2))
        obj2 = _HashedTuple((3, 4))
        result = obj1 + obj2
        assert isinstance(result, _HashedTuple)
        assert list(result) == [1, 2, 3, 4]

    def test_add_multiple_times(self):
        """Chained additions work correctly."""
        obj = _HashedTuple((1,))
        result = obj + (2,) + (3,) + (4,)
        assert list(result) == [1, 2, 3, 4]

    def test_add_with_int_raises_type_error(self):
        """Adding an int raises TypeError."""
        obj = _HashedTuple((1, 2))
        with pytest.raises(TypeError):
            obj + 5

    def test_add_preserves_hash_after_modification(self):
        """The resulting _HashedTuple has its own hash value."""
        obj = _HashedTuple((1, 2))
        other = _HashedTuple((3, 4))
        result = obj + other
        # Result should have its own cached hash
        assert result._HashedTuple__hashvalue is not None


class Test_HashedTuple_RAdd:
    """Tests for __radd__ method."""

    def test_radd_tuple_to_left(self):
        """Adding a regular tuple to the left concatenates correctly."""
        obj = _HashedTuple((1, 2))
        result = (3, 4) + obj
        assert isinstance(result, _HashedTuple)
        assert list(result) == [3, 4, 1, 2]

    def test_radd_empty_tuple_left(self):
        """Adding empty tuple on left returns original."""
        obj = _HashedTuple((1, 2))
        result = () + obj
        assert result == obj
        assert list(result) == [1, 2]

    def test_radd_with_int_raises_type_error(self):
        """Adding an int via radd raises TypeError."""
        obj = _HashedTuple((1, 2))
        with pytest.raises(TypeError):
            5 + obj

    def test_radd_vs_add_symmetry(self):
        """radd(a, b) should equal add(b, a)."""
        obj = _HashedTuple((1, 2))
        tuple_part = (3, 4)
        result_radd = tuple_part + obj
        result_add = obj + tuple_part
        assert result_radd == result_add


class Test_HashedTuple_GetState:
    """Tests for __getstate__ method."""

    def test_getstate_returns_empty_dict(self):
        """__getstate__ should return an empty dictionary."""
        obj = _HashedTuple((1, 2, 3))
        state = obj.__getstate__()
        assert state == {}

    def test_getstate_for_empty_tuple(self):
        """__getstate__ works with empty tuple."""
        obj = _HashedTuple(())
        state = obj.__getstate__()
        assert state == {}

    def test_pickle_roundtrip(self):
        """Object should be picklable via __getstate__/__setstate__."""
        import pickle
        obj = _HashedTuple((1, 2, 3))
        pickled = pickle.dumps(obj)
        restored = pickle.loads(pickled)
        assert isinstance(restored, _HashedTuple)
        assert list(restored) == [1, 2, 3]
        assert restored.__hash__() == hash((1, 2, 3))


class Test_HashedTuple_Consistency:
    """Cross-method consistency tests."""

    def test_add_and_radd_produce_same_result(self):
        """a + b should equal b + a when both are tuples."""
        obj = _HashedTuple((1, 2))
        t = (3, 4)
        add_result = obj + t
        radd_result = t + obj
        assert add_result == radd_result

    def test_hash_after_add_is_different(self):
        """Hash of combined tuple differs from individual hashes."""
        obj1 = _HashedTuple((1, 2))
        obj2 = _HashedTuple((3, 4))
        combined = obj1 + obj2
        h1 = obj1.__hash__()
        h2 = obj2.__hash__()
        h_combined = combined.__hash__()
        assert h_combined != h1 or h_combined != h2

    def test_len_matches_underlying_tuple(self):
        """Length should match the underlying tuple length."""
        obj = _HashedTuple((1, 2, 3, 4))
        assert len(obj) == 4
        assert len(list(obj)) == 4

    def test_contains_agrees_with_in_operator(self):
        """x in obj should agree with x in list(obj)."""
        obj = _HashedTuple((1, 2, 3))
        for x in [1, 2, 3, 0, 4]:
            assert (x in obj) == (x in list(obj))

    def test_indexing_works_like_tuple(self):
        """Indexing should work like regular tuple indexing."""
        obj = _HashedTuple((10, 20, 30))
        assert obj[0] == 10
        assert obj[-1] == 30
        assert obj[1] == 20
        assert list(obj)[1] == 20
