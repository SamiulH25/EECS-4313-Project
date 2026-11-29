from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import Cache


class SimpleCache(Cache):
    """A simple cache for testing that doesn't override popitem."""
    pass


@pytest.fixture
def cache():
    return SimpleCache(maxsize=5)


def test_init_default_getsizeof():
    c = SimpleCache(maxsize=3)
    assert c.currsize == 0
    assert c.maxsize == 3
    assert c.getsizeof("anything") == 1


def test_init_custom_getsizeof():
    def my_size(x):
        return len(str(x))
    
    c = SimpleCache(maxsize=3, getsizeof=my_size)
    assert c.currsize == 0
    assert c.getsizeof is my_size
    
    # Verify custom size is used
    c["a"] = "hello"  # len("hello") = 5
    assert c.currsize == 5


def test_setitem_single_item():
    c = SimpleCache(maxsize=5)
    c["key"] = "value"
    assert c["key"] == "value"
    assert c.currsize == 1
    assert len(c) == 1


def test_setitem_update_existing():
    c = SimpleCache(maxsize=5)
    c["key"] = "first"  # size 1
    assert c.currsize == 1
    c["key"] = "second"  # size 6 (len("second"))
    assert c.currsize == 6


def test_setitem_exceeds_maxsize():
    c = SimpleCache(maxsize=5)
    try:
        c["huge"] = "this value is way too long to fit in a small cache"
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "too large" in str(e)


def test_setitem_equal_to_maxsize():
    """Test boundary: value size exactly equals maxsize"""
    c = SimpleCache(maxsize=10)
    c["exact"] = "exactly ten characters long!"  # len is 28... let's use exact count
    # Actually need size <= maxsize, so use size exactly equal
    c.clear()
    # Create value with size exactly 10
    val = "1234567890"  # length 10
    c["boundary"] = val
    assert c.currsize == 10
    assert "boundary" in c


def test_setitem_less_than_maxsize():
    """Test boundary: value size less than maxsize"""
    c = SimpleCache(maxsize=10)
    c["small"] = "hi"  # size 2
    assert c.currsize == 2


def test_setitem_multiple_items_sum():
    """Test currsize accumulates correctly"""
    c = SimpleCache(maxsize=100)
    c["a"] = "x"   # size 1
    c["b"] = "y"   # size 1
    c["c"] = "z"   # size 1
    assert c.currsize == 3
    assert len(c) == 3


def test_delitem_removes_correctly():
    c = SimpleCache(maxsize=5)
    c["key"] = "value"
    assert c.currsize == 1
    del c["key"]
    assert c.currsize == 0
    assert "key" not in c


def test_contains_agrees_with_getitem():
    """Cross-method check: contains should agree with getitem success/failure"""
    c = SimpleCache(maxsize=5)
    
    # Present key
    c["present"] = "value"
    try:
        c["present"]
        reachable = True
    except KeyError:
        reachable = False
    assert (c["present"] in c) == reachable
    
    # Absent key
    try:
        c["absent"]
        reachable = True
    except KeyError:
        reachable = False
    assert ("absent" in c) == reachable


def test_pop_missing_key_no_marker():
    """Test pop with default marker raises KeyError"""
    c = SimpleCache(maxsize=5)
    with pytest.raises(KeyError):
        c.pop("missing")


def test_pop_existing_key():
    c = SimpleCache(maxsize=5)
    c["key"] = "value"
    result = c.pop("key")
    assert result == "value"
    assert "key" not in c
    assert c.currsize == 0


def test_pop_with_default():
    c = SimpleCache(maxsize=5)
    sentinel = object()
    result = c.pop("missing", sentinel)
    assert result is sentinel
    assert "missing" not in c


def test_setdefault_present():
    c = SimpleCache(maxsize=5)
    c["existing"] = "original"
    result = c.setdefault("existing", "default")
    assert result == "original"
    assert c["existing"] == "original"


def test_setdefault_absent():
    c = SimpleCache(maxsize=5)
    result = c.setdefault("new", "default")
    assert result == "default"
    assert c["new"] == "default"
    assert c.currsize == 1


def test_repr_shows_data_and_sizes():
    c = SimpleCache(maxsize=10)
    c["a"] = 1
    c["b"] = 2
    repr_str = repr(c)
    assert "SimpleCache" in repr_str
    assert "maxsize=" in repr_str
    assert "currsize=" in repr_str
    assert "1" in repr_str or "2" in repr_str


def test_iter_and_len():
    c = SimpleCache(maxsize=5)
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3
    items = list(c)
    assert len(items) == 3
    assert set(items) == {"a", "b", "c"}
    assert len(c) == 3


def test_get_with_sentinel():
    c = SimpleCache(maxsize=5)
    sentinel = object()
    assert c.get("missing", sentinel) is sentinel
    c["present"] = "value"
    assert c.get("present", sentinel) == "value"
    assert c.get("missing") is None


# Differential tests comparing Cache against reference model
@st.composite
def random_operations(draw):
    """Generate random operations on a cache"""
    maxsize = draw(st.integers(min_value=1, max_value=10))
    cache = SimpleCache(maxsize=maxsize)
    ref = {}
    ref_size = 0
    
    keys = draw(st.lists(st.sampled_from(list("abcdefghij")), min_size=1, max_size=5))
    values = draw(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=5))
    
    ops = draw(st.lists(st.sampled_from(["set", "get", "del", "pop"]), min_size=1, max_size=10))
    
    for op in ops:
        if op == "set":
            k = draw(keys)
            v = draw(values)
            try:
                cache[k] = v
                if k in ref:
                    old_size = len(str(ref[k]))
                    new_size = len(str(v))
                    ref_size += new_size - old_size
                else:
                    ref_size += len(str(v))
                ref[k] = v
            except ValueError:
                pass  # Too large
        elif op == "get":
            k = draw(keys)
            if k in cache:
                pass  # Just read
        elif op == "del":
            k = draw(keys)
            if k in cache:
                del cache[k]
                if k in ref:
                    ref_size -= len(str(ref[k]))
                del ref[k]
        elif op == "pop":
            k = draw(keys)
            d = draw(st.booleans())
            if d:
                dval = draw(st.integers())
            else:
                dval = None
            
            if k in cache:
                val = cache.pop(k)
                if k in ref:
                    ref_size -= len(str(ref[k]))
                del ref[k]
            elif dval is None:
                raise KeyError(k)
            else:
                val = dval
    
    return cache, ref, ref_size


@settings(max_examples=50)
@given(random_operations())
def test_cache_ref_model_consistency(cache, ref, expected_size):
    """Verify cache behavior matches reference dict model"""
    assert cache.currsize == expected_size
    assert len(cache) == len(ref)
    for k in cache:
        assert k in ref
        assert cache[k] == ref[k]


def test_full_cache_eviction():
    """Test eviction when cache is full"""
    c = SimpleCache(maxsize=2)
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3  # Should evict 'a'
    assert "a" not in c
    assert "b" in c
    assert "c" in c
    assert c.currsize == 2


def test_boundary_eviction_exact_capacity():
    """Test eviction at exact capacity boundary"""
    c = SimpleCache(maxsize=3)
    c["a"] = 1
    c["b"] = 1
    c["c"] = 1
    assert c.currsize == 3
    c["d"] = 1  # Should evict one item
    assert c.currsize == 3
    assert len(c) == 3
