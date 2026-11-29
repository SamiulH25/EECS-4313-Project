from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st

from cachetools import FIFOCache


def reference_fifo(maxsize):
    """Reference FIFO cache using OrderedDict."""
    class RefFIFO:
        def __init__(self, maxsize):
            self.maxsize = maxsize
            self._data = collections.OrderedDict()
        
        def __setitem__(self, key, value):
            if key in self._data:
                self._data.move_to_end(key)
            else:
                if len(self._data) >= self.maxsize:
                    self._data.popitem(last=False)
                self._data[key] = value
        
        def __getitem__(self, key):
            self._data.move_to_end(key)
            return self._data[key]
        
        def __delitem__(self, key):
            del self._data[key]
        
        def popitem(self):
            if not self._data:
                raise KeyError("RefFIFO is empty")
            return self._data.popitem(last=False)
        
        def __contains__(self, key):
            return key in self._data
        
        def __iter__(self):
            return iter(self._data)
        
        def __len__(self):
            return len(self._data)
    
    return RefFIFO(maxsize)


class TestFIFOCacheInit:
    def test_init_default_maxsize(self):
        cache = FIFOCache(16)
        assert cache.maxsize == 16
    
    def test_init_explicit_maxsize(self):
        cache = FIFOCache(maxsize=5)
        assert cache.maxsize == 5
    
    def test_init_getsizeof_none(self):
        cache = FIFOCache(maxsize=3, getsizeof=None)
        assert cache.getsizeof is None
    
    def test_init_getsizeof_callable(self):
        def custom_size(v):
            return len(str(v))
        cache = FIFOCache(maxsize=3, getsizeof=custom_size)
        assert cache.getsizeof is custom_size


class TestFIFOCacheSetItem:
    def test_set_single_item(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        assert cache['a'] == 1
        assert len(cache) == 1
    
    def test_set_same_key_updates_value(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['a'] = 2
        assert cache['a'] == 2
        assert len(cache) == 1
    
    def test_set_exceeds_maxsize_evicts_oldest(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert 'a' not in cache
        assert cache['b'] == 2
        assert cache['c'] == 3
        assert len(cache) == 2
    
    def test_set_at_exact_boundary(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        assert len(cache) == 2
        cache['c'] = 3
        assert len(cache) == 2
    
    def test_set_with_custom_getsizeof(self):
        cache = FIFOCache(maxsize=2, getsizeof=lambda v: len(str(v)))
        cache['a'] = 12345
        cache['b'] = 67890
        cache['c'] = 11111
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache


class TestFIFOCacheDelItem:
    def test_del_existing_key(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        del cache['a']
        assert 'a' not in cache
        assert 'b' in cache
    
    def test_del_nonexistent_key_raises(self):
        cache = FIFOCache(maxsize=2)
        with pytest.raises(KeyError):
            del cache['a']
    
    def test_del_last_item_leaves_empty(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        del cache['a']
        assert len(cache) == 0
        assert list(cache) == []


class TestFIFOCachePopItem:
    def test_popitem_returns_first_inserted(self):
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1
    
    def test_popitem_from_two_items(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1
        assert len(cache) == 1
        assert list(cache.keys()) == ['b']
    
    def test_popitem_from_one_item(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1
        assert len(cache) == 0
    
    def test_popitem_empty_cache_raises(self):
        cache = FIFOCache(maxsize=2)
        with pytest.raises(KeyError, match="FIFOCache is empty"):
            cache.popitem()
    
    def test_popitem_removes_from_cache(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache.popitem()
        assert 'a' not in cache
        assert 'b' in cache


class TestFIFOCacheFullOperations:
    def test_add_remove_add_sequence(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert 'a' not in cache
        cache['d'] = 4
        assert 'b' not in cache
        assert 'c' in cache
        assert 'd' in cache
    
    def test_access_does_not_change_fifo_order(self):
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access b - should NOT change order (FIFO doesn't update on access)
        _ = cache['b']
        cache['d'] = 4
        assert 'a' not in cache
        assert 'b' in cache
    
    def test_len_and_contains_consistency(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        assert len(cache) == 2
        assert 'a' in cache
        assert 'b' in cache
        assert 'c' not in cache
        del cache['a']
        assert len(cache) == 1
        assert 'a' not in cache


class TestFIFOCacheCrossMethodConsistency:
    def test_iter_len_consistency(self):
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == len(list(cache))
    
    def test_contains_agrees_with_getitem_at_boundary(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        # Both should be accessible
        try:
            cache['a']
            try:
                cache['b']
            except KeyError:
                pytest.fail("'b' should be accessible")
        except KeyError:
            pytest.fail("'a' should be accessible")
    
    def test_get_with_default_respects_missing(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        sentinel = object()
        assert cache.get('a', sentinel) == 1
        assert cache.get('b', sentinel) is sentinel
    
    def test_pop_respects_missing(self):
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        sentinel = object()
        assert cache.pop('a') == 1
        assert cache.pop('b', sentinel) is sentinel


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_fifo_random_ops_int_values(data):
    ref = reference_fifo(5)
    fifo = FIFOCache(maxsize=5)
    
    for item in data:
        ref[item] = item
        fifo[item] = item
    
    for i in range(len(ref)):
        k = list(ref)[i]
        if k not in ref:
            continue
        assert ref[k] == fifo[k], f"Key {k} mismatch after insertion"
    
    for k in list(ref):
        assert k in fifo, f"Key {k} missing from FIFO cache"
        assert ref[k] == fifo[k], f"Value mismatch for key {k}"


@given(st.lists(st.text(), min_size=0, max_size=15))
def test_fifo_random_ops_strings(data):
    ref = reference_fifo(3)
    fifo = FIFOCache(maxsize=3)
    
    for s in data:
        ref[s] = s
        fifo[s] = s
    
    for k in list(ref):
        if k in ref:
            assert k in fifo, f"Key {k!r} missing from FIFO cache"
            assert ref[k] == fifo[k], f"Value mismatch for key {k!r}"


@pytest.mark.parametrize("maxsize", [1, 2, 5, 10, 100])
def test_fifo_various_sizes(maxsize):
    cache = FIFOCache(maxsize=maxsize)
    items = list(range(100))
    
    for i in items:
        cache[i] = i * 2
    
    assert len(cache) == maxsize
    
    # Check that oldest items are evicted
    expected_in_cache = set(items[-maxsize:])
    actual_keys = set(cache.keys())
    assert expected_in_cache == actual_keys, f"Expected {expected_in_cache}, got {actual_keys}"
    
    # Verify values
    for k in actual_keys:
        assert cache[k] == k * 2