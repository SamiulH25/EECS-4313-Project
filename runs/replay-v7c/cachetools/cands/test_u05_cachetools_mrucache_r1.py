from cachetools import *  # noqa: F401,F403
import pytest
import warnings
import collections
from cachetools import MRUCache


def make_ref_mru(maxsize):
    """Reference MRO cache using OrderedDict with explicit move_to_end(last=False)."""
    ref = collections.OrderedDict()
    def get(key, default=None):
        if key in ref:
            ref.move_to_end(key, last=False)
            return ref[key]
        raise KeyError(key)
    def set(key, value):
        ref[key] = value
        ref.move_to_end(key, last=False)
    def del_(key):
        del ref[key]
    def popitem():
        try:
            key = next(iter(ref))
            val = ref.pop(key)
            return key, val
        except StopIteration:
            raise KeyError("MRUCache is empty") from None
    class RefMRUCache:
        maxsize = maxsize
        def __init__(self):
            self._ref = ref
            self._get = get.__get__(self)
            self._set = set.__get__(self)
            self._del_ = del_.__get__(self)
            self._popitem = popitem.__get__(self)
        def __getitem__(self, key):
            return self._get(key)
        def __setitem__(self, key, value):
            self._set(key, value)
        def __delitem__(self, key):
            self._del_(key)
        def popitem(self):
            return self._popitem()
        def __contains__(self, key):
            return key in self._ref
        def __len__(self):
            return len(self._ref)
        def __iter__(self):
            return iter(self._ref)
    return RefMRUCache()


class TestMRUCacheInit:
    def test_init_deprecation_warning(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=2)
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)

    def test_init_with_getsizeof_none_default(self):
        cache = MRUCache(maxsize=3)
        assert cache.maxsize == 3

    def test_init_with_custom_getsizeof(self):
        def custom_sizeof(x):
            return len(str(x)) * 2
        cache = MRUCache(maxsize=5, getsizeof=custom_sizeof)
        assert cache.maxsize == 5


class TestMRUCacheGetItem:
    def test_getitem_updates_order(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access 'b' to make it most recently used
        _ = cache['b']
        # Pop should return 'b' first (most recently used)
        key, _ = cache.popitem()
        assert key == 'b'

    def test_getitem_nonexistent_raises_keyerror(self):
        cache = MRUCache(maxsize=2)
        with pytest.raises(KeyError):
            cache['nonexistent']

    def test_getitem_existing_returns_value(self):
        cache = MRUCache(maxsize=2)
        cache['x'] = 100
        assert cache['x'] == 100

    def test_getitem_boundary_access_only(self):
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        # Access only 'b', so 'a' should be evicted when adding new item
        _ = cache['b']
        cache['c'] = 3
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache


class TestMRUCacheSetItem:
    def test_setitem_adds_new_item(self):
        cache = MRUCache(maxsize=2)
        cache['x'] = 1
        assert len(cache) == 1
        assert cache['x'] == 1

    def test_setitem_updates_existing_item(self):
        cache = MRUCache(maxsize=2)
        cache['x'] = 1
        cache['x'] = 2
        assert cache['x'] == 2

    def test_setitem_evicts_lru_when_full(self):
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == 2
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache

    def test_setitem_at_exact_capacity(self):
        cache = MRUCache(maxsize=1)
        cache['a'] = 1
        assert len(cache) == 1
        cache['b'] = 2
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_setitem_does_not_update_order_for_new_key(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Set a new key 'd' - should evict 'a' (oldest)
        cache['d'] = 4
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache
        assert 'd' in cache


class TestMRUCacheDelItem:
    def test_delitem_removes_key(self):
        cache = MRUCache(maxsize=2)
        cache['x'] = 1
        del cache['x']
        assert 'x' not in cache

    def test_delitem_from_empty_cache_raises(self):
        cache = MRUCache(maxsize=2)
        with pytest.raises(KeyError):
            del cache['nonexistent']

    def test_delitem_does_not_affect_other_keys(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']
        assert 'a' in cache
        assert 'c' in cache
        assert len(cache) == 2


class TestMRUCachePopItem:
    def test_popitem_returns_most_recently_used(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access 'b' to make it mru
        _ = cache['b']
        key, value = cache.popitem()
        assert key == 'b'
        assert value == 2

    def test_popitem_returns_tuple_of_key_and_value(self):
        cache = MRUCache(maxsize=2)
        cache['x'] = 100
        key, value = cache.popitem()
        assert isinstance(key, str)
        assert isinstance(value, int)
        assert key == 'x'
        assert value == 100

    def test_popitem_on_empty_cache_raises_keyerror(self):
        cache = MRUCache(maxsize=2)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_popitem_removes_item_from_cache(self):
        cache = MRUCache(maxsize=2)
        cache['x'] = 1
        cache.popitem()
        assert 'x' not in cache
        assert len(cache) == 0

    def test_popitem_multiple_times(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Make 'b' and 'c' most recently used by accessing them
        _ = cache['b']
        _ = cache['c']
        # Should pop 'c' first (mru), then 'b', then 'a'
        key1, _ = cache.popitem()
        key2, _ = cache.popitem()
        key3, _ = cache.popitem()
        assert key1 == 'c'
        assert key2 == 'b'
        assert key3 == 'a'


class TestMRUCacheUpdateOrder:
    def test_access_moves_to_front(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access 'b' to make it mru
        _ = cache['b']
        # Now order should be: a, c, b (with b at front)
        keys = list(cache)
        assert keys[-1] == 'b'

    def test_setitem_moves_to_front(self):
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['c'] = 4  # Update existing, should move to front
        keys = list(cache)
        assert keys[-1] == 'c'

    def test_sequence_of_operations_preserves_order(self):
        cache = MRUCache(maxsize=5)
        for i in range(5):
            cache[str(i)] = i
        # All inserted in order, so oldest is '0'
        expected_order = ['0', '1', '2', '3', '4']
        actual_order = list(cache)
        assert actual_order == expected_order

    def test_interleaved_access_and_insertion(self):
        cache = MRUCache(maxsize=4)
        cache['a'] = 1
        cache['b'] = 2
        _ = cache['a']  # 'a' becomes mru
        cache['c'] = 3  # Should evict 'b' (oldest)
        assert 'b' not in cache
        assert 'a' in cache
        assert 'c' in cache


class TestMRUCacheDifferential:
    def test_mru_vs_reference_same_behavior(self):
        """Compare MRUCache against reference implementation."""
        maxsize = 3
        cache = MRUCache(maxsize=maxsize)
        ref = make_ref_mru(maxsize)

        operations = [
            ('set', 'a', 1),
            ('set', 'b', 2),
            ('get', 'a'),
            ('set', 'c', 3),
            ('get', 'b'),
            ('set', 'd', 4),
            ('popitem'),
        ]

        for op in operations:
            if op[0] == 'set':
                cache[op[1]] = op[2]
                ref[op[1]] = op[2]
            elif op[0] == 'get':
                assert cache[op[1]] == ref[op[1]], f"Get mismatch on {op[1]}"
            elif op[0] == 'popitem':
                key, val = cache.popitem()
                rkey, rval = ref.popitem()
                assert key == rkey, f"Popitem key mismatch: got {key}, expected {rkey}"
                assert val == rval, f"Popitem value mismatch: got {val}, expected {rval}"

        assert len(cache) == len(ref) == 0

    def test_mru_contains_agrees_with_iter(self):
        """Test that 'in' operator agrees with iteration."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']

        for key in cache:
            assert key in cache

        # Keys not in cache should not iterate
        for key in ['a', 'b', 'c']:
            if key not in cache:
                found = False
                for k in cache:
                    if k == key:
                        found = True
                        break
                assert not found, f"{key} should not be in cache but was found in iteration"

    def test_len_agrees_with_actual_count(self):
        """Test that len() agrees with actual element count."""
        cache = MRUCache(maxsize=10)
        for i in range(15):
            cache[f'item{i}'] = i
        assert len(cache) == 10

        # Remove some items
        for _ in range(5):
            cache.popitem()
        assert len(cache) == 5

    def test_getitem_in_agrees(self):
        """Test that 'k in cache' agrees with being able to get the key."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3

        for key in ['a', 'b', 'c']:
            in_cache = key in cache
            try:
                _ = cache[key]
                can_get = True
            except KeyError:
                can_get = False
            assert in_cache == can_get, f"'{key}' in cache ({in_cache}) != can get ({can_get})"

    def test_setdefault_consistency(self):
        """Test setdefault behavior with MRU ordering."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        result = cache.setdefault('b', 2)
        assert result == 2
        assert 'b' in cache
        # After setdefault, 'b' should be most recently used
        _ = cache.popitem()
        assert 'b' in cache
        assert 'a' not in cache


class TestMRUCacheBoundaryValues:
    def test_maxsize_zero(self):
        """Test behavior with maxsize=0 (edge case)."""
        cache = MRUCache(maxsize=0)
        with pytest.raises(ValueError):
            cache['a'] = 1

    def test_maxsize_one(self):
        """Test behavior with maxsize=1."""
        cache = MRUCache(maxsize=1)
        cache['a'] = 1
        assert len(cache) == 1
        cache['b'] = 2
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_many_items_large_maxsize(self):
        """Test with many items and large maxsize."""
        cache = MRUCache(maxsize=1000)
        for i in range(1000):
            cache[str(i)] = i
        assert len(cache) == 1000

        # Add one more, should evict '0'
        cache['999'] = 999
        assert len(cache) == 1000
        assert '0' not in cache
        assert '999' in cache
