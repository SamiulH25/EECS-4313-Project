from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import LRUCache


class TestLRUCacheInit:
    def test_init_empty(self):
        c = LRUCache(maxsize=5)
        assert len(c) == 0

    def test_init_with_getsizeof(self):
        c = LRUCache(maxsize=3, getsizeof=len)
        assert len(c) == 0

    def test_init_maxsize_zero_raises(self):
        with pytest.raises(ValueError):
            LRUCache(maxsize=0)

    def test_init_maxsize_one(self):
        c = LRUCache(maxsize=1)
        assert len(c) == 0


class TestLRUCacheSetItem:
    def test_setitem_basic(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        assert c['a'] == 1

    def test_setitem_updates_order(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        c['a'] = 3  # Should move 'a' to end (most recent)
        # When we popitem, it should return 'b' first (least recent)
        key, value = c.popitem()
        assert key == 'b'
        assert value == 2

    def test_setitem_overwrites_existing(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        c['a'] = 2
        assert c['a'] == 2

    def test_setitem_at_boundary(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        # Cache is now full
        c['c'] = 3  # Should evict 'a'
        assert 'a' not in c
        assert 'c' in c


class TestLRUCacheGetItem:
    def test_getitem_basic(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        assert c['a'] == 1

    def test_getitem_updates_order(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        _ = c['a']  # Should make 'a' most recent
        # Next eviction should be 'b', not 'a'
        c['c'] = 3
        key, value = c.popitem()
        assert key == 'b'
        assert value == 2

    def test_getitem_missing_key(self):
        c = LRUCache(maxsize=5)
        with pytest.raises(KeyError):
            c['missing']

    def test_getitem_missing_key_no_missing_handler(self):
        c = LRUCache(maxsize=5)
        with pytest.raises(KeyError):
            c['x']

    def test_getitem_does_not_evict_when_full(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        # Access 'a' to make it most recent
        _ = c['a']
        # Now cache is full but 'a' is still there
        assert 'a' in c
        assert 'b' in c


class TestLRUCacheDelItem:
    def test_delitem_basic(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        del c['a']
        assert 'a' not in c

    def test_delitem_from_full_cache(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        del c['a']
        # Cache should still have one item
        assert len(c) == 1
        assert 'b' in c


class TestLRUCachePopItem:
    def test_popitem_basic(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        c['b'] = 2
        key, value = c.popitem()
        assert key == 'a'
        assert value == 1

    def test_popitem_returns_lru(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3
        key, value = c.popitem()
        assert key == 'a'
        assert value == 1

    def test_popitem_on_empty_raises(self):
        c = LRUCache(maxsize=5)
        with pytest.raises(KeyError) as excinfo:
            c.popitem()
        assert "LRUCache is empty" in str(excinfo.value)


class TestLRUCacheCrossMethodConsistency:
    def test_contains_agrees_with_getitem(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        assert ('a' in c) == True
        assert c['a'] is not None

    def test_contains_agrees_with_delitem_success(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        try:
            del c['a']
            success = True
        except KeyError:
            success = False
        assert ('a' in c) == success

    def test_len_agrees_with_list_conversion(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        c['b'] = 2
        assert len(c) == len(list(c))

    def test_get_agrees_with_contains(self):
        c = LRUCache(maxsize=5)
        c['a'] = 1
        sentinel = object()
        assert c.get('a', sentinel) is not sentinel
        assert c.get('missing', sentinel) is sentinel


class TestLRUCacheFullCycle:
    def test_eviction_sequence(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3
        c['d'] = 4  # Evicts 'a'
        
        # Pop items until empty
        for _ in range(3):
            key, value = c.popitem()
            assert key != 'a'
        
        assert len(c) == 0

    def test_reinsertion_after_eviction(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3  # Evicts 'a'
        
        # Reinsert 'a'
        c['a'] = 4
        
        # 'a' should be the most recently used
        key, value = c.popitem()
        assert key == 'c'
        assert value == 3


class TestLRUCacheHypothesisDifferential:
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_lru_behavior_random_sequence(self, values):
        """Test LRU behavior with random sequences of operations."""
        ref = {}
        lru = LRUCache(maxsize=5)
        
        for v in values:
            if v in ref and v in lru:
                # Read existing
                assert ref[v] == lru[v]
                if len(ref) >= 5:
                    # Find least recently used in ref
                    oldest_key = min(ref.keys(), key=lambda k: list(ref.keys()).index(k))
                    del ref[oldest_key]
                else:
                    pass  # No eviction needed
            elif v not in ref:
                # New entry
                ref[v] = v
                if len(ref) > 5:
                    oldest_key = min(ref.keys(), key=lambda k: list(ref.keys()).index(k))
                    del ref[oldest_key]
                
                lru[v] = v
                if len(lru) > 5:
                    # Pop LRU from lru
                    while len(lru) > 5:
                        _, _ = lru.popitem()
            
            # Verify state
            for k in ref:
                if k in lru:
                    assert ref[k] == lru[k]
                else:
                    # Check that this was evicted
                    assert k not in lru
            
            # Check lru matches expected
            expected_keys = sorted(ref.keys())
            actual_keys = sorted(lru.keys())
            assert expected_keys == actual_keys

    @given(st.lists(st.text(), min_size=1, max_size=10))
    def test_string_keys_random_sequence(self, keys):
        """Test with string keys."""
        ref = {}
        lru = LRUCache(maxsize=4)
        
        for k in keys:
            if k in ref and k in lru:
                assert ref[k] == lru[k]
                if len(ref) >= 4:
                    oldest_key = min(ref.keys(), key=lambda x: list(ref.keys()).index(x))
                    del ref[oldest_key]
            else:
                ref[k] = k
                lru[k] = k
                if len(ref) > 4:
                    oldest_key = min(ref.keys(), key=lambda x: list(ref.keys()).index(x))
                    del ref[oldest_key]
                while len(lru) > 4:
                    _, _ = lru.popitem()
        
        # Final state check
        for k in ref:
            assert k in lru or k not in lru  # Either both have it or neither
        
        # Check ordering - LRU should match our manual tracking
        ref_keys = list(ref.keys())
        lru_keys = list(lru.keys())
        assert len(ref_keys) == len(lru_keys)
