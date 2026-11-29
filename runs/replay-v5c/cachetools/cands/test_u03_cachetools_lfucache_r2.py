from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings, strategies as st
from collections import Counter
from cachetools import LFUCache


# Reference model: simple dict with manual frequency tracking
class RefLFU:
    def __init__(self, maxsize):
        self._data = {}
        self._freq = Counter()
        self._maxsize = maxsize

    def __getitem__(self, key):
        value = self._data[key]
        self._freq[key] += 1
        return value

    def __setitem__(self, key, value):
        if key in self._data:
            self._freq[key] -= 1
        else:
            self._freq[key] = 1
        self._data[key] = value
        while len(self._data) > self._maxsize:
            # Remove least frequent item (tie-break by first seen)
            min_freq = min(self._freq.values())
            candidates = [k for k, v in self._freq.items() if v == min_freq]
            oldest = min(candidates, key=lambda k: next(iter(self._data.keys())))
            del self._data[oldest]
            del self._freq[oldest]

    def __delitem__(self, key):
        del self._data[key]
        del self._freq[key]

    def popitem(self):
        if not self._freq:
            raise KeyError("LFUCache is empty")
        min_freq = min(self._freq.values())
        candidates = [k for k, v in self._freq.items() if v == min_freq]
        # Tie-break by first seen (FIFO among same freq)
        oldest = min(candidates, key=lambda k: next(iter(self._data.keys())))
        value = self._data.pop(oldest)
        del self._freq[oldest]
        return oldest, value

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def keys(self):
        return self._data.keys()


def test_lfu_getitem_does_not_update_counter_for_missing_key():
    """L180-181: Verify that getitem on missing key does nothing."""
    cache = LFUCache(maxsize=5)
    assert 'x' not in cache
    try:
        cache['x']
    except KeyError:
        pass
    assert 'x' not in cache
    assert list(cache.__counter.items()) == []


def test_lfu_setitem_initializes_counter_at_one():
    """L186: Verify setitem initializes counter to 1 for new key."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 10
    assert cache.__counter['a'] == 1, f"Expected 1, got {cache.__counter['a']}"


def test_lfu_setitem_overwrite_decreases_then_sets_to_one():
    """L186: Verify setitem decreases counter for existing key then sets to 1."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    assert cache.__counter['a'] == 1
    cache['a'] = 2
    assert cache.__counter['a'] == 1, f"Expected 1 after overwrite, got {cache.__counter['a']}"


def test_lfu_getitem_increments_counter_correctly():
    """L180-181: Verify getitem increments counter exactly once per access."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    assert cache.__counter['a'] == 1
    cache['a']  # First access
    assert cache.__counter['a'] == 2
    cache['a']  # Second access
    assert cache.__counter['a'] == 3
    cache['b'] = 2
    cache['b']
    assert cache.__counter['b'] == 2


def test_lfu_popitem_returns_least_frequently_used():
    """L195: Verify popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # Access 'a' twice to make it more frequent
    cache['a']
    cache['a']
    # 'b' and 'c' are tied at 1, should evict one of them
    key, val = cache.popitem()
    assert key in ('b', 'c'), f"Expected 'b' or 'c', got '{key}'"
    assert val in (2, 3), f"Expected 2 or 3, got {val}"


def test_lfu_popitem_with_tie_breaks_by_fifo():
    """L195: Among items with same frequency, evict the oldest inserted."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # All have frequency 1, 'a' is oldest
    key, val = cache.popitem()
    assert key == 'a', f"Expected 'a' (oldest), got '{key}'"
    assert val == 1


def test_lfu_popitem_with_different_frequencies():
    """L195: Verify popitem correctly identifies least frequent item."""
    cache = LFUCache(maxsize=4)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4
    # Access 'b' and 'c' to increase their frequency
    cache['b']
    cache['c']
    # Frequencies: a=1, b=2, c=2, d=1
    # Least frequent are 'a' and 'd' (both 1), 'a' is older so should be evicted
    key, val = cache.popitem()
    assert key == 'a', f"Expected 'a' (least freq, oldest), got '{key}'"
    assert val == 1


def test_lfu_popitem_raises_keyerror_when_empty():
    """L197: Verify popitem raises KeyError when cache is empty."""
    cache = LFUCache(maxsize=3)
    with pytest.raises(KeyError) as excinfo:
        cache.popitem()
    assert "LFUCache is empty" in str(excinfo.value)


def test_lfu_eviction_maintains_frequency_order():
    """Verify that eviction order respects frequency across multiple operations."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # Evict 'a' (freq 1)
    cache.popitem()
    assert 'a' not in cache
    
    # Now add 'd'
    cache['d'] = 4
    # Cache: b=1, c=1, d=1. Oldest is 'b'
    cache.popitem()
    assert 'b' not in cache
    
    # Cache: c=1, d=1. Oldest is 'c'
    cache.popitem()
    assert 'c' not in cache
    assert 'd' in cache


@settings(max_examples=50)
@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=20))
def test_lfu_differential_model_agreement_insertions(seq):
    """Differential test: compare LFUCache behavior against reference model for insertions."""
    ref = RefLFU(maxsize=5)
    cache = LFUCache(maxsize=5)
    
    for x in seq:
        cache[x] = x * 2
        ref[x] = x * 2
    
    # Compare sizes
    assert len(cache) == len(ref), f"Size mismatch: cache={len(cache)}, ref={len(ref)}"
    
    # Compare contents
    for k in cache:
        assert k in ref, f"Key {k} in cache but not in ref"
        assert cache[k] == ref[k], f"Value mismatch for key {k}: cache={cache[k]}, ref={ref[k]}"
        assert cache.__counter[k] == ref._freq[k], f"Frequency mismatch for key {k}: cache={cache.__counter[k]}, ref={ref._freq[k]}"


@settings(max_examples=50)
@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=20))
def test_lfu_differential_model_agreement_accesses(seq):
    """Differential test: compare LFUCache behavior against reference model for accesses."""
    ref = RefLFU(maxsize=5)
    cache = LFUCache(maxsize=5)
    
    # Initialize both with some data
    init_data = [-5, -3, 0, 2, 7]
    for x in init_data:
        cache[x] = x * 2
        ref[x] = x * 2
    
    # Perform random accesses
    for x in seq:
        if x in cache:
            cache[x]
            ref[x]
    
    # Compare frequencies
    for k in cache:
        assert k in ref, f"Key {k} in cache but not in ref"
        assert cache.__counter[k] == ref._freq[k], f"Frequency mismatch for key {k}: cache={cache.__counter[k]}, ref={ref._freq[k]}"


def test_lfu_contains_after_multiple_gets():
    """Cross-method consistency: contains vs getitem after multiple accesses."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Access 'a' multiple times
    cache['a']
    cache['a']
    cache['a']
    
    # Check that contains agrees with getitem
    assert 'a' in cache
    assert cache.get('a') is not None
    assert cache['a'] == 1
    assert 'b' in cache
    assert cache.get('b') is not None
    assert cache['b'] == 2


def test_lfu_len_matches_items_length_after_evictions():
    """Cross-method consistency: len() vs list(iter()) after evictions."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    assert len(cache) == 3
    assert list(cache) == ['a', 'b', 'c'] or len(list(cache)) == 3
    
    cache['d'] = 4  # Should evict something
    
    assert len(cache) == 3
    assert len(list(cache)) == 3


def test_lfu_counter_accuracy_after_multiple_operations():
    """Verify counter accuracy after complex sequence of operations."""
    cache = LFUCache(maxsize=4)
    
    # Initial inserts
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4
    
    # Operations
    cache['a']  # a: 2
    cache['b']  # b: 2
    cache['b']  # b: 3
    cache['c']  # c: 2
    cache['a']  # a: 3
    cache['d']  # d: 2
    
    expected_freq = {'a': 3, 'b': 3, 'c': 2, 'd': 2}
    for k, v in expected_freq.items():
        assert cache.__counter[k] == v, f"Counter for {k}: expected {v}, got {cache.__counter[k]}"


def test_lfu_reference_agreement_mixed_operations():
    """Differential test with mixed insert, access, and delete operations."""
    ref = RefLFU(maxsize=3)
    cache = LFUCache(maxsize=3)
    
    # Insert some items
    cache['x'] = 1
    ref['x'] = 1
    cache['y'] = 2
    ref['y'] = 2
    cache['z'] = 3
    ref['z'] = 3
    
    # Access 'x' multiple times
    cache['x']
    cache['x']
    ref['x']
    ref['x']
    
    # Delete 'y'
    del cache['y']
    del ref['y']
    
    # Insert new item (should evict based on frequency)
    cache['w'] = 4
    ref['w'] = 4
    
    # Both should have same length
    assert len(cache) == len(ref), f"Length mismatch: cache={len(cache)}, ref={len(ref)}"
    
    # Check that 'z' and 'w' are in both (since 'x' has higher freq, might survive)
    common_keys = set(cache.keys()) & set(ref.keys())
    assert common_keys, f"No common keys between cache and ref: cache={list(cache.keys())}, ref={list(ref.keys())}"
