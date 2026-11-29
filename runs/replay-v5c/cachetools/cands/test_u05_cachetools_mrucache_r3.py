from cachetools import *  # noqa: F401,F403
import pytest
import collections
from hypothesis import given, strategies as st
from cachetools import MRUCache


class ReferenceMRU:
    """Reference implementation of MRU cache behavior."""
    def __init__(self, maxsize):
        self._maxsize = maxsize
        self._data = {}
        self._order = []

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        # Move to end (most recently used)
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            del self._data[key]
            if key in self._order:
                self._order.remove(key)
        self._data[key] = value
        self._order.append(key)
        while len(self._data) > self._maxsize:
            oldest = self._order.pop(0)
            del self._data[oldest]

    def __delitem__(self, key):
        del self._data[key]
        self._order.remove(key)

    def popitem(self):
        try:
            key = self._order[-1]
        except IndexError:
            raise KeyError("MRUCache is empty") from None
        value = self._data.pop(key)
        self._order.pop()
        return key, value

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

    def keys(self):
        return self._data.keys()


def test_setitem_updates_order_at_end():
    """Test that setitem moves existing key to the end (MRO position)."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    mru['a'] = 1
    mru['b'] = 2
    mru['c'] = 3
    
    # Access 'b' to move it to MRO position
    _ = mru['b']
    
    # Now setitem on 'a' should move 'a' to MRO position
    mru['a'] = 10
    
    assert list(mru.keys()) == ['b', 'c', 'a'], f"Expected ['b', 'c', 'a'], got {list(mru.keys())}"
    
    # Verify with reference
    for k in mru:
        assert ref[k] == mru[k], f"Mismatch at key {k}: ref={ref[k]}, mru={mru[k]}"


def test_getitem_does_not_update_order_when_missing():
    """Test that getitem raises KeyError when key is missing and doesn't update order."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    mru['a'] = 1
    mru['b'] = 2
    
    # Get 'a' - should work and update order
    val_a = mru['a']
    assert val_a == 1
    assert list(mru.keys()) == ['b', 'a']
    
    # Try to get missing key - should raise KeyError
    with pytest.raises(KeyError):
        _ = mru['missing']
    
    # Order should still be ['b', 'a'], not changed by the failed lookup
    assert list(mru.keys()) == ['b', 'a'], f"Order changed unexpectedly: {list(mru.keys())}"


def test_popitem_returns_most_recently_used():
    """Test that popitem returns the most recently used item."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    mru['a'] = 1
    mru['b'] = 2
    mru['c'] = 3
    
    # Access 'b' to make it MRO
    _ = mru['b']
    
    # Popitem should return ('b', 2) since 'b' was accessed last
    key, value = mru.popitem()
    assert key == 'b' and value == 2, f"Expected ('b', 2), got ({key}, {value})"
    
    # Verify remaining items
    assert list(mru.keys()) == ['a', 'c']


def test_popitem_removes_from_order():
    """Test that popitem correctly removes the item from the cache."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    mru['a'] = 1
    mru['b'] = 2
    
    key, value = mru.popitem()
    assert key == 'b' and value == 2
    
    assert key not in mru, "Popped key should not be in cache"
    assert len(mru) == 1


def test_update_moves_key_to_beginning_of_order():
    """Test that __update moves a key to the beginning (MRO position)."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    mru['a'] = 1
    mru['b'] = 2
    
    # Update 'a' which is already in the cache
    mru.__update('a')
    
    # 'a' should now be at the MRO position (end of list)
    assert list(mru.keys()) == ['b', 'a'], f"Expected ['b', 'a'], got {list(mru.keys())}"


def test_update_inserts_new_key_at_beginning():
    """Test that updating a new key inserts it at the MRO position."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    mru['a'] = 1
    mru['b'] = 2
    
    # Add new key 'c' via setitem
    mru['c'] = 3
    
    # 'c' should be at the MRO position
    assert list(mru.keys()) == ['a', 'b', 'c'], f"Expected ['a', 'b', 'c'], got {list(mru.keys())}"


def test_multiple_items_added_same_time_are_ordered_by_insertion():
    """Test that multiple items added at once are ordered by insertion time."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    for i in range(5):
        mru[i] = i
    
    # Items should be in order of insertion
    expected_keys = [0, 1, 2, 3, 4]
    actual_keys = list(mru.keys())
    assert actual_keys == expected_keys, f"Expected {expected_keys}, got {actual_keys}"
    
    # Verify values
    for k in expected_keys:
        assert mru[k] == k, f"Value mismatch at key {k}"


def test_maxsize_zero_raises_or_handles_gracefully():
    """Test behavior with maxsize=0."""
    ref = ReferenceMRU(maxsize=0)
    mru = MRUCache(maxsize=0)
    
    # With maxsize=0, any write should evict immediately
    mru[1] = 1
    assert len(mru) == 0
    
    mru[2] = 2
    assert len(mru) == 0
    
    # Cannot read anything
    with pytest.raises(KeyError):
        _ = mru[1]


def test_contains_agrees_with_getitem_boundary():
    """Test consistency between 'in' operator and getitem at boundary conditions."""
    ref = ReferenceMRU(maxsize=10)
    mru = MRUCache(maxsize=10)
    
    # Test with various states
    test_cases = [
        # (key, value, should_contain)
        ('x', 1, True),
        ('y', 2, False),
    ]
    
    for key, value, should_contain in test_cases:
        if should_contain:
            mru[key] = value
        else:
            mru[key] = value
            del mru[key]
        
        in_cache = key in mru
        try:
            _ = mru[key]
            reachable = True
        except KeyError:
            reachable = False
        
        assert in_cache == reachable, f"For key '{key}': in_cache={in_cache}, reachable={reachable}"


def test_differential_random_sequence(hypothesis_state):
    """Differential test comparing MRUCache against reference model with random operations."""
    ref = ReferenceMRU(maxsize=5)
    mru = MRUCache(maxsize=5)
    
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    def test_random_ops(keys):
        # Reset caches
        ref._data.clear()
        ref._order.clear()
        mru.__dict__.clear()
        mru.__init__(maxsize=5)
        
        for key in keys:
            # Random operation
            op = hash(key) % 4
            if op == 0 and key in mru:
                # delete
                try:
                    del mru[key]
                    ref.__delitem__(key)
                except KeyError:
                    pass
            elif op == 1 and key not in mru:
                # set
                mru[key] = key * 2
                ref.__setitem__(key, key * 2)
            else:
                # get or access
                if key in mru:
                    _ = mru[key]
                    _ = ref[key]
    
    test_random_ops(keys=[])


def test_access_preserves_item_during_eviction():
    """Test that accessing an item preserves it during eviction."""
    ref = ReferenceMRU(maxsize=3)
    mru = MRUCache(maxsize=3)
    
    mru['a'] = 1
    mru['b'] = 2
    mru['c'] = 3
    
    # Access 'b' to make it MRO
    _ = mru['b']
    
    # Add 'd' - should evict 'a' (LRU), not 'b' (MRO)
    mru['d'] = 4
    
    assert 'a' not in mru, "Item 'a' should have been evicted"
    assert 'b' in mru, "Item 'b' should still be present after being accessed"
    assert 'c' in mru, "Item 'c' should still be present"
    assert 'd' in mru, "Item 'd' should be present"
    
    # Verify order: c, b, d (insertion order of non-MRO items, then MRO item at end)
    assert list(mru.keys()) == ['c', 'b', 'd'], f"Unexpected order: {list(mru.keys())}"
