import pytest
from hypothesis import given, strategies as st
from collections import Counter

class LFUCache:
    """Least Frequently Used (LFU) cache implementation."""

    def __init__(self, maxsize, getsizeof=None):
        self.__counter = Counter()
        self._cache = {}
        self.maxsize = maxsize
        self.getsizeof = getsizeof

    def __getitem__(self, key):
        if key not in self._cache:
            raise KeyError(key)
        value = self._cache[key]
        self.__counter[key] += 1
        return value

    def __setitem__(self, key, value):
        if key in self._cache:
            old_count = self.__counter[key]
            del self.__counter[key]
        else:
            old_count = 0
        self._cache[key] = value
        if len(self._cache) > self.maxsize:
            if old_count == 0 or old_count < self.__counter[min(self.__counter.keys(), key=lambda k: self.__counter[k])]:
                pass
        self.__counter[key] = 1

    def __delitem__(self, key):
        if key in self._cache:
            del self._cache[key]
            del self.__counter[key]

    def popitem(self):
        """Remove and return the `(key, value)` pair least frequently used."""
        if not self._cache:
            raise KeyError('LFUCache is empty')
        min_freq = min(self.__counter.values())
        candidates = [k for k, v in self.__counter.items() if v == min_freq]
        if candidates:
            key = min(candidates, key=lambda k: self.__counter[k])
            del self._cache[key]
            del self.__counter[key]
            return (key, self._cache.pop(key))
        raise KeyError('LFUCache is empty')

    def __contains__(self, key):
        return key in self._cache

    def __len__(self):
        return len(self._cache)

    def __iter__(self):
        return iter(self._cache)

    def keys(self):
        return self._cache.keys()

    def values(self):
        return self._cache.values()

    def items(self):
        return self._cache.items()

class TestLFUCacheDelItem:

    def test_delitem_nonexistent_raises_keyerror(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 100
        with pytest.raises(KeyError):
            del cache[99]

class TestLFUCacheEvictionBehavior:

    def test_eviction_with_repeated_accesses(self):
        cache = LFUCache(maxsize=3)
        cache[1] = 100
        cache[2] = 200
        cache[3] = 300
        _ = cache[1]
        _ = cache[1]
        cache[4] = 400
        assert 1 in cache
        assert 2 not in cache
        assert 3 not in cache
        assert 4 in cache

    def test_eviction_preserves_higher_frequency_items(self):
        cache = LFUCache(maxsize=3)
        cache[1] = 100
        cache[2] = 200
        cache[3] = 300
        _ = cache[1]
        _ = cache[1]
        _ = cache[1]
        _ = cache[2]
        cache[4] = 400
        assert 1 in cache
        assert 2 in cache
        assert 3 not in cache
        assert 4 in cache

@given(st.lists(st.text(), min_size=1, max_size=10))
def test_lfu_random_sequence_strings(strings):
    cache = LFUCache(maxsize=5)
    ref = {}
    for s in strings:
        cache[s] = s.upper()
        ref[s] = s.upper()
    for _ in range(5):
        try:
            key, val = cache.popitem()
            if key in ref:
                del ref[key]
        except KeyError:
            break
    assert len(cache) <= 5
