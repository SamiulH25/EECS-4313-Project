from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict

from cachetools import FIFOCache


class ReferenceFIFOCache:
    """Reference implementation of FIFO cache using plain OrderedDict."""
    def __init__(self, maxsize, getsizeof=None):
        self.maxsize = maxsize
        self.__order = OrderedDict()
        self.__data = {}
        if getsizeof is None:
            self.getsizeof = lambda x: 1
        else:
            self.getsizeof = getsizeof
    
    def __setitem__(self, key, value):
        self.__data[key] = value
        try:
            self.__order.move_to_end(key)
        except KeyError:
            self.__order[key] = None
    
    def __delitem__(self, key):
        del self.__data[key]
        del self.__order[key]
    
    def popitem(self):
        """Remove and return the (key, value) pair first inserted."""
        if not self.__order:
            raise KeyError("FIFOCache is empty")
        key = next(iter(self.__order))
        value = self.__data.pop(key)
        del self.__order[key]
        return (key, value)
    
    def __getitem__(self, key):
        return self.__data[key]
    
    def __contains__(self, key):
        return key in self.__data
    
    def __iter__(self):
        return iter(self.__data)
    
    def __len__(self):
        return len(self.__data)
    
    def get(self, key, default=None):
        return self.__data.get(key, default)
    
    def keys(self):
        return self.__data.keys()


@pytest.mark.parametrize("maxsize", [0, 1, 2, 5])
def test_fifo_popitem_empty_raises_keyerror(maxsize):
    cache = FIFOCache(maxsize=maxsize)
    with pytest.raises(KeyError, match="FIFOCache"):
        cache.popitem()


@given(st.lists(st.integers(), min_size=0, max_size=20))
def test_fifo_popitem_order_matches_reference(seq):
    ref = ReferenceFIFOCache(maxsize=100)
    impl = FIFOCache(maxsize=100)
    
    for item in seq:
        ref[item] = item * 2
        impl[item] = item * 2
    
    while len(ref) > 0:
        r_k, r_v = ref.popitem()
        i_k, i_v = impl.popitem()
        assert r_k == i_k, f"Order mismatch at {r_k}"
        assert r_v == i_v, f"Value mismatch at {r_k}"


@pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
def test_fifo_setitem_with_maxsize_zero(maxsize):
    cache = FIFOCache(maxsize=maxsize)
    if maxsize == 0:
        with pytest.raises(LookoutError) if False else True:
            pass
    # Just check that it can be created and doesn't crash on init
    assert isinstance(cache, FIFOCache)
    assert cache.maxsize == maxsize


@given(st.lists(st.integers(), min_size=1, max_size=15))
def test_fifo_setitem_len_consistency(seq):
    cache = FIFOCache(maxsize=100)
    for item in seq:
        cache[item] = item * 2
    assert len(cache) == len(set(seq))


def test_fifo_popitem_returns_correct_pair():
    cache = FIFOCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    k, v = cache.popitem()
    assert k == 'a', "First inserted should be returned first"
    assert v == 1, "Value should match key"
    
    k, v = cache.popitem()
    assert k == 'b'
    assert v == 2
    
    k, v = cache.popitem()
    assert k == 'c'
    assert v == 3


def test_fifo_update_does_not_change_fifo_order():
    cache = FIFOCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Update an existing item - should NOT move to end
    cache['a'] = 10
    
    k, v = cache.popitem()
    assert k == 'a', "Updated item should stay in original position"
    assert v == 10, "Value should be updated"


@given(st.lists(st.tuples(st.text(), st.integers()), min_size=2, max_size=10))
def test_fifo_multiple_updates_maintain_fifo_order(pairs):
    ref = ReferenceFIFOCache(maxsize=100)
    impl = FIFOCache(maxsize=100)
    
    for key, value in pairs:
        ref[key] = value
        impl[key] = value
    
    # Check order matches
    while len(ref) > 0:
        r_k, r_v = ref.popitem()
        i_k, i_v = impl.popitem()
        assert r_k == i_k, f"Order mismatch after updates: expected {r_k}, got {i_k}"


def test_fifo_delitem_removes_from_both_data_and_order():
    cache = FIFOCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    del cache['b']
    
    assert 'b' not in cache
    assert len(cache) == 2
    assert cache['a'] == 1
    assert cache['c'] == 3
    
    # After deletion, 'a' should still be evicted before 'c'
    k, v = cache.popitem()
    assert k == 'a', "After deletion, 'a' should still be evicted first"


@pytest.mark.parametrize("maxsize", [0, 1, 2, 10])
def test_fifo_contains_after_setitem_at_boundary(maxsize):
    cache = FIFOCache(maxsize=maxsize)
    if maxsize == 0:
        pytest.skip("maxsize=0 has special behavior")
    cache[1] = 1
    assert 1 in cache
    assert cache.get(1) == 1
    
    cache[2] = 2
    assert 2 in cache
    assert cache.get(2) == 2
    
    # Check all items are present
    for k in [1, 2]:
        assert k in cache, f"{k} should be in cache"


@given(st.lists(st.integers(), min_size=0, max_size=30))
def test_fifo_cross_method_len_consistency(seq):
    cache = FIFOCache(maxsize=100)
    
    for item in seq:
        cache[item] = item * 2
    
    # Use list(c) to iterate
    items_via_iter = list(cache)
    assert len(cache) == len(items_via_iter)
    
    # Also verify via get
    for item in items_via_iter:
        assert cache.get(item) is not None


def test_fifo_setitem_default_getsizeof():
    cache = FIFOCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    
    # Verify getsizeof exists and works
    assert hasattr(cache, 'getsizeof')
    assert callable(cache.getsizeof)
    size_a = cache.getsizeof(1)
    assert isinstance(size_a, int)
    assert size_a > 0


@given(st.lists(st.integers(), min_size=1, max_size=20))
def test_fifo_popitem_exhaustion_error(seq):
    cache = FIFOCache(maxsize=100)
    for item in seq:
        cache[item] = item * 2
    
    # Pop until empty
    while len(cache) > 0:
        cache.popitem()
    
    # Next popitem should raise KeyError
    with pytest.raises(KeyError, match="FIFOCache"):
        cache.popitem()


def test_fifo_popitem_value_is_popped_not_just_read():
    cache = FIFOCache(maxsize=5)
    cache['a'] = 100
    cache['b'] = 200
    
    k, v = cache.popitem()
    assert k == 'a'
    assert v == 100
    
    # After popitem, key should no longer exist
    assert 'a' not in cache
    assert cache.get('a') is None


@given(st.lists(st.tuples(st.text(), st.integers()), min_size=2, max_size=15))
def test_fifo_random_sequence_of_operations(pairs):
    ref = ReferenceFIFOCache(maxsize=100)
    impl = FIFOCache(maxsize=100)
    
    for key, value in pairs:
        ref[key] = value
        impl[key] = value
    
    # Do random operations
    for _ in range(len(pairs)):
        if len(ref) > 0:
            k = next(iter(ref))
            del ref[k]
            del impl[k]
        
        if len(ref) < 10:
            new_key = str(len(ref) + 1)
            ref[new_key] = len(ref)
            impl[new_key] = len(ref)
    
    # Final state should match
    assert len(ref) == len(impl)
    
    for k in ref:
        assert k in impl
        assert ref[k] == impl[k]
