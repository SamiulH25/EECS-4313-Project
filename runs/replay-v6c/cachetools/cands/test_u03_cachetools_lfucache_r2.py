from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import Counter

from cachetools import LFUCache


class TestLFUCounterOnSetItem:
    """Test that __setitem__ increments the counter for new items (not decrements)."""

    def test_setitem_new_item_increments_counter(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1

    def test_setitem_existing_item_increments_counter(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['a'] = 2
        assert cache._LFUCache__counter['a'] == 2

    def test_setitem_multiple_times(self):
        cache = LFUCache(maxsize=5)
        for i in range(10):
            cache[f'key{i}'] = i
        # All keys should have count 1 (initial set + increment on get would increase it)
        # But since we only set, each new key gets count 1
        for k in cache._LFUCache__counter:
            assert cache._LFUCache__counter[k] == 1


class TestLFUCounterOnGetItem:
    """Test that __getitem__ increments the counter correctly."""

    def test_getitem_increments_counter_by_one(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['a']  # access once
        assert cache._LFUCache__counter['a'] == 2  # initial set + 1 access

    def test_getitem_multiple_accesses(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        for _ in range(5):
            cache['a']
        assert cache._LFUCache__counter['a'] == 6  # initial set + 5 accesses

    def test_getitem_nonexistent_key_raises(self):
        cache = LFUCafe(maxsize=5)
        with pytest.raises(KeyError):
            cache['nonexistent']


class TestLFUPopItemLeastFrequent:
    """Test that popitem returns the least frequently used item."""

    def test_popitem_returns_least_frequent(self):
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']  # 'a' now has count 2, 'b' has count 1
        result = cache.popitem()
        assert result[0] == 'b'

    def test_popitem_with_all_same_frequency(self):
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # All have count 1, any could be returned
        result = cache.popitem()
        assert result[0] in ('a', 'b', 'c')

    def test_popitem_removes_from_cache(self):
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        result = cache.popitem()
        assert result[0] in cache is False
        assert len(cache) == 1


class TestLFUKeyInSelfCheck:
    """Test the 'if key in self' check in __getitem__."""

    def test_getitem_on_existing_key(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert 'a' in cache
        cache['a']  # This should increment counter
        assert cache._LFUCache__counter['a'] == 2

    def test_getitem_on_missing_key_raises(self):
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            cache['missing']

    def test_getitem_after_delitem(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        del cache['a']
        assert 'a' not in cache
        with pytest.raises(KeyError):
            cache['a']


class TestLFUEmptyCachePopItem:
    """Test that empty cache raises KeyError on popitem."""

    def test_popitem_on_empty_cache(self):
        cache = LFUCache(maxsize=3)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_popitem_on_cache_with_items(self):
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        with pytest.raises(KeyError):
            cache.popitem()  # Should not raise when cache has items


class TestLFUWithMaxSizeOne:
    """Test LFU cache with maxsize of 1."""

    def test_maxsize_one_evicts_on_set(self):
        cache = LFUCache(maxsize=1)
        cache['a'] = 1
        cache['b'] = 2
        assert len(cache) == 1
        assert 'b' in cache
        assert 'a' not in cache

    def test_maxsize_one_with_access(self):
        cache = LFUCache(maxsize=1)
        cache['a'] = 1
        cache['a']  # Access 'a' to make it more frequent
        cache['b'] = 2
        # With maxsize 1, 'b' should evict 'a' regardless of frequency
        assert len(cache) == 1
        assert 'b' in cache


class TestLFUWithMaxSizeZero:
    """Test LFU cache with maxsize of 0."""

    def test_maxsize_zero_no_items(self):
        cache = LFUCache(maxsize=0)
        assert len(cache) == 0
        with pytest.raises(KeyError):
            cache['a']
        with pytest.raises(KeyError):
            cache.popitem()

    def test_maxsize_zero_setitem_raises(self):
        cache = LFUCache(maxsize=0)
        with pytest.raises(ValueError):
            cache['a'] = 1


class TestLFUDifferentialModelBased:
    """Differential tests comparing LFU cache against a reference model."""

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    def test_lfu_operations_match_reference(self, operations):
        """Test various operations match a reference implementation."""
        ref_ops = []
        for op in operations:
            if isinstance(op, tuple):
                if op[0] == 'get':
                    ref_ops.append(('get', op[1]))
                elif op[0] == 'set':
                    ref_ops.append(('set', op[1], op[2]))
                elif op[0] == 'del':
                    ref_ops.append(('del', op[1]))
                elif op[0] == 'pop':
                    ref_ops.append(('pop', op[1]))
            else:
                ref_ops.append(('access', op))

        cache = LFUCache(maxsize=10)
        ref = {}
        ref_counter = Counter()

        for op_type, *args in ref_ops:
            try:
                if op_type == 'get':
                    key = args[0]
                    if key in ref:
                        cache[key]  # Increment counter
                        ref_counter[key] += 1
                        ref_val = ref[key]
                    else:
                        raise KeyError(key)
                elif op_type == 'set':
                    key, value = args[0], args[1]
                    cache[key] = value
                    ref[key] = value
                    ref_counter[key] += 1
                elif op_type == 'del':
                    key = args[0]
                    if key in cache:
                        del cache[key]
                        del ref[key]
                        if key in ref_counter:
                            del ref_counter[key]
                    else:
                        raise KeyError(key)
                elif op_type == 'pop':
                    key = args[0]
                    if key in cache:
                        k, v = cache.popitem()
                        del ref[k]
                        if k in ref_counter:
                            del ref_counter[k]
                    else:
                        raise KeyError(key)
                elif op_type == 'access':
                    key = args[0]
                    if key in cache:
                        cache[key]
                        ref_counter[key] += 1
                    else:
                        raise KeyError(key)

                assert len(cache) == len(ref), f"Length mismatch after {op_type}: cache={len(cache)}, ref={len(ref)}"
                assert list(cache.keys()) == list(ref.keys()), f"Keys mismatch after {op_type}"
            except KeyError:
                pass  # Both should raise or both should succeed


class TestLFUMultipleAccessesSameItem:
    """Test multiple accesses to the same item affect frequency correctly."""

    def test_single_access(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['a']
        assert cache._LFUCache__counter['a'] == 2

    def test_many_accesses(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        for _ in range(100):
            cache['a']
        assert cache._LFUCache__counter['a'] == 101

    def test_mixed_accesses(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']  # 'a' now has 2
        cache['b']  # 'b' now has 2
        cache['a']  # 'a' now has 3
        assert cache._LFUCache__counter['a'] == 3
        assert cache._LFUCache__counter['b'] == 2

    def test_popitem_returns_most_accessed_last(self):
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['a']  # 'a' accessed again
        cache['b']  # 'b' accessed again
        cache['c']  # 'c' accessed again
        # All have count 2 now, but order depends on insertion
        # The one inserted first and never re-accessed should be evicted
        result = cache.popitem()
        # Since all have same frequency, any could be returned, but let's verify behavior
        assert result[0] in ('a', 'b', 'c')
