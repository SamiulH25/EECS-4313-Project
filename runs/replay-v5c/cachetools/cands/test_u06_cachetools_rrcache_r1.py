from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import random

from cachetools import RRCache


def make_reference(maxsize):
    """Reference implementation of RR cache behavior using a dict and list."""
    ref = {}
    keys_list = []
    
    def choice():
        if not keys_list:
            raise IndexError("list index out of range")
        return random.choice(keys_list)
    
    def popitem():
        try:
            key = choice()
        except IndexError:
            raise KeyError("RRCache is empty") from None
        value = ref.pop(key)
        keys_list.remove(key)
        return (key, value)
    
    def __getitem__(k):
        return ref[k]
    
    def __setitem__(k, v):
        ref[k] = v
        if k not in keys_list:
            keys_list.append(k)
    
    def __delitem__(k):
        del ref[k]
        keys_list.remove(k)
    
    def __iter__():
        yield from ref
    
    def __len__():
        return len(ref)
    
    def get(k, default=None):
        return ref.get(k, default)
    
    def contains(k):
        return k in ref
    
    return {
        'ref': ref,
        'keys_list': keys_list,
        'choice': choice,
        'popitem': popitem,
        '__getitem__': __getitem__,
        '__setitem__': __setitem__,
        '__delitem__': __delitem__,
        '__iter__': __iter__,
        '__len__': __len__,
        'get': get,
        'contains': contains
    }


class TestRRCacheInit:
    def test_default_choice(self):
        cache = RRCache(maxsize=5)
        assert cache.choice == random.choice

    def test_custom_choice_function(self):
        custom_choice = lambda lst: lst[0] if lst else None
        cache = RRCache(maxsize=5, choice=custom_choice)
        assert cache.choice == custom_choice

    def test_maxsize_zero_empty_cache(self):
        cache = RRCache(maxsize=0)
        assert len(cache) == 0

    def test_maxsize_one(self):
        cache = RRCache(maxsize=1)
        assert len(cache) == 0
        cache['a'] = 1
        assert len(cache) == 1


class TestRRCachePopitemEmpty:
    def test_popitem_on_empty_raises_keyerror(self):
        cache = RRCache(maxsize=2)
        with pytest.raises(KeyError, match="RRCache is empty"):
            cache.popitem()

    def test_popitem_on_empty_with_custom_choice(self):
        cache = RRCache(maxsize=2, choice=lambda x: x[0])
        with pytest.raises(KeyError, match="RRCache is empty"):
            cache.popitem()


class TestRRCachePopitemRandomness:
    @pytest.mark.parametrize('maxsize', [1, 2, 3, 5, 10])
    def test_popitem_removes_random_item(self, maxsize):
        cache = RRCache(maxsize=maxsize, choice=lambda lst: lst[-1])
        for i in range(10):
            cache[i] = i
        # With choice=lambda lst: lst[-1], we should always get the last inserted
        for _ in range(maxsize):
            key, value = cache.popitem()
            assert value == key
            assert key in cache or len(cache) == 0


class TestRRCacheBoundaryConditions:
    def test_set_and_contains_agree_at_boundary(self):
        cache = RRCache(maxsize=1)
        cache['a'] = 1
        assert ('a' in cache) == True
        assert cache.get('a') == 1

    def test_len_and_iter_agree_after_popitem(self):
        cache = RRCache(maxsize=5)
        for i in range(5):
            cache[i] = i
        assert len(cache) == 5
        cache.popitem()
        assert len(cache) == 4
        assert len(list(cache)) == 4

    def test_getitem_after_popitem_consistency(self):
        cache = RRCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _, _ = cache.popitem()
        assert cache['b'] == 2
        assert cache['c'] == 3


class TestRRCacheFullCacheEviction:
    def test_eviction_when_full(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == 2
        assert 'a' not in cache or 'c' in cache

    def test_eviction_preserves_remaining_items(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert 'b' in cache
        assert 'c' in cache


class TestRRCacheDifferentialModelBased:
    @given(st.integers(min_value=0, max_value=20),
           st.lists(st.integers(), min_size=1, max_size=10))
    def test_rr_cache_vs_reference_model(self, maxsize, insertions):
        random.seed(42)
        cache = RRCache(maxsize=maxsize, choice=random.choice)
        
        ref_data = make_reference(maxsize)
        random.seed(42)
        
        for key, value in insertions:
            cache[key] = value
            ref_data['__setitem__'](key, value)
            
            assert len(cache) == len(ref_data['ref'])
            for k in cache:
                assert cache[k] == ref_data['ref'][k]
            assert set(cache.keys()) == set(ref_data['ref'].keys())
    
    @given(st.lists(st.integers(), min_size=1, max_size=5))
    def test_multiple_popitem_sequence(self, insertions):
        random.seed(123)
        cache = RRCache(maxsize=3, choice=random.choice)
        
        for key, value in insertions:
            cache[key] = value
        
        popped_keys = []
        while len(cache) > 0:
            key, value = cache.popitem()
            popped_keys.append((key, value))
        
        # Verify all items were eventually removed
        assert len(popped_keys) == len(insertions)
        assert all(v == k for k, v in popped_keys)


class TestRRCacheCrossMethodConsistency:
    def test_contains_vs_getitem_at_boundary(self):
        cache = RRCache(maxsize=1)
        cache['x'] = 1
        reachable = False
        try:
            cache['x']
            reachable = True
        except KeyError:
            reachable = False
        assert ('x' in cache) == reachable

    def test_contains_vs_delitem_at_boundary(self):
        cache = RRCache(maxsize=1)
        cache['y'] = 1
        exists_before = 'y' in cache
        try:
            del cache['y']
            deleted_successfully = True
        except KeyError:
            deleted_successfully = False
        assert exists_before == True
        assert deleted_successfully == True
        assert 'y' not in cache

    def test_get_vs_contains_at_boundary(self):
        cache = RRCache(maxsize=1)
        cache['z'] = 100
        sentinel = object()
        get_result = cache.get('z', sentinel)
        contains_result = 'z' in cache
        assert get_result == 100
        assert contains_result == True

    def test_len_vs_list_len_at_boundary(self):
        cache = RRCache(maxsize=5)
        for i in range(5):
            cache[i] = i
        assert len(cache) == len(list(cache))
        cache.popitem()
        assert len(cache) == len(list(cache))


class TestRRCacheEquivalentCallForms:
    def test_default_choice_omitted_vs_explicit(self):
        cache1 = RRCache(maxsize=3)
        cache2 = RRCache(maxsize=3, choice=random.choice)
        assert cache1.choice == cache2.choice

    def test_popitem_return_type_consistency(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        result = cache.popitem()
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert result[0] in cache or len(cache) == 0
        assert result[1] == result[0]
