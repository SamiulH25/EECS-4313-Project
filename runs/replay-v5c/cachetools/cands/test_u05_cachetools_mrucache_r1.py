from cachetools import *  # noqa: F401,F403
import pytest
import warnings
from collections import OrderedDict
from cachetools import MRUCache


class TestMRUCacheInit:
    def test_init_deprecation_warning(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=2)
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)

    def test_init_maxsize_one(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=1)
        assert cache.maxsize == 1
        assert cache.currsize == 0

    def test_init_maxsize_zero(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=0)
        assert cache.maxsize == 0
        assert cache.currsize == 0

    def test_init_default_getsizeof(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        assert cache.getsizeof is None


class TestMRUCacheGetItem:
    def test_getitem_updates_access_order(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # 'c' is most recently used
        order_before = list(cache._MRUCache__order.keys())
        _ = cache['c']  # Access 'c' again
        order_after = list(cache._MRUCache__order.keys())
        assert order_after[-1] == 'c'

    def test_getitem_existing_key_in_full_cache(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        # Access 'a' to make it MRU
        _ = cache['a']
        assert 'a' in cache
        assert 'b' in cache

    def test_getitem_missing_key(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache.__missing__ = lambda self, key: KeyError(f"Key {key} not found")
        with pytest.raises(KeyError):
            cache['nonexistent']


class TestMRUCacheSetItem:
    def test_setitem_adds_new_item_to_end(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        order = list(cache._MRUCache__order.keys())
        assert order[-1] == 'c'

    def test_setitem_overwrites_existing_key_at_end(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['a'] = 10  # Overwrite 'a', move to end
        order = list(cache._MRUCache__order.keys())
        assert order[-1] == 'a'
        assert cache['a'] == 10

    def test_setitem_boundary_same_size(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['b'] = 20  # Update existing, no eviction needed
        assert len(cache) == 2
        assert cache['b'] == 20


class TestMRUCacheDelItem:
    def test_delitem_removes_from_order(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['a']
        assert 'a' not in cache
        assert len(cache) == 2

    def test_delitem_preserves_order_of_others(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']
        order = list(cache._MRUCache__order.keys())
        assert order == ['a', 'c']


class TestMRUCachePopItem:
    def test_popitem_returns_most_recently_used(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # 'c' is MRU, so popitem should return it first
        key, value = cache.popitem()
        assert key == 'c'
        assert value == 3
        assert len(cache) == 2

    def test_popitem_empty_cache_raises_keyerror(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_popitem_evicts_correct_item(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        key, value = cache.popitem()
        assert key == 'b'
        assert value == 2
        assert 'a' in cache
        assert 'b' not in cache


class TestMRUCacheUpdate:
    def test_update_moves_key_to_beginning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache._MRUCache__update('a')  # Move 'a' to beginning (oldest)
        order = list(cache._MRUCache__order.keys())
        assert order[0] == 'a'

    def test_update_does_not_move_if_already_first(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache._MRUCache__update('a')
        order = list(cache._MRUCache__order.keys())
        assert order[0] == 'a'

    def test_update_inserts_new_key_at_beginning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache._MRUCache__update('c')  # Insert at beginning
        order = list(cache._MRUCache__order.keys())
        assert order[0] == 'c'


class TestMRUCacheEvictionBehavior:
    def test_evict_writes_only_no_access(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Evicts 'a' because nothing's been used yet
        assert len(cache) == 2
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache

    def test_evict_with_access_uses_access_order(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        _ = cache['a']  # Make 'a' MRU
        cache['c'] = 3  # Should evict 'b' (LRU)
        assert len(cache) == 2
        assert 'a' in cache
        assert 'b' not in cache
        assert 'c' in cache

    def test_evict_multiple_items_respects_mru(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        for i in range(5):
            cache[i] = i
        # Only last two should remain
        assert len(cache) == 2
        keys = sorted(cache.keys())
        assert keys == [3, 4]


class TestMRUCacheConsistency:
    def test_contains_agrees_with_getitem(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        for key in ['a', 'b']:
            try:
                _ = cache[key]
                reachable = True
            except KeyError:
                reachable = False
            assert (key in cache) == reachable

    def test_len_agrees_with_list(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == len(list(cache))
        assert len(cache) == 3

    def test_get_with_default_and_contains(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cache = MRUCache(maxsize=2)
        cache['a'] = 1
        sentinel = object()
        result = cache.get('a', sentinel)
        assert result == 1
        assert cache.get('b', sentinel) is sentinel
        assert ('a' in cache) != ('b' in cache)


@pytest.mark.parametrize("maxsize", [1, 5, 10])
def test_mru_random_sequence(maxsize):
    """Test with random sequence of operations."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        cache = MRUCache(maxsize=maxsize)

    operations = [(i, f"op{i}") for i in range(10)]
    for key, value in operations:
        if key >= maxsize * 2:
            continue
        cache[key] = value

    final_keys = set(cache.keys())
    expected_final = set(range(maxsize * 2))
    assert final_keys == expected_final


@pytest.mark.parametrize("maxsize", [1, 3, 7])
def test_mru_deterministic_sequence(maxsize):
    """Test with a deterministic sequence."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        cache = MRUCache(maxsize=maxsize)

    # Insert items 1-5
    for i in range(1, 6):
        cache[i] = i

    # Expected: only last maxsize items remain
    expected_remaining = set(range(5 - maxsize + 1, 6))
    assert set(cache.keys()) == expected_remaining

    # Access middle item
    _ = cache[3]

    # Insert more
    for i in range(6, 10):
        cache[i] = i

    # Re-check remaining
    expected_remaining = set(range(6 - maxsize + 1, 10))
    assert set(cache.keys()) == expected_remaining
