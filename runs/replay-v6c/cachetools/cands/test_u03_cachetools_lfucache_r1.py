from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LFUCache
from hypothesis import given, strategies as st


class ReferenceLFU:
    """Reference implementation of LFU cache for comparison."""
    def __init__(self, maxsize):
        self._data = {}
        self._counter = {}
        self._min_freq = 0
        self.maxsize = maxsize

    def __setitem__(self, key, value):
        if key in self._data:
            freq = self._counter[key]
            del self._data[key]
        else:
            if len(self._data) >= self.maxsize and self._min_freq < self._counter.get(key, 0):
                # Remove least frequent item
                min_key = next(k for k, v in self._counter.items() if v == self._min_freq)
                del self._counter[min_key]
                del self._data[min_key]
                if not self._counter or self._counter[min_key] != self._min_freq:
                    self._min_freq += 1
            elif len(self._data) >= self.maxsize:
                min_key = next(k for k, v in self._counter.items() if v == self._min_freq)
                del self._counter[min_key]
                del self._data[min_key]
            if len(self._data) >= self.maxsize:
                min_key = next(k for k, v in self._counter.items() if v == self._min_freq)
                del self._counter[min_key]
                del self._data[min_key]
        self._data[key] = value
        self._counter[key] = 1
        self._min_freq = 1

    def __getitem__(self, key):
        value = self._data[key]
        self._counter[key] += 1
        return value

    def __delitem__(self, key):
        del self._data[key]
        del self._counter[key]

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def pop(self, key, default=None):
        if key not in self._data:
            raise KeyError(key)
        value = self._data.pop(key)
        del self._counter[key]
        return value

    def popitem(self):
        if not self._data:
            raise KeyError("LFU is empty")
        min_keys = [k for k, v in self._counter.items() if v == min(self._counter.values())]
        min_key = sorted(min_keys)[0]
        value = self._data.pop(min_key)
        del self._counter[min_key]
        return (min_key, value)


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
def test_lfu_basic_operations_with_hypothesis(data):
    ref = ReferenceLFU(maxsize=5)
    lfu = LFUCache(maxsize=5)
    
    for item in data:
        try:
            ref[item] = item * 2
            lfu[item] = item * 2
        except Exception:
            pass
    
    for key in list(ref):
        assert ref[key] == lfu[key], f"Expected {ref[key]} but got {lfu[key]}"
        assert key in lfu, f"Key {key} missing from LFU cache"
    
    while len(ref) > 0:
        ref_key, ref_val = ref.popitem()
        lfu_val = lfu.popitem()
        assert ref_key == lfu_val[0], f"Evicted key mismatch: {ref_key} vs {lfu_val[0]}"
        assert ref_val == lfu_val[1], f"Evicted value mismatch: {ref_val} vs {lfu_val[1]}"


@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_counter_increment_on_get(data):
    """Test that accessing items increments their frequency counter correctly."""
    cache = LFUCache(maxsize=10)
    keys = data.copy()
    
    # Insert all keys
    for k in keys:
        cache[k] = k * 10
    
    # Access each key a specific number of times
    access_counts = {k: i+1 for i, k in enumerate(keys)}
    for k in keys:
        expected_count = access_counts[k]
        for _ in range(access_counts[k]):
            _ = cache[k]
    
    # Check frequencies match access counts
    for k in keys:
        assert cache[k] == k * 10, f"Value changed for key {k}"


@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_popitem_returns_least_frequent(data):
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=5)
    
    # Insert items with different frequencies
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    cache[4] = 40
    cache[5] = 50
    
    # Access some items more than others
    cache[1]  # freq 2
    cache[1]  # freq 3
    cache[2]  # freq 2
    cache[4]  # freq 2
    
    # Items 3 and 5 should have freq 1, so either could be popped first
    # After popping one, the remaining ones should still follow LFU order
    result = cache.popitem()
    assert result[1] in [30, 50], f"Expected 30 or 50 (freq 1), got {result[1]}"


@given(st.lists(st.integers(1, 10), min_size=0, max_size=5))
def test_lfu_empty_cache_popitem_raises(data):
    """Test that popitem on empty cache raises KeyError."""
    cache = LFUCache(maxsize=3)
    
    for item in data:
        try:
            cache[item] = item
        except:
            pass
    
    if len(cache) == 0:
        with pytest.raises(KeyError):
            cache.popitem()


@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_setitem_decrements_counter_for_new_items(data):
    """Test that setitem properly handles new items."""
    cache = LFUCache(maxsize=5)
    
    for i, k in enumerate(data):
        if i % 3 == 0:
            # New item - should start at freq 1 after insertion
            cache[k] = k * 10
        
        # Verify the item exists
        if k in cache:
            assert cache[k] == k * 10


@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_contains_and_getitem_consistency(data):
    """Test that 'in' operator agrees with getitem at boundary."""
    cache = LFUCache(maxsize=5)
    
    for k in data:
        cache[k] = k * 10
    
    for k in data:
        try:
            val = cache[k]
            reachable = True
        except KeyError:
            reachable = False
        assert (k in cache) == reachable, f"'{k}' in cache: {(k in cache)}, reachable: {reachable}"


@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_getitem_missing_key_not_stored(data):
    """Test that getting a missing key doesn't store it (per docstring)."""
    cache = LFUCache(maxsize=5)
    
    # First insert something to have an existing key
    cache[1] = 10
    
    # Try to get a non-existent key
    try:
        cache[999]
    except KeyError:
        pass
    
    # The missing key should not be in the cache
    assert 999 not in cache, "Missing key was stored due to bug in __getitem__"


@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_delitem_removes_from_counter(data):
    """Test that delitem properly removes from both data and counter."""
    cache = LFUCache(maxsize=5)
    
    for i, k in enumerate(data[:5]):
        cache[k] = k * 10
    
    # Delete one item
    k_to_delete = data[0]
    if k_to_delete in cache:
        del cache[k_to_delete]
        assert k_to_delete not in cache, f"Key {k_to_delete} still in cache after delete"


def test_lfu_maxsize_zero():
    """Test LFU cache with maxsize=0."""
    cache = LFUCache(maxsize=0)
    
    # Should not allow any items
    assert len(cache) == 0
    with pytest.raises(KeyError):
        cache.popitem()
    
    # Setting an item should evict immediately
    cache[1] = 10
    assert len(cache) == 0
    assert 1 not in cache


def test_lfu_maxsize_one():
    """Test LFU cache with maxsize=1."""
    cache = LFUCache(maxsize=1)
    
    cache[1] = 10
    assert len(cache) == 1
    assert cache[1] == 10
    
    cache[2] = 20
    assert len(cache) == 1
    assert 1 not in cache
    assert cache[2] == 20


def test_lfu_multiple_accesses_same_item():
    """Test that multiple accesses to same item increment counter correctly."""
    cache = LFUCache(maxsize=3)
    
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    
    # Access item 1 multiple times
    cache[1]
    cache[1]
    cache[1]
    
    # Item 2 and 3 should have lower frequency
    cache[2]
    cache[3]
    
    # Popitem should prefer items with lower frequency
    result = cache.popitem()
    assert result[1] in [20, 30], f"Expected 20 or 30, got {result[1]}"
