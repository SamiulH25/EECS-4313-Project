from cachetools import *  # noqa: F401,F403
import pickle
from cachetools.keys import _HashedTuple


def test_hashvalue_initially_none():
    """Test that __hashvalue starts as None."""
    ht = _HashedTuple((1, 2))
    assert ht._HashedTuple__hashvalue is None


def test_hashvalue_cached_after_first_access():
    """Test that hash value is cached after first hash call."""
    ht = _HashedTuple((1, 2))
    _ = ht.__hash__()  # Force computation
    assert ht._HashedTuple__hashvalue is not None


def test_hash_computed_once_and_cached():
    """Test that hash is computed only once and reused."""
    ht = _HashedTuple((1, 2))
    h1 = ht.__hash__()
    h2 = ht.__hash__()
    assert h1 == h2


def test_add_returns_HashedTuple():
    """Test that add returns a _HashedTuple instance."""
    ht = _HashedTuple((1, 2))
    result = ht + (3,)
    assert isinstance(result, _HashedTuple)


def test_add_preserves_hash():
    """Test that adding preserves the original tuple's hash for comparison."""
    ht = _HashedTuple((1, 2))
    h_original = ht.__hash__()
    added = ht + (3,)
    h_added = added.__hash__()
    # The hash should be different since the tuple content changed
    assert h_added != h_original


def test_radd_returns_HashedTuple():
    """Test that radd returns a _HashedTuple instance."""
    ht = _HashedTuple((1, 2))
    result = (3,) + ht
    assert isinstance(result, _HashedTuple)


def test_radd_preserves_hash():
    """Test that radd preserves the correct hash."""
    ht = _HashedTuple((1, 2))
    h_original = ht.__hash__()
    added = (3,) + ht
    h_added = added.__hash__()
    assert h_added != h_original


def test_getstate_empty_dict():
    """Test that getstate returns an empty dict."""
    ht = _HashedTuple((1, 2))
    state = ht.__getstate__()
    assert state == {}


def test_pickle_roundtrip_with_hash():
    """Test that pickling and unpickling preserves hash."""
    ht = _HashedTuple((1, 2))
    h_before = ht.__hash__()
    pickled = pickle.dumps(ht)
    ht_unpickled = pickle.loads(pickled)
    h_after = ht_unpickled.__hash__()
    assert h_after == h_before


def test_hash_consistency_with_tuple_equality():
    """Test that _HashedTuple with same content has same hash as tuple."""
    ht = _HashedTuple((1, 2, 3))
    t = (1, 2, 3)
    assert ht.__hash__() == hash(t)


def test_add_chaining_multiple_elements():
    """Test that multiple additions work correctly."""
    ht1 = _HashedTuple((1,))
    ht2 = _HashedTuple((2,))
    ht3 = _HashedTuple((3,))
    result = ht1 + ht2 + ht3
    assert len(result) == 3
    assert list(result) == [1, 2, 3]


def test_radd_chaining_multiple_elements():
    """Test that multiple radds work correctly."""
    ht1 = _HashedTuple((1,))
    ht2 = _HashedTuple((2,))
    ht3 = _HashedTuple((3,))
    result = ht3 + ht2 + ht1
    assert len(result) == 3
    assert list(result) == [3, 2, 1]


def test_add_empty_tuple():
    """Test adding empty tuple to _HashedTuple."""
    ht = _HashedTuple((1, 2))
    result = ht + ()
    assert len(result) == 2
    assert list(result) == [1, 2]


def test_radd_empty_tuple():
    """Test adding empty tuple via radd to _HashedTuple."""
    ht = _HashedTuple((1, 2))
    result = () + ht
    assert len(result) == 2
    assert list(result) == [1, 2]


def test_hash_with_nested_tuples():
    """Test hashing works with nested tuples."""
    ht = _HashedTuple(((1, 2), (3, 4)))
    h = ht.__hash__()
    t = ((1, 2), (3, 4))
    assert h == hash(t)
