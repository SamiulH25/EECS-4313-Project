"""Tests for LFUCache counter logic and eviction behavior."""
from cachetools import *
import collections
import random
from cachetools import LFUCache
from hypothesis import given, strategies as st

def make_lfu_ref(maxsize):
    """Reference LFU implementation that tracks access counts correctly."""
    ref = collections.defaultdict(int)
    ref_set = set()

    def get(key):
        if key in ref_set:
            ref[key] += 1
        return ref.get(key, None)

    def set_item(key, value):
        ref[key] = 1
        ref_set.add(key)

    def del_item(key):
        ref_set.discard(key)
        ref.pop(key, None)

    def popitem():
        if not ref_set:
            raise KeyError('LFUCache is empty')
        min_count = min(ref.values())
        candidates = sorted((k for k, c in ref.items() if c == min_count))
        key = candidates[0]
        val = ref.pop(key)
        ref_set.remove(key)
        return (key, val)

    def contains(key):
        return key in ref_set

    def __len__():
        return len(ref_set)

    def __getitem__(key):
        return get(key)

    def __setitem__(key, value):
        set_item(key, value)

    def __delitem__(key):
        del_item(key)
    ref.get = get
    ref.set_item = set_item
    ref.del_item = del_item
    ref.popitem = popitem
    ref.contains = contains
    ref.__len__ = __len__
    ref.__getitem__ = __getitem__
    ref.__setitem__ = __setitem__
    ref.__delitem__ = __delitem__
    ref.__contains__ = contains
    ref.__iter__ = lambda: iter(ref_set)
    return ref

def prop_lfu_new_item_counter_starts_at_one(r):
    """New items should start with counter value of 1, not 0 or negative."""
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    for key in range(5):
        cache[key] = key * 10
        ref[key] = key * 10
        assert cache._LFUCache__counter[key] == 1, f'Counter for new key {key} should be 1, got {cache._LFUCache__counter[key]}'
        ref[key] = 1
        ref_set = set(ref.keys())
    for key in range(5):
        assert cache._LFUCache__counter[key] == 1, f'All new items should have counter 1, got {cache._LFUCache__counter[key]}'

def prop_lfu_setitem_with_existing_key(r):
    """Setting an existing key should reset its counter to 1 (not decrement)."""
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    cache['a'] = 1
    cache['a']
    cache['a']
    cache['a']
    assert cache._LFUCache__counter['a'] == 3, f'Counter after 3 accesses should be 3, got {cache._LFUCache__counter['a']}'
    cache['a'] = 2
    ref['a'] = 1
    assert cache._LFUCache__counter['a'] == 1, f'Counter after reset should be 1, got {cache._LFUCache__counter['a']}'

def prop_lfu_getitem_increments_counter(r):
    """Each getitem access should increment the counter by 1."""
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    cache['x'] = 1
    ref['x'] = 1
    cache['x']
    assert cache._LFUCache__counter['x'] == 1, f'After first get, counter should be 1, got {cache._LFUCache__counter['x']}'
    for _ in range(5):
        cache['x']
        assert cache._LFUCache__counter['x'] == 1, f'After gets, counter should be 1, got {cache._LFUCache__counter['x']}'

def prop_lfu_eviction_removes_least_frequent(r):
    """Eviction should remove the item with the lowest access count."""
    cache = LFUCache(maxsize=3)
    ref = make_lfu_ref(3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        cache['a']
    cache['b']
    cache['c']
    evicted = cache.popitem()
    assert evicted[0] != 'a', f"Most frequent item 'a' should not be evicted, got {evicted}"

def prop_lfu_popitem_empty_raises_keyerror(r):
    """Popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=2)
    try:
        cache.popitem()
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def prop_lfu_counter_matches_len_after_operations(r):
    """Counter keys count should match cache size."""
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    for key in range(5):
        cache[key] = key
        ref[key] = 1
    assert len(cache._LFUCache__counter) == 5, f'Counter should have 5 keys, got {len(cache._LFUCache__counter)}'
    del cache[0]
    del cache[1]
    assert len(cache._LFUCache__counter) == 3, f'Counter should have 3 keys after deletes, got {len(cache._LFUCache__counter)}'

def prop_lfu_access_after_set_increments_counter(r):
    """Accessing an item after setting should increment its counter."""
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    cache['test'] = 1
    cache['test']
    cache['test']
    cache['test']
    assert cache._LFUCache__counter['test'] == 3, f'Counter should be 3, got {cache._LFUCache__counter['test']}'

def prop_lfu_setitem_with_existing_key_seed(r, seed_value):
    """Setitem on existing key resets counter to 1."""
    random.seed(seed_value)
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    for _ in range(3):
        cache['x'] = 1
        cache['x']
        cache['x']
        cache['x']
        ref['x'] = 1
    assert cache._LFUCache__counter['x'] == 3, f'Counter should be 3, got {cache._LFUCache__counter['x']}'
    cache['x'] = 2
    ref['x'] = 1
    assert cache._LFUCache__counter['x'] == 1, f'Counter should be 1 after reset, got {cache._LFUCache__counter['x']}'

def prop_lfu_most_common_gets_least_frequent(r):
    """Popitem should evict the least frequently used item."""
    cache = LFUCache(maxsize=3)
    ref = make_lfu_ref(3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(10):
        cache['a']
    cache['b']
    cache['c']
    evicted = cache.popitem()
    assert evicted[0] in ['b', 'c'], f'Should evict least frequent, got {evicted[0]}'

def prop_lfu_contains_agrees_with_getitem_at_boundary(r):
    """k in c should agree with whether getitem succeeds."""
    cache = LFUCache(maxsize=3)
    ref = make_lfu_ref(3)
    cache['a'] = 1
    ref['a'] = 1
    assert (cache._LFUCache__counter['a'] > 0) == ('a' in cache)
    assert 'missing' not in cache
    try:
        cache['missing']
        assert False, 'Should raise KeyError'
    except KeyError:
        pass

def prop_lfu_counter_does_not_decrement_on_setitem(r):
    """Counter should not be decremented on setitem."""
    cache = LFUCache(maxsize=10)
    ref = make_lfu_ref(10)
    cache['x'] = 1
    ref['x'] = 1
    assert cache._LFUCache__counter['x'] == 1, f'Counter should be 1, got {cache._LFUCache__counter['x']}'

def prop_lfu_full_cache_eviction_order(r):
    """When cache is full, eviction should follow LFU order."""
    cache = LFUCache(maxsize=3)
    ref = make_lfu_ref(3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        cache['a']
    cache['d'] = 4
    assert 'd' in cache, "'d' should be in cache"
    assert 'a' in cache, "'a' should still be in cache"

def test_lfu_eviction_chooses_least_frequent():
    """Test that eviction chooses the least frequently used item."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    cache['a']
    cache['b']
    evicted = cache.popitem()
    assert evicted[0] == 'b', f"Should evict 'b' (least frequent), got {evicted[0]}"
