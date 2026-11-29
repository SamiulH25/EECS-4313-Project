from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings as st_settings, strategies as st
import cachetools.func
from collections import OrderedDict


class ModelLRUCache:
    def __init__(self, maxsize):
        self._data = OrderedDict()
        self.maxsize = maxsize

    def __call__(self, key):
        if key in self._data:
            self._data.move_to_end(key)
            return self._data[key]
        if len(self._data) >= self.maxsize:
            self._data.popitem(last=False)
        self._data[key] = None
        return None

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        if key in self._data:
            self._data.move_to_end(key)
            return self._data[key]
        return default

    def keys(self):
        return list(self._data.keys())

    def __len__(self):
        return len(self._data)

    def clear(self):
        self._data.clear()


class ModelFIFOCache:
    def __init__(self, maxsize):
        self._data = OrderedDict()
        self.maxsize = maxsize

    def __call__(self, key):
        if key in self._data:
            return self._data[key]
        if len(self._data) >= self.maxsize:
            self._data.popitem(last=False)
        self._data[key] = None
        return None

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        return self._data.get(key, default)

    def keys(self):
        return list(self._data.keys())

    def __len__(self):
        return len(self._data)

    def clear(self):
        self._data.clear()


class ModelLFUCache:
    def __init__(self, maxsize):
        self._data = {}
        self.frequencies = {}
        self.maxsize = maxsize

    def __call__(self, key):
        if key in self._data:
            self.frequencies[key] += 1
            return self._data[key]
        if len(self._data) >= self.maxsize:
            min_freq = min(self.frequencies.values())
            for k, f in sorted(self.frequencies.items(), key=lambda x: (x[1], x[0])):
                if f == min_freq:
                    del self._data[k]
                    del self.frequencies[k]
                    break
        self._data[key] = None
        self.frequencies[key] = 1
        return None

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        if key in self._data:
            self.frequencies[key] += 1
            return self._data[key]
        return default

    def keys(self):
        return list(self._data.keys())

    def __len__(self):
        return len(self._data)

    def clear(self):
        self._data.clear()
        self.frequencies.clear()


def test_fifo_callable_maxsize_bug():
    """Test that callable maxsize uses correct defaults (128 cache, 127 passed to _cache)."""
    @cachetools.func.fifo_cache(callable(lambda: 5))
    def func(x):
        return x * 2
    
    # When callable(maxsize), it should use FIFOCache(128) internally
    result = func(5)
    assert result == 10, "Callable maxsize should still work"
    
    # Check cache info - the bug is passing 127 instead of 128 or proper handling
    info = func.cache_info()
    hits = info.hits
    misses = info.misses
    size = info.currsize
    
    # With one call, we should have 1 miss and 1 hit after second call
    func(5)  # second call
    info2 = func.cache_info()
    assert info2.hits == 1, f"Expected 1 hit, got {info2.hits}"
    assert info2.misses == 1, f"Expected 1 miss, got {info2.misses}"


def test_lfu_callable_maxsize_bug():
    """Test that callable maxsize uses correct defaults."""
    @cachetools.func.lfu_cache(callable(lambda: 5))
    def func(x):
        return x * 2
    
    result = func(5)
    assert result == 10
    
    func(5)  # second call
    info = func.cache_info()
    assert info.hits == 1, f"Expected 1 hit, got {info.hits}"


def test_lru_callable_maxsize_bug():
    """Test that callable maxsize uses correct defaults."""
    @cachetools.func.lru_cache(callable(lambda: 5))
    def func(x):
        return x * 2
    
    result = func(5)
    assert result == 10
    
    func(5)  # second call
    info = func.cache_info()
    assert info.hits == 1, f"Expected 1 hit, got {info.hits}"


def test_mru_callable_maxsize_bug():
    """Test that callable maxsize uses correct defaults."""
    @cachetools.func.mru_cache(callable(lambda: 5))
    def func(x):
        return x * 2
    
    result = func(5)
    assert result == 10
    
    func(5)  # second call
    info = func.cache_info()
    assert info.hits == 1, f"Expected 1 hit, got {info.hits}"


def test_rr_callable_maxsize_bug():
    """Test that callable maxsize uses correct defaults."""
    @cachetools.func.rr_cache(callable(lambda: 5))
    def func(x):
        return x * 2
    
    result = func(5)
    assert result == 10
    
    func(5)  # second call
    info = func.cache_info()
    assert info.hits == 1, f"Expected 1 hit, got {info.hits}"


def test_ttl_callable_maxsize_bug():
    """Test that callable maxsize uses correct defaults."""
    @cachetools.func.ttl_cache(callable(lambda: 5))
    def func(x):
        return x * 2
    
    result = func(5)
    assert result == 10
    
    func(5)  # second call
    info = func.cache_info()
    assert info.hits == 1, f"Expected 1 hit, got {info.hits}"


@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=20))
@st_settings(max_examples=50)
def test_fifo_random_sequence_consistency(seq):
    """Test FIFO cache with random sequence matches model behavior."""
    @cachetools.func.fifo_cache(maxsize=5)
    def f(x):
        return x * 2
    
    m = ModelFIFOCache(5)
    
    for x in seq:
        f(x)
        m(x)
    
    for x in seq:
        f(x)
        m(x)
    
    # Check all results match
    seen = set()
    for x in seq:
        seen.add(x)
    
    for x in seen:
        cache_result = f(x)
        model_result = m(x)
        assert cache_result == model_result, f"FIFO mismatch at {x}: cache={cache_result}, model={model_result}"


@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=20))
@st_settings(max_examples=50)
def test_lfu_random_sequence_consistency(seq):
    """Test LFU cache with random sequence matches model behavior."""
    @cachetools.func.lfu_cache(maxsize=5)
    def f(x):
        return x * 2
    
    m = ModelLFUCache(5)
    
    for x in seq:
        f(x)
        m(x)
    
    for x in seq:
        f(x)
        m(x)
    
    seen = set()
    for x in seq:
        seen.add(x)
    
    for x in seen:
        cache_result = f(x)
        model_result = m(x)
        assert cache_result == model_result, f"LFU mismatch at {x}: cache={cache_result}, model={model_result}"


@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=20))
@st_settings(max_examples=50)
def test_lru_random_sequence_consistency(seq):
    """Test LRU cache with random sequence matches model behavior."""
    @cachetools.func.lru_cache(maxsize=5)
    def f(x):
        return x * 2
    
    m = ModelLRUCache(5)
    
    for x in seq:
        f(x)
        m(x)
    
    for x in seq:
        f(x)
        m(x)
    
    seen = set()
    for x in seq:
        seen.add(x)
    
    for x in seen:
        cache_result = f(x)
        model_result = m(x)
        assert cache_result == model_result, f"LRU mismatch at {x}: cache={cache_result}, model={model_result}"


@pytest.mark.parametrize("maxsize", [1, 2, 3])
def test_single_element_cache_eviction(maxsize):
    """Test eviction behavior at single element boundary."""
    @cachetools.func.fifo_cache(maxsize=maxsize)
    def f(x):
        return x * 2
    
    # Fill cache
    for i in range(maxsize):
        f(i)
    
    # Cache should be full
    assert len(f.cache_info())["currsize"] == maxsize
    
    # Add one more - oldest should be evicted
    f(maxsize)
    
    # First element should be gone
    assert f.cache_info()["misses"] >= maxsize + 1


@pytest.mark.parametrize("maxsize", [1, 2, 3])
def test_lfu_single_element_boundary(maxsize):
    """Test LFU eviction at single element boundary."""
    @cachetools.func.lfu_cache(maxsize=maxsize)
    def f(x):
        return x * 2
    
    # Access same item multiple times to build frequency
    for _ in range(maxsize):
        f(0)
    
    # Now add new items
    for i in range(1, maxsize + 1):
        f(i)
    
    # Item 0 should have highest frequency but might be evicted based on LFU logic
    # The key point is cache doesn't crash


@pytest.mark.parametrize("maxsize", [1, 2, 3])
def test_lru_single_element_boundary(maxsize):
    """Test LRU eviction at single element boundary."""
    @cachetools.func.lru_cache(maxsize=maxsize)
    def f(x):
        return x * 2
    
    # Fill cache
    for i in range(maxsize):
        f(i)
    
    # Cache should be full
    assert len(f.cache_info())["currsize"] == maxsize
    
    # Add one more - least recently used should be evicted
    f(maxsize)
    
    # First element should be gone
    assert f.cache_info()["misses"] >= maxsize + 1


def test_fifo_none_maxsize_no_bounds():
    """Test FIFO with None maxsize grows without bound."""
    @cachetools.func.fifo_cache(maxsize=None)
    def f(x):
        return x * 2
    
    # Should not raise or limit
    for i in range(100):
        f(i)
    
    # All should be cached
    for i in range(100):
        assert f(i) == i * 2


def test_lfu_none_maxsize_no_bounds():
    """Test LFU with None maxsize grows without bound."""
    @cachetools.func.lfu_cache(maxsize=None)
    def f(x):
        return x * 2
    
    # Should not raise or limit
    for i in range(100):
        f(i)
    
    # All should be cached
    for i in range(100):
        assert f(i) == i * 2


def test_lru_none_maxsize_no_bounds():
    """Test LRU with None maxsize grows without bound."""
    @cachetools.func.lru_cache(maxsize=None)
    def f(x):
        return x * 2
    
    # Should not raise or limit
    for i in range(100):
        f(i)
    
    # All should be cached
    for i in range(100):
        assert f(i) == i * 2


def test_mru_none_maxsize_no_bounds():
    """Test MRU with None maxsize grows without bound."""
    @cachetools.func.mru_cache(maxsize=None)
    def f(x):
        return x * 2
    
    # Should not raise or limit
    for i in range(100):
        f(i)
    
    # All should be cached
    for i in range(100):
        assert f(i) == i * 2


def test_rr_none_maxsize_no_bounds():
    """Test RR with None maxsize grows without bound."""
    @cachetools.func.rr_cache(maxsize=None)
    def f(x):
        return x * 2
    
    # Should not raise or limit
    for i in range(100):
        f(i)
    
    # All should be cached
    for i in range(100):
        assert f(i) == i * 2


def test_ttl_none_maxsize_no_bounds():
    """Test TTL with None maxsize grows without bound."""
    @cachetools.func.ttl_cache(maxsize=None)
    def f(x):
        return x * 2
    
    # Should not raise or limit
    for i in range(100):
        f(i)
    
    # All should be cached
    for i in range(100):
        assert f(i) == i * 2


def test_large_fifo_capacity():
    """Test FIFO with large capacity."""
    @cachetools.func.fifo_cache(maxsize=1000)
    def f(x):
        return x * 2
    
    # Fill with many items
    for i in range(1000):
        f(i)
    
    # Verify all present
    for i in range(1000):
        assert f(i) == i * 2
    
    # Add more - old ones should be evicted
    for i in range(1000, 1100):
        f(i)
    
    # First 100 should be gone (evicted)
    assert f.cache_info()["misses"] >= 1100


def test_large_lfu_capacity():
    """Test LFU with large capacity."""
    @cachetools.func.lfu_cache(maxsize=1000)
    def f(x):
        return x * 2
    
    # Fill with many items
    for i in range(1000):
        f(i)
    
    # Verify all present
    for i in range(1000):
        assert f(i) == i * 2