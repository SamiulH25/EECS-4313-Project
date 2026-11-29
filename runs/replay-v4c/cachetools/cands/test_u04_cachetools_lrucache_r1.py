from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache


class TestLRUCacheInit:
    def test_init_maxsize_zero(self):
        c = LRUCache(maxsize=0)
        assert len(c) == 0

    def test_init_maxsize_one(self):
        c = LRUCache(maxsize=1)
        assert len(c) == 0

    def test_init_default_getsizeof(self):
        c = LRUCache(maxsize=2)
        assert c.getsizeof(1) == 1


class TestLRUCacheSetItemGetItem:
    def test_setitem_basic(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        assert c['a'] == 1

    def test_setitem_updates_order(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        c['a'] = 10  # Should move 'a' to end (most recently used)
        c.popitem()  # Should evict 'b', not 'a'
        assert 'b' not in c
        assert 'a' in c

    def test_setitem_when_full_evicts_oldest(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3  # Evicts 'a'
        assert 'a' not in c
        assert 'b' in c
        assert 'c' in c

    def test_setitem_on_empty_cache(self):
        c = LRUCache(maxsize=2)
        c['x'] = 99
        assert c['x'] == 99
        assert len(c) == 1


class TestLRUCacheDeleteAndPop:
    def test_delitem_removes_and_updates_order(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        del c['a']
        c['c'] = 3  # Should evict 'b', not 'a' (already deleted)
        assert 'a' not in c
        assert 'b' not in c
        assert 'c' in c

    def test_popitem_returns_lru(self):
        c = LRUCache(maxsize=3)
        c['z'] = 1
        c['a'] = 2
        c['m'] = 3
        key, val = c.popitem()
        assert key == 'z'
        assert val == 1

    def test_popitem_empty_raises_keyerror(self):
        c = LRUCache(maxsize=2)
        with pytest.raises(KeyError, match="LRUCache is empty"):
            c.popitem()

    def test_popitem_updates_size(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        assert len(c) == 2
        c.popitem()
        assert len(c) == 1


class TestLRUCacheMissingKeyBehavior:
    def test_get_missing_key_raises(self):
        c = LRUCache(maxsize=2)
        with pytest.raises(KeyError):
            c['missing']

    def test_contains_false_for_missing(self):
        c = LRUCache(maxsize=2)
        assert 'missing' not in c

    def test_iter_only_existing_keys(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        keys = list(c)
        assert set(keys) == {'a', 'b'}


class TestLRUCacheCrossMethodConsistency:
    def test_get_contains_consistent(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        assert 'a' in c
        assert c.get('a') == 1
        assert c['a'] == 1

    def test_get_vs_item_access_update_order(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        c['a']  # Access 'a' via get
        c['c'] = 3  # Should evict 'b', not 'a'
        assert 'b' not in c
        assert 'a' in c

    def test_len_after_operations(self):
        c = LRUCache(maxsize=5)
        assert len(c) == 0
        c['a'] = 1
        assert len(c) == 1
        c['b'] = 2
        assert len(c) == 2
        del c['a']
        assert len(c) == 1
        c.popitem()
        assert len(c) == 0


class TestLRUCacheUpdateOrderWithAccesses:
    def test_multiple_gets_maintain_order(self):
        c = LRUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3
        _ = c['a']  # Move 'a' to end
        _ = c['b']  # Move 'b' to end
        c['d'] = 4  # Evicts 'c'
        assert 'c' not in c
        assert 'a' in c
        assert 'b' in c
        assert 'd' in c

    def test_setitem_also_updates_order(self):
        c = LRUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        c['a'] = 10  # Update value and move to end
        c['c'] = 3  # Should evict 'b'
        assert 'b' not in c
        assert 'a' in c
        assert 'c' in c
        assert c['a'] == 10


class TestLRUCacheBoundaryConditions:
    def test_maxsize_boundary_exact_fill(self):
        c = LRUCache(maxsize=5)
        for i in range(5):
            c[f'k{i}'] = i
        assert len(c) == 5

    def test_maxsize_boundary_exceed_by_one(self):
        c = LRUCache(maxsize=5)
        for i in range(5):
            c[f'k{i}'] = i
        c['extra'] = 6  # Triggers eviction
        assert len(c) == 5
        assert 'k0' not in c  # First inserted should be evicted

    def test_single_element_cache(self):
        c = LRUCache(maxsize=1)
        c['only'] = 42
        assert len(c) == 1
        assert c['only'] == 42
        c['other'] = 99
        assert len(c) == 1
        assert 'only' not in c
        assert 'other' in c


class TestLRUCacheRandomizedConsistency:
    @pytest.mark.parametrize("maxsize", [1, 2, 5, 10])
    def test_random_operations_match_reference(self, maxsize):
        import random
        cache = LRUCache(maxsize=maxsize)
        ref = {}
        order_ref = []
        
        ops = ['set', 'get', 'del', 'popitem']
        for _ in range(50):
            if not cache:
                continue
            
            op = random.choice(ops)
            
            if op == 'set':
                key = f"key_{random.randint(0, 100)}"
                val = random.randint(0, 100)
                cache[key] = val
                ref[key] = val
                order_ref.append(key)
                
            elif op == 'get':
                if ref:
                    key = random.choice(list(ref.keys()))
                    try:
                        _ = cache[key]
                        if key in ref:
                            order_ref.append(key)
                    except KeyError:
                        pass
                        
            elif op == 'del':
                if ref:
                    key = random.choice(list(ref.keys()))
                    if key in cache:
                        del cache[key]
                        del ref[key]
                        order_ref.remove(key)
                        
            elif op == 'popitem':
                if ref:
                    key, val = cache.popitem()
                    if key in ref:
                        del ref[key]
                        order_ref.remove(key)
        
        # Verify cache size matches reference
        assert len(cache) == len(ref)
        assert set(cache.keys()) == set(ref.keys())
        for k in cache:
            assert cache[k] == ref[k]
    
    @pytest.mark.parametrize("maxsize", [1, 3, 7])
    def test_insertion_order_preserved_in_eviction(self, maxsize):
        cache = LRUCache(maxsize=maxsize)
        evicted_order = []
        
        # Insert items
        for i in range(maxsize + 3):
            cache[f"k{i}"] = i
        
        # Now evict until empty
        while True:
            try:
                key, _ = cache.popitem()
                evicted_order.append(key)
            except KeyError:
                break
        
        # Last item inserted should be evicted first
        # First items inserted should be evicted last
        assert evicted_order[0] == f"k{maxsize+1}"  # Most recent before overfill
        assert evicted_order[-1] == f"k0"  # Oldest
