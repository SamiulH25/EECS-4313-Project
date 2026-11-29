"""Test MRUCache focusing on risk points not yet covered."""
from cachetools import *  # noqa: F401,F403
import warnings
import collections
from cachetools import MRUCache


def test_setitem_at_full_capacity_moves_to_front():
    """Verify __setitem__ moves existing key to front when cache is full."""
    cache = MRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    # Cache is full, insert 'a' again - should move to front and evict 'b'
    cache['a'] = 10
    
    assert len(cache) == 2
    assert 1 in cache
    assert 10 in cache
    assert 2 not in cache


def test_getitem_on_empty_cache_raises_keyerror():
    """Verify __getitem__ raises KeyError on empty cache."""
    cache = MRUCache(maxsize=2)
    try:
        _ = cache['nonexistent']
        assert False, "Should have raised KeyError"
    except KeyError:
        pass


def test_popitem_from_empty_cache_raises_keyerror():
    """Verify popitem raises KeyError with correct message format from doc."""
    cache = MRUCache(maxsize=2)
    try:
        cache.popitem()
        assert False, "Should have raised KeyError"
    except KeyError as e:
        # The error message should indicate the cache is empty
        assert 'MRUCache' in str(e) or 'empty' in str(e).lower()


def test_delitem_removes_from_order_dict():
    """Verify __delitem__ removes key from internal order dict."""
    cache = MRUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    del cache['b']
    
    assert 'b' not in cache
    assert 'a' in cache
    assert 'c' in cache


def test_update_moves_new_key_to_front():
    """Verify __update method moves new keys to front of order."""
    cache = MRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Access 'a' to move it to front
    _ = cache['a']
    
    # Insert 'd', which should go to front
    cache['d'] = 4
    
    # Now 'd' should be most recently used (at front), so it gets evicted first
    # if we add another item
    cache['e'] = 5
    
    assert 'e' in cache
    assert 'd' not in cache  # 'd' was MRU, so evicted


def test_many_items_large_maxsize_differential():
    """Differential test comparing MRUCache against reference implementation."""
    max_size = 50
    ref = collections.OrderedDict()
    mru_cache = MRUCache(maxsize=max_size)
    
    # Perform random operations
    keys = list(range(100))
    values = list(range(100, 200))
    
    for i in range(100):
        k = keys[i % len(keys)]
        v = values[i % len(values)]
        
        # Reference: move to end on access/insert, remove from end on eviction
        if k in ref:
            ref.move_to_end(k)
            ref[k] = v
        else:
            if len(ref) >= max_size:
                ref.popitem(last=True)  # Remove LRU (which is MRO's most recent)
            ref[k] = v
        
        # MRCache: same semantics but reversed order interpretation
        mru_cache[k] = v
    
    # Compare sizes
    assert len(mru_cache) == len(ref)
    
    # Compare contents - keys should match
    assert set(mru_cache.keys()) == set(ref.keys())
    
    # Values should match
    for k in mru_cache:
        assert mru_cache[k] == ref[k]


def test_interleaved_operations_consistency():
    """Test interleaved access and insertion maintains consistency."""
    cache = MRUCache(maxsize=3)
    
    # Insert items
    cache['x'] = 1
    cache['y'] = 2
    cache['z'] = 3
    
    # Access 'y' to make it MRO
    _ = cache['y']
    
    # Insert 'w' - should evict 'x' (LRU)
    cache['w'] = 4
    
    # Verify state
    assert len(cache) == 3
    assert 'x' not in cache
    assert 'y' in cache
    assert 'z' in cache
    assert 'w' in cache
    
    # Check that 'w' is now the most recently used
    # If we insert another item, 'w' should be evicted
    cache['v'] = 5
    assert 'w' not in cache
    assert 'v' in cache


def test_delitem_does_not_affect_other_keys_in_order():
    """Verify deleting one key doesn't affect ordering of remaining keys."""
    cache = MRUCache(maxsize=10)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Delete middle element
    del cache['b']
    
    # Remaining elements should still be accessible
    assert 'a' in cache
    assert 'c' in cache
    
    # Their relative order should be preserved
    # If we delete 'a', 'c' should remain
    del cache['a']
    assert 'c' in cache


def test_random_sequence_eviction_consistency():
    """Test that eviction sequence is deterministic based on access pattern."""
    cache = MRUCache(maxsize=3)
    
    # Insert a sequence of items
    for i in range(6):
        cache[f'item{i}'] = i
    
    # At this point, only last 3 should remain
    assert len(cache) == 3
    
    # Now access some items to change their recency
    _ = cache['item1']  # Make it more recent
    _ = cache['item2']  # Make it more recent
    
    # Insert new item - should evict least recently used
    cache['new'] = 999
    
    # 'item0' should be evicted (it was never accessed after initial insert)
    assert 'item0' not in cache
    assert 'item1' in cache
    assert 'item2' in cache
    assert 'item3' in cache
    assert 'new' in cache


def test_setitem_updates_existing_item_moves_to_front():
    """Verify updating an existing item moves it to front."""
    cache = MRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Update 'a' - should move to front
    cache['a'] = 10
    
    # Now 'a' is most recently used
    # If we insert another item, 'b' should be evicted (was MRO before update)
    cache['d'] = 4
    
    assert 'b' not in cache
    assert 'a' in cache
    assert 'c' in cache
    assert 'd' in cache
    assert cache['a'] == 10


def test_getitem_with_missing_key_does_not_update_order():
    """Verify accessing missing key doesn't modify cache state."""
    cache = MRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    
    # Try to access non-existent key
    try:
        _ = cache['missing']
    except KeyError:
        pass
    
    # Cache should be unchanged
    assert len(cache) == 2
    assert 'a' in cache
    assert 'b' in cache
    
    # Order should be unchanged - if we insert 'c', 'a' should be evicted
    cache['c'] = 3
    assert 'a' not in cache
    assert 'b' in cache
    assert 'c' in cache


def test_popitem_returns_most_recently_used():
    """Verify popitem returns the most recently used item."""
    cache = MRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Access 'a' to make it MRO
    _ = cache['a']
    
    # popitem should return 'a'
    key, value = cache.popitem()
    
    assert key == 'a'
    assert value == 1
    
    # Cache should now have 'b' and 'c'
    assert len(cache) == 2
    assert 'b' in cache
    assert 'c' in cache


def test_getitem_boundary_access_only():
    """Test boundary conditions for getitem - accessing at exact capacity."""
    cache = MRUCache(maxsize=1)
    
    # Insert first item
    cache['a'] = 1
    
    # Access it multiple times
    val1 = cache['a']
    val2 = cache['a']
    val3 = cache['a']
    
    assert val1 == 1
    assert val2 == 1
    assert val3 == 1
    
    # Insert second item - should evict 'a'
    cache['b'] = 2
    
    assert 'a' not in cache
    assert 'b' in cache
    assert len(cache) == 1
    
    # Access 'b' multiple times
    val4 = cache['b']
    val5 = cache['b']
    
    assert val4 == 2
    assert val5 == 2
    
    # Insert third item - should evict 'b'
    cache['c'] = 3
    
    assert 'b' not in cache
    assert 'c' in cache
    assert len(cache) == 1
