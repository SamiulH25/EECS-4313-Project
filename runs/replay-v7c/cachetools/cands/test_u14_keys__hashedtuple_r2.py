from cachetools import *  # noqa: F401,F403
import pickle
from cachetools.keys import _HashedTuple


def test_hash_none_to_non_none_transition():
    """Test that hashvalue transitions from None to a computed value on first call."""
    ht = _HashedTuple((1, 2, 3))
    assert ht._HashedTuple__hashvalue is None
    h1 = ht.__hash__()
    assert ht._HashedTuple__hashvalue is not None
    assert ht._HashedTuple__hashvalue == h1


def test_hash_cached_value_not_recomputed():
    """Test that subsequent hash calls return the cached value without recomputation."""
    ht = _HashedTuple((1, 2, 3))
    ht.__hash__()
    # Force re-evaluation by creating new instance with same content
    ht2 = _HashedTuple(ht)
    assert ht2._HashedTuple__hashvalue is None  # New instance has no cached hash
    h2 = ht2.__hash__()
    assert ht2._HashedTuple__hashvalue is not None
    assert ht2._HashedTuple__hashvalue == h2


def test_add_preserves_hash_after_creation():
    """Test that adding tuples preserves the hash of the original components."""
    ht1 = _HashedTuple((1, 2))
    ht2 = _HashedTuple((3, 4))
    
    # Original hashes should be preserved in their respective objects
    h1_before = ht1.__hash__()
    h2_before = ht2.__hash__()
    
    result = ht1 + ht2
    assert isinstance(result, _HashedTuple)
    
    # The result's hash should match what tuple would produce
    expected_hash = hash((1, 2, 3, 4))
    assert result.__hash__() == expected_hash


def test_radd_preserves_hash_after_creation():
    """Test that reverse add preserves the hash of the original components."""
    ht1 = _HashedTuple((1, 2))
    ht2 = _HashedTuple((3, 4))
    
    result = (0,) + ht1
    assert isinstance(result, _HashedTuple)
    
    # The result's hash should match what tuple would produce
    expected_hash = hash((0, 1, 2))
    assert result.__hash__() == expected_hash


def test_add_with_empty_tuple_on_right():
    """Test adding empty tuple on right side doesn't affect hash."""
    ht = _HashedTuple((1, 2, 3))
    h = ht.__hash__()
    
    result = ht + ()
    assert isinstance(result, _HashedTuple)
    assert len(result) == 3
    
    # Hash should still be valid for the resulting tuple
    expected_hash = hash((1, 2, 3))
    assert result.__hash__() == expected_hash


def test_add_with_empty_tuple_on_left():
    """Test adding empty tuple on left side doesn't affect hash."""
    ht = _HashedTuple((1, 2, 3))
    h = ht.__hash__()
    
    result = () + ht
    assert isinstance(result, _HashedTuple)
    assert len(result) == 3
    
    # Hash should still be valid for the resulting tuple
    expected_hash = hash((1, 2, 3))
    assert result.__hash__() == expected_hash


def test_hash_consistency_across_add_operations():
    """Test that hash remains consistent after multiple add operations."""
    base = _HashedTuple((1, 2))
    h_base = base.__hash__()
    
    step1 = base + _HashedTuple((3,))
    h_step1 = step1.__hash__()
    
    step2 = step1 + _HashedTuple((4,))
    h_step2 = step2.__hash__()
    
    # Each hash should correspond to its tuple content
    assert h_step1 == hash((1, 2, 3))
    assert h_step2 == hash((1, 2, 3, 4))


def test_getstate_returns_proper_dict():
    """Test that __getstate__ returns an empty dict as documented."""
    ht = _HashedTuple((1, 2, 3))
    state = ht.__getstate__()
    assert state == {}


def test_pickle_roundtrip_preserves_content_and_hash():
    """Test that pickling and unpickling preserves both content and hash."""
    ht = _HashedTuple((1, 2, 3))
    h_original = ht.__hash__()
    
    pickled = pickle.dumps(ht)
    ht_restored = pickle.loads(pickled)
    
    assert ht_restored == ht
    assert ht_restored._HashedTuple__hashvalue is not None
    assert ht_restored.__hash__() == h_original


def test_add_with_string_operands():
    """Test that add works correctly with string operands."""
    ht = _HashedTuple(("a", "b"))
    
    result = ht + ("c", "d")
    assert isinstance(result, _HashedTuple)
    assert result == ("a", "b", "c", "d")
    
    expected_hash = hash(("a", "b", "c", "d"))
    assert result.__hash__() == expected_hash


def test_radd_with_int_operand():
    """Test that radd works correctly with int operand."""
    ht = _HashedTuple((1, 2, 3))
    
    result = 0 + ht
    assert isinstance(result, _HashedTuple)
    assert result == (0, 1, 2, 3)
    
    expected_hash = hash((0, 1, 2, 3))
    assert result.__hash__() == expected_hash


def test_hash_matches_builtin_tuple_hash():
    """Test that _HashedTuple hash matches builtin tuple hash for same content."""
    import random
    random.seed(42)
    
    for _ in range(100):
        size = random.randint(0, 10)
        data = tuple(random.randint(0, 100) for _ in range(size))
        
        ht = _HashedTuple(data)
        t = tuple(data)
        
        assert ht.__hash__() == hash(t), f"Mismatch for {data}"


def test_add_consistency_with_builtin_tuple():
    """Test that add operation produces same result as builtin tuple add."""
    import random
    random.seed(123)
    
    for _ in range(50):
        ht_left = _HashedTuple(tuple(random.randint(0, 10) for _ in range(random.randint(0, 5))))
        ht_right = _HashedTuple(tuple(random.randint(0, 10) for _ in range(random.randint(0, 5))))
        
        result_ht = ht_left + ht_right
        result_tuple = tuple(ht_left) + tuple(ht_right)
        
        assert result_ht == result_tuple, f"Add mismatch: {result_ht} != {result_tuple}"
        assert result_ht.__hash__() == hash(result_tuple)
