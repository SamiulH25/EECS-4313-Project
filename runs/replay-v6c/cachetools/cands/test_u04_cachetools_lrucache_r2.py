"""Tests for LRUCache focusing on untested risk points and boundaries."""
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import collections

from cachetools import LRUCache


def test_getitem_does_not_call_missing_when_key_present():
    """Test that __getitem__ doesn't rely on key in self check incorrectly."""
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    
    # When we access 'a', it should be marked as recently used
    assert cache['a'] == 1
    assert list(cache.keys()) == ['b', 'a']
    
    # Access 'b' - this should move it to end
    assert cache['b'] == 2
    assert list(cache.keys()) == ['a', 'b']
    
    # Now add 'c' which should evict 'a' (oldest)
    cache['c'] = 3
    assert list(cache.keys()) == ['b', 'c']


def test_getitem_with_custom_missing_handler():
    """Test that custom __missing__ is called when key is absent."""
    cache = LRUCache(maxsize=2)
    missing_values = []
    
    def my_missing(key):
        missing_values.append(key)
        return f"missed_{key}"
    
    cache.__missing__ = my_missing
    
    # Access non-existent key
    result = cache['x']
    assert result == "missed_x"
    assert missing_values == ['x']
    
    # Now 'x' is in the cache
    assert 'x' in cache
    assert cache.get('x') == "missed_x"
    
    # Add another item to fill cache
    cache['y'] = 99
    assert list(cache.keys()) == ['x', 'y']


def test_popitem_exact_order_lru():
    """Test popitem returns items in exact LRU order."""
    cache = LRUCache(maxsize=5)
    keys_added = []
    
    for i in range(5):
        cache[f'k{i}'] = i
        keys_added.append(f'k{i}')
    
    # Pop should remove from oldest first
    expected_order = ['k0', 'k1', 'k2', 'k3', 'k4']
    for expected_key in expected_order:
        key, value = cache.popitem()
        assert key == expected_key, f"Expected {expected_key}, got {key}"
        assert value == int(expected_key[1:])
    
    assert len(cache) == 0


def test_update_moves_existing_to_end():
    """Test that __update moves existing keys to end (most recently used)."""
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Current order should be a, b, c
    assert list(cache.keys()) == ['a', 'b', 'c']
    
    # Update 'b' - should move it to end
    cache['b'] = 20
    assert list(cache.keys()) == ['a', 'c', 'b']
    
    # Add 'd' - should evict 'a' (oldest)
    cache['d'] = 4
    assert list(cache.keys()) == ['c', 'b', 'd']


def test_setitem_at_full_boundary_no_eviction_first_access():
    """Test behavior when adding at exactly maxsize boundary."""
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    
    # Cache is full, size equals maxsize
    assert len(cache) == 2
    assert cache.maxsize == 2
    
    # Adding new item should evict oldest
    cache['c'] = 3
    assert list(cache.keys()) == ['b', 'c']
    assert 'a' not in cache


def test_delitem_preserves_order_for_remaining():
    """Test that delitem doesn't break ordering of remaining items."""
    cache = LRUCache(maxsize=10)
    for i in range(10):
        cache[f'k{i}'] = i
    
    # Delete middle item
    del cache['k5']
    
    # Remaining items should maintain their relative order
    expected_keys = [f'k{i}' for i in range(10) if i != 5]
    assert list(cache.keys()) == expected_keys


def test_popitem_on_non_empty_raises_keyerror():
    """Test that popitem raises KeyError on empty cache with correct message format."""
    cache = LRUCache(maxsize=5)
    cache['a'] = 1
    cache.popitem()
    cache.popitem()
    cache.popitem()
    cache.popitem()
    cache.popitem()
    
    with pytest.raises(KeyError) as exc_info:
        cache.popitem()
    
    # The error message should contain the class name
    assert 'LRUCache' in str(exc_info.value)


def test_contains_agrees_with_getitem_success():
    """Cross-check: k in c should agree with successful c[k]."""
    cache = LRUCache(maxsize=5)
    
    test_keys = [1, 'two', 3.0, None, True]
    test_values = [100, 'hello', 3.14, 'none_value', True]
    
    for k, v in zip(test_keys, test_values):
        cache[k] = v
        assert k in cache, f"{k} should be in cache after setting"
        try:
            val = cache[k]
            assert val == v, f"c[{k}] returned {val}, expected {v}"
        except KeyError:
            assert False, f"c[{k}] raised KeyError but key was in cache"


def test_len_agrees_with_items_count_after_operations():
    """Cross-check: len(c) should always equal number of items."""
    cache = LRUCache(maxsize=10)
    
    # Start fresh
    assert len(cache) == 0
    assert len(list(cache)) == 0
    
    # Add some items
    for i in range(5):
        cache[i] = i * 10
        assert len(cache) == i + 1
        assert len(list(cache)) == i + 1
    
    # Remove some
    del cache[0]
    assert len(cache) == 4
    assert len(list(cache)) == 4
    
    # Pop some
    cache.popitem()
    assert len(cache) == 3
    assert len(list(cache)) == 3
    
    # Setdefault
    cache.setdefault(100, 1000)
    assert len(cache) == 4
    assert len(list(cache)) == 4


def test_get_default_vs_in_cache():
    """Cross-check: get(k, default) should behave consistently with k in c."""
    cache = LRUCache(maxsize=3)
    
    sentinel = object()
    
    # Non-existent key
    assert cache.get('nonexistent', sentinel) is sentinel
    assert 'nonexistent' not in cache
    
    # Existing key
    cache['existing'] = 'value'
    assert cache.get('existing', sentinel) == 'value'
    assert 'existing' in cache
    
    # Default can be any value
    cache.get('another', 'my_default')
    assert 'another' not in cache


def test_getitem_updates_order_even_when_not_missing():
    """Verify that accessing an existing key marks it as recently used."""
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    initial_order = list(cache.keys())
    assert initial_order == ['a', 'b', 'c']
    
    # Access 'b' - should move it to end
    _ = cache['b']
    
    new_order = list(cache.keys())
    assert new_order == ['a', 'c', 'b'], f"Expected ['a', 'c', 'b'], got {new_order}"
    
    # Now 'a' is oldest, adding 'd' should evict 'a'
    cache['d'] = 4
    assert list(cache.keys()) == ['c', 'b', 'd']


def test_multiple_random_sequences_agree_with_reference():
    """Hypothesis test: random operations should match reference implementation."""
    @given(st.lists(st.integers(min_value=0, max_value=10), min_size=0, max_size=20))
    def test_random_sequence(seq):
        ref = collections.OrderedDict()
        lru = LRUCache(maxsize=5)
        
        for op in seq:
            if op < 0:  # delete operation
                if len(lru) > 0:
                    _, _ = lru.popitem()
                if len(ref) > 0:
                    ref.pop(next(iter(ref)))
            elif op >= len(lru):
                # set operation
                if len(lru) >= 5:
                    # evict oldest before adding
                    if len(lru) > 0:
                        lru.popitem()
                lru[op] = op
                ref[op] = op
            else:
                # get operation
                if op in lru:
                    _ = lru[op]
                    _ = ref[op]
        
        # Check state matches
        assert len(lru) == len(ref), f"Length mismatch: lru={len(lru)}, ref={len(ref)}"
        assert list(lru.keys()) == list(ref.keys()), f"Keys mismatch: lru={list(lru.keys())}, ref={list(ref.keys())}"
        for k in lru:
            assert lru[k] == ref[k], f"Value mismatch at {k}: lru={lru[k]}, ref={ref[k]}"


def test_update_with_new_key_adds_to_order():
    """Test that __update adds new keys to the end of order."""
    cache = LRUCache(maxsize=5)
    
    # Initial state - empty
    assert list(cache.keys()) == []
    
    # First setitem should also call update
    cache['first'] = 1
    assert list(cache.keys()) == ['first']
    
    # More items
    cache['second'] = 2
    cache['third'] = 3
    
    assert list(cache.keys()) == ['first', 'second', 'third']
    
    # Now update second - should move to end
    cache['second'] = 20
    assert list(cache.keys()) == ['first', 'third', 'second']
