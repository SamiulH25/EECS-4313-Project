import pytest
from collections import OrderedDict
from cachetools import FIFOCache

class TestFIFOCacheInit:

    def test_init_default_getsizeof(self):
        cache = FIFOCache(maxsize=5)
        assert cache.getsizeof is None

class TestFIFOCacheSetItem:

    def test_setitem_update_existing(self):
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['a'] = 2
        assert cache['a'] == 2
        cache['b'] = 3
        cache['c'] = 4
        assert 'b' not in cache
        assert 'a' in cache

class TestFIFOCachePopItem:

    def test_popitem_removes_item(self):
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache.popitem()
        assert 'a' not in cache
        assert len(cache) == 2

    def test_popitem_updates_order(self):
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache.popitem()
        cache['d'] = 4
        cache.popitem()
        assert 'c' not in cache
        assert 'd' in cache
try:
    import hypothesis
except ImportError:
    pass
else:

    @hypothesis.given(hypothesis.strategies.lists(hypothesis.strategies.text(), max_size=10))
    def test_fifo_random_operations(seq):
        """Random sequence of setitem operations should maintain FIFO order."""
        cache = FIFOCache(maxsize=5)
        ref = OrderedDict()
        for key in seq:
            try:
                cache[key] = len(key)
                ref[key] = len(key)
                if len(cache) > 5:
                    cache.popitem()
            except KeyError:
                pass
        assert set(cache.keys()) == set(ref.keys())
        for k in cache:
            assert cache[k] == ref[k]
        while cache:
            ck, cv = cache.popitem()
            rk, rv = next(iter(ref.items()))
            assert ck == rk
            assert cv == rv
            ref.popitem()
