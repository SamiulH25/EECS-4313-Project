from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import MRUCache


class TestMRUCacheRiskPoints:
    """Tests targeting specific risk points in MRUCache."""

    def test_setitem_existing_key_moves_to_front(self):
        """L275: __update should move existing key to front (most recent)."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        # Access 'a' - should move it to front (MRU)
        _ = cache['a']
        # Now 'a' is most recently used, 'b' is least recently used
        # Evicting should remove 'b' first
        del cache['b']
        assert len(cache) == 2
        assert 'a' in cache
        assert 'b' not in cache

    def test_setitem_new_key_added_at_end(self):
        """New keys should be added at the end (most recent position)."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Order should be a -> b -> c (c is MRU)
        cache.popitem()  # Should evict 'c'
        assert len(cache) == 2
        assert 'c' not in cache
        assert 'a' in cache
        assert 'b' in cache

    def test_getitem_nonexistent_doesnt_crash_or_add(self):
        """Getting a nonexistent key should raise KeyError and NOT add it."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        with pytest.raises(KeyError):
            _ = cache['nonexistent']
        # 'nonexistent' should still not be in cache
        assert 'nonexistent' not in cache
        assert len(cache) == 1

    def test_delitem_removes_from_order_and_cache(self):
        """Deleting a key should remove it from both cache and order."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']
        assert 'b' not in cache
        assert len(cache) == 2
        assert 'a' in cache
        assert 'c' in cache

    def test_popitem_returns_most_recently_used(self):
        """popitem should return the most recently used item."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access 'b' to make it MRU
        _ = cache['b']
        result = cache.popitem()
        assert result == ('b', 2), "popitem should return the most recently accessed item"

    def test_empty_cache_popitem_raises_keyerror(self):
        """Empty cache popitem should raise KeyError."""
        cache = MRUCache(maxsize=2)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_maxsize_one_evicts_immediately(self):
        """With maxsize=1, second insertion evicts the first."""
        cache = MRUCache(maxsize=1)
        cache['a'] = 1
        cache['b'] = 2
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_maxsize_zero_raises_value_error(self):
        """maxsize=0 should raise ValueError per MutableMapping contract."""
        with pytest.raises(ValueError):
            MRUCache(maxsize=0)

    def test_reference_insert_only_sequence(self):
        """Reference implementation for insert-only sequence behavior."""
        cache = MRUCache(maxsize=3)
        for i in range(5):
            cache[i] = i * 10
        
        # After inserting 0,1,2,3,4 into size-3 cache:
        # Oldest should be 0, newest should be 4
        # Popitem should return (4, 40)
        expected_popped = (4, 40)
        actual = cache.popitem()
        assert actual == expected_popped, f"Expected {expected_popped}, got {actual}"
        
        # Next popitem should return (3, 30)
        expected_popped = (3, 30)
        actual = cache.popitem()
        assert actual == expected_popped, f"Expected {expected_popped}, got {actual}"

    def test_update_multiple_keys_preserves_order(self):
        """Multiple setitem operations should build correct MRO order."""
        cache = MRUCache(maxsize=5)
        cache['first'] = 1
        cache['second'] = 2
        cache['third'] = 3
        # At this point, 'third' is MRU, 'first' is LRU
        # Pop three items - should get third, second, first in that order
        popped1 = cache.popitem()
        popped2 = cache.popitem()
        popped3 = cache.popitem()
        
        assert popped1 == ('third', 3)
        assert popped2 == ('second', 2)
        assert popped3 == ('first', 1)

    def test_contains_with_access_updates_order(self):
        """Checking containment via 'in' operator should update access order."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Check if 'a' is in cache (should update its position)
        _ = 'a' in cache
        # Now 'a' should be MRU, 'b' LRU
        # Popitem should return 'a'
        assert cache.popitem()[0] == 'a'
        # Next popitem should return 'c' (was middle, now became MRU after 'a' moved)
        assert cache.popitem()[0] == 'c'

    def test_cross_method_consistency_at_boundary(self):
        """All methods should agree on what's in/out of cache at boundary conditions."""
        cache = MRUCache(maxsize=2)
        
        # Insert two items
        cache['x'] = 10
        cache['y'] = 20
        
        # All these should agree: x and y are present
        assert 'x' in cache
        assert 'y' in cache
        assert cache.get('x') == 10
        assert cache.get('y') == 20
        assert len(list(cache)) == 2
        assert len(cache) == 2
        
        # Remove one
        del cache['x']
        
        # All these should agree: only y remains
        assert 'x' not in cache
        assert 'y' in cache
        assert cache.get('x') is None
        assert cache.get('y') == 20
        assert len(list(cache)) == 1
        assert len(cache) == 1
