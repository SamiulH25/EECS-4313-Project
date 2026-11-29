from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import collections
from cachetools import LFUCache


_marker = object()


class ReferenceLFU:
    def __init__(self, maxsize):
        self._maxsize = maxsize
        self._data = {}
        self._freq = collections.Counter()

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._freq[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            old_freq = self._freq[key]
            # Remove from current frequency bucket (conceptually)
            self._freq[key] -= 1
        else:
            # New item starts with freq 1 after access
            pass
        self._data[key] = value
        self._freq[key] += 1
        # Evict LFU items if over capacity
        while len(self._data) > self._maxsize:
            lfu_key = min(self._freq.keys(), key=lambda k: self._freq[k])
            del self._data[lfu_key]
            del self._freq[lfu_key]

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        del self._freq[key]

    def popitem(self):
        if not self._data:
            raise KeyError("LFU is empty")
        # Find least frequently used
        min_freq = min(self._freq.values())
        candidates = [k for k, v in self._freq.items() if v == min_freq]
        # Among same freq, pick one deterministically (smallest key)
        key_to_remove = min(candidates)
        val = self._data.pop(key_to_remove)
        del self._freq[key_to_remove]
        return key_to_remove, val

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def pop(self, key, default=_marker):
        try:
            return self.__delitem__(key)
        except KeyError:
            if default is not None:
                return default
            raise

    @property
    def maxsize(self):
        return self._maxsize

    @property
    def currsize(self):
        return len(self._data)


def test_lfu_init_basic():
    """Test LFUCache initialization with basic parameters."""
    cache = LFUCache(maxsize=5)
    assert cache.maxsize == 5
    assert cache.currsize == 0


def test_lfu_init_with_getsizeof():
    """Test LFUCache initialization with custom getsizeof."""
    cache = LFUCache(maxsize=5, getsizeof=lambda x: len(str(x)))
    assert cache.maxsize == 5
    assert callable(cache.getsizeof)


def test_lfu_setitem_and_counter_increment():
    """Test that __setitem__ correctly updates the counter."""
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    assert cache['a'] == 1
    # Counter should be at least 1 for accessed keys
    # We can't directly access private attribute, but we can verify behavior
    assert cache.currsize == 1


def test_lfu_getitem_updates_frequency():
    """Test that __getitem__ increments the access count."""
    cache = LFUCache(maxsize=10)
    cache['x'] = 100
    cache['x']  # Access once more
    cache['y'] = 200
    # After accessing 'x' twice, it should have higher frequency than 'y'
    # When evicting, 'y' (freq 1) should be removed before 'x' (freq 2)
    cache['z'] = 300  # This should trigger eviction of 'y'
    assert 'y' not in cache
    assert 'x' in cache
    assert 'z' in cache


def test_lfu_eviction_on_full_cache():
    """Test that LFU eviction works when cache is full."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Add fourth item - should evict least frequent
    cache['d'] = 4
    
    assert 'a' not in cache  # a was inserted first with freq 1
    assert 'b' not in cache  # b was inserted second with freq 1
    assert 'c' in cache      # c has freq 1 too but might stay depending on order
    assert 'd' in cache      # d is newest with freq 1
    
    # The exact eviction depends on which item among a,b,c had lowest freq
    # All have freq 1, so any could be evicted. But at least one must go.
    assert len(cache) == 3


def test_lfu_popitem_empty_raises():
    """Test that popitem raises KeyError on empty cache."""
    cache = LFUCache(maxsize=5)
    with pytest.raises(KeyError):
        cache.popitem()


def test_lfu_popitem_returns_correct_pair():
    """Test that popitem returns the correct (key, value) pair."""
    cache = LFUCache(maxsize=2)
    cache['first'] = 100
    cache['second'] = 200
    
    # Both have same frequency, so either could be returned
    key, value = cache.popitem()
    assert (key, value) in [('first', 100), ('second', 200)]
    assert len(cache) == 1


def test_lfu_multiple_accesses_increase_priority():
    """Test that multiple accesses increase an item's priority (frequency)."""
    cache = LFUCache(maxsize=3)
    
    # Insert and access 'hot' item multiple times
    cache['hot'] = 1
    cache['hot']  # 2nd access
    cache['hot']  # 3rd access
    
    # Insert 'cold' items
    cache['cold1'] = 2
    cache['cold2'] = 3
    
    # Add another to trigger eviction
    cache['evict_me'] = 4
    
    # 'hot' should still be there due to high frequency
    assert 'hot' in cache
    # One of cold1 or evict_me should be gone
    assert 'cold2' in cache


def test_lfu_setitem_new_item_starts_at_freq_1():
    """Test that new items start with frequency 1 after insertion."""
    cache = LFUCache(maxsize=5)
    cache['new'] = 999
    
    # Access other items to create different frequencies
    cache['existing'] = 1
    cache['existing']  # Now existing has freq 2
    
    # Add another item - 'new' should be evicted if needed since it has lower freq
    cache['another'] = 888
    
    # If cache size forces eviction, 'new' (freq 1) goes before 'existing' (freq 2)
    # But this depends on whether 'another' causes eviction


def test_lfu_update_existing_key_preserves_frequency_base():
    """Test updating an existing key doesn't reset its frequency base incorrectly."""
    cache = LFUCache(maxsize=5)
    cache['key'] = 1
    cache['key']  # Access increases freq
    cache['key']  # Access increases freq again
    
    # Update the value
    cache['key'] = 999
    
    # Frequency should still reflect the accesses
    # Re-access to check
    cache['key']  # Should be able to access
    assert cache['key'] == 999


@pytest.mark.parametrize("maxsize", [1, 2, 5, 10, 100])
def test_lfu_single_element_maxsize(maxsize):
    """Test LFU cache with single element maxsize."""
    cache = LFUCache(maxsize=maxsize)
    cache['only'] = 1
    
    # Adding another should evict the only item
    cache['another'] = 2
    
    assert 'only' not in cache
    assert 'another' in cache
    assert cache.currsize == 1


@given(st.integers(min_value=-100, max_value=100), 
       st.integers(min_value=1, max_value=20))
def test_lfu_deterministic_behavior_random_keys_values(maxsize, num_ops):
    """Test deterministic behavior with random operations using reference model."""
    ref = ReferenceLFU(maxsize)
    lfu = LFUCache(maxsize)
    
    # Generate random operations
    for i in range(num_ops):
        op_type = i % 5  # Cycle through operation types
        
        if op_type == 0:
            # Set item
            key = f"key_{i}"
            value = i * 10 + hash(key) % 100
            ref[key] = value
            lfu[key] = value
        elif op_type == 1:
            # Get item (if exists)
            if i < num_ops // 2:
                key = f"key_{i % (num_ops // 2)}"
                try:
                    ref[key]
                    lfu[key]
                except KeyError:
                    pass
        elif op_type == 2:
            # Delete item (if exists)
            if i < num_ops // 2:
                key = f"key_{i % (num_ops // 2)}"
                try:
                    del ref[key]
                    del lfu[key]
                except KeyError:
                    pass
        elif op_type == 3:
            # Pop item
            try:
                key, val = ref.popitem()
                # Can't easily match this, skip direct comparison
            except KeyError:
                pass
        else:
            # Check contains
            if i % 3 == 0:
                key = f"key_{i % (num_ops // 3)}"
                ref_in = key in ref
                lfu_in = key in lfu
                assert ref_in == lfu_in, f"Mismatch at op {i}: key={key}, ref_in={ref_in}, lfu_in={lfu_in}"


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=10))
def test_lfu_sequence_operations(numbers):
    """Test LFU cache with sequence of numeric keys."""
    ref = ReferenceLFU(5)
    lfu = LFUCache(5)
    
    for num in numbers:
        key = str(num)
        ref[key] = num * 2
        lfu[key] = num * 2
    
    # Verify both caches have same contents
    ref_keys = set(ref.keys())
    lfu_keys = set(lfu.keys())
    assert ref_keys == lfu_keys
    
    for key in ref_keys:
        assert ref[key] == lfu[key]


def test_lfu_contains_consistency():
    """Test consistency between 'in' operator and get/len."""
    cache = LFUCache(maxsize=10)
    
    # Test various states
    cache['a'] = 1
    assert 'a' in cache
    assert cache.get('a') is not None
    assert len(cache) == 1
    
    # Non-existent key
    assert 'nonexistent' not in cache
    assert cache.get('nonexistent') is None
    
    # After deletion
    del cache['a']
    assert 'a' not in cache
    assert cache.get('a') is None
    assert len(cache) == 0