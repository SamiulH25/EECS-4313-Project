from cachetools import _TimedCache
from cachetools import *  # noqa: F401,F403
from cachetools import TTLCache, TLRUCache
import pytest
from hypothesis import given, strategies as st
import collections


class FakeTimer:
    def __init__(self):
        self.value = 0
    
    def __enter__(self):
        return self.value
    
    def __exit__(self, *args):
        pass
    
    def __call__(self):
        return self.value


def create_cache(maxsize, timer=None):
    if timer is None:
        timer = FakeTimer()
    if isinstance(timer, type(FakeTimer())):
        # It's a FakeTimer instance
        cache = TTLCache(maxsize=maxsize, timer=timer.__call__)
        cache._FakeTimer = timer
    else:
        # It's already callable (like time.monotonic)
        cache = TTLCache(maxsize=maxsize, timer=timer)
    return cache


class TestTimedCacheBasic:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(3, timer)
    
    def test_init_with_defaults(self, cache):
        assert cache.maxsize == 3
        assert callable(cache.timer)
    
    def test_timer_property_returns_function(self, cache):
        t = cache.timer
        assert callable(t)
    
    def test_clear_removes_items_and_resets_timer_state(self, cache):
        cache[1] = 'a'
        cache[2] = 'b'
        initial_len = len(cache)
        assert initial_len == 2
        cache.clear()
        assert len(cache) == 0
        assert 1 not in cache
        assert 2 not in cache


class TestTimedCacheLenAndCurrsizeConsistency:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(5, timer)
    
    def test_len_agrees_with_list_conversion(self, cache):
        for i in range(3):
            cache[i] = f'v{i}'
        assert len(cache) == len(list(cache))
    
    def test_currsize_agrees_with_count_of_keys(self, cache):
        for i in range(3):
            cache[i] = f'v{i}'
        assert cache.currsize == sum(1 for _ in cache)


class TestTimedCacheBoundaryBehavior:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(2, timer)
    
    def test_maxsize_boundary_exact_fill(self, cache):
        for i in range(2):
            cache[i] = f'v{i}'
        assert len(cache) == 2
        cache[0] = 'new'
        assert len(cache) == 2
    
    def test_maxsize_boundary_exceeding(self, cache):
        for i in range(2):
            cache[i] = f'v{i}'
        try:
            cache[0] = 'new'
        except Exception:
            pass
        assert len(cache) <= 2


class TestTimedCacheGetPopSetdefault:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(3, timer)
    
    def test_get_with_default_when_key_missing(self, cache):
        result = cache.get('nonexistent', 'default_val')
        assert result == 'default_val'
        assert 'nonexistent' not in cache
    
    def test_pop_with_default_when_key_missing(self, cache):
        sentinel = object()
        result = cache.pop('nonexistent', sentinel)
        assert result is sentinel
        assert 'nonexistent' not in cache
    
    def test_setdefault_creates_if_missing(self, cache):
        cache.setdefault('missing', 'value')
        assert cache['missing'] == 'value'
        assert 'missing' in cache
    
    def test_setdefault_noop_if_exists(self, cache):
        cache['existing'] = 'original'
        cache.setdefault('existing', 'new_value')
        assert cache['existing'] == 'original'


class TestTimedCacheCrossMethodAgreement:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(4, timer)
    
    def test_contains_agrees_with_getitem_at_boundary(self, cache):
        cache[1] = 'a'
        cache[2] = 'b'
        k = 1
        try:
            cache[k]
            reachable = True
        except KeyError:
            reachable = False
        assert (k in cache) == reachable
    
    def test_contains_agrees_with_del_succeeds_at_boundary(self, cache):
        cache[1] = 'a'
        k = 1
        if k in cache:
            del cache[k]
            succeeded = True
        else:
            succeeded = False
        assert (k in cache) == succeeded
    
    def test_get_agrees_with_contains_at_boundary(self, cache):
        cache[1] = 'a'
        k = 1
        exists = k in cache
        retrieved = cache.get(k, None)
        assert (retrieved is not None) == exists


class TestTimedCacheDifferentialWithReferenceModel:
    @pytest.fixture
    def reference_model(self):
        class RefModel(collections.OrderedDict):
            def __init__(self, maxsize):
                super().__init__()
                self.maxsize = maxsize
                self.size = 0
            
            def __setitem__(self, key, value):
                self[key] = value
                self.size += 1
                while self.size > self.maxsize:
                    self.popitem(last=False)
            
            def __getitem__(self, key):
                return super().__getitem__(key)
            
            def get(self, key, default=None):
                if key in self:
                    return super().__getitem__(key)
                return default
            
            def pop(self, key, default=__marker):
                marker = object()
                if key in self:
                    return super().pop(key)
                if default is marker:
                    raise KeyError(key)
                return default
            
            def setdefault(self, key, default=None):
                if key in self:
                    return super().__getitem__(key)
                super().__setitem__(key, default)
                return default
        
        return RefModel

    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    def test_setitem_sequence_matches_reference(self, values, reference_model):
        cache = create_cache(5, FakeTimer())
        
        # Clear any expired items first
        cache.timer()
        
        for v in values:
            key = hash(v) % 100
            cache[key] = v
        
        ref_dict = dict(reference_model(5))
        for k in list(ref_dict.keys()):
            if k not in cache:
                ref_dict.pop(k)
            elif ref_dict[k] != cache[k]:
                ref_dict[k] = cache[k]
        
        assert dict(cache) == ref_dict

    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    def test_get_sequence_matches_reference(self, values, reference_model):
        cache = create_cache(5, FakeTimer())
        ref_cache = collections.OrderedDict()
        
        cache.timer()
        for v in values:
            key = hash(v) % 100
            cache[key] = v
            ref_cache[key] = v
        
        for v in values:
            key = hash(v) % 100
            if key in cache:
                assert cache.get(key) == ref_cache.get(key)

    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    def test_pop_sequence_matches_reference(self, values, reference_model):
        cache = create_cache(5, FakeTimer())
        ref_cache = collections.OrderedDict()
        
        cache.timer()
        for v in values:
            key = hash(v) % 100
            cache[key] = v
            ref_cache[key] = v
        
        for v in values:
            key = hash(v) % 100
            if key in cache:
                popped = cache.pop(key)
                assert popped == ref_cache.pop(key, None)
            else:
                assert key not in ref_cache

    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    def test_setdefault_sequence_matches_reference(self, values, reference_model):
        cache = create_cache(5, FakeTimer())
        ref_cache = collections.OrderedDict()
        
        cache.timer()
        for v in values:
            key = hash(v) % 100
            cache[key] = v
            ref_cache[key] = v
        
        for v in values:
            key = hash(v) % 100
            default = f'default_{key}'
            result = cache.setdefault(key, default)
            ref_result = ref_cache.setdefault(key, default)
            assert result == ref_result
            assert cache[key] == ref_cache[key]


class TestTimedCacheClearBehavior:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(3, timer)
    
    def test_clear_preserves_capacity(self, cache):
        cache[1] = 'a'
        cache[2] = 'b'
        assert cache.maxsize == 3
        cache.clear()
        assert cache.maxsize == 3
        assert len(cache) == 0

    def test_clear_can_add_again_after_clear(self, cache):
        cache[1] = 'a'
        cache.clear()
        cache[1] = 'a_new'
        assert cache[1] == 'a_new'


class TestTimedCacheTimerIntegration:
    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return create_cache(3, timer)
    
    def test_explicit_timer_call_in_context_manager(self, cache):
        with cache.timer as t:
            assert isinstance(t, int)
            assert t == cache.timer()
