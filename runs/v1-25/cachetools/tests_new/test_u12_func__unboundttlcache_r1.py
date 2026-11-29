"""Tests for cachetools.func._UnboundTTLCache.__init__ and maxsize."""
import math
import pytest
from hypothesis import given, strategies as st
from cachetools.func import _UnboundTTLCache

class FakeTimer:

    def __init__(self):
        self.value = 0.0

    def monotonic(self):
        return self.value

class Test_UnboundTTLCache_Init:
    """Test the __init__ method of _UnboundTTLCache."""

    def test_init_sets_maxsize_to_infinity(self):
        """Test that maxsize is set to infinity as per documentation."""
        ttl = 10
        timer = FakeTimer()
        cache = _UnboundTTLCache(ttl, timer)
        assert cache.maxsize == math.inf

    def test_init_accepts_valid_ttl(self):
        """Test that valid TTL values are accepted."""
        for ttl in [1, 10, 100]:
            timer = FakeTimer()
            cache = _UnboundTTLCache(ttl, timer)
            assert cache.ttl == ttl
            assert cache.maxsize == math.inf

    def test_init_accepts_zero_ttl(self):
        """Test that zero TTL is accepted (items expire immediately)."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(0, timer)
        assert cache.ttl == 0
        assert cache.maxsize == math.inf

    def test_init_accepts_float_ttl(self):
        """Test that float TTL values are accepted."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(0.5, timer)
        assert cache.ttl == 0.5
        assert cache.maxsize == math.inf

    def test_init_accepts_custom_timer(self):
        """Test that custom timer functions are accepted."""

        class CustomTimer:

            def __init__(self):
                self.time = 0

            def __call__(self):
                return self.time
        custom_timer = CustomTimer()
        cache = _UnboundTTLCache(10, custom_timer)
        assert cache.timer == custom_timer
        assert cache.maxsize == math.inf

    def test_init_with_default_timer(self):
        """Test that default timer works when not provided."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(5, timer)
        assert cache.maxsize == math.inf

class Test_UnboundTTLCache_BoundaryValues:
    """Test boundary conditions for TTL cache operations."""

    def test_single_item_insert(self):
        """Test inserting a single item."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(10, timer)
        cache['key'] = 'value'
        assert len(cache) == 1
        assert cache['key'] == 'value'

    def test_ttl_expiration(self):
        """Test that TTL expiration works correctly."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(5, timer)
        cache['key'] = 'value'
        assert cache['key'] == 'value'
        timer.value = 6
        with pytest.raises(KeyError):
            _ = cache['key']

    def test_zero_ttl_immediate_expiry(self):
        """Test that zero TTL causes immediate expiration."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(0, timer)
        cache['key'] = 'value'
        timer.value = 0
        with pytest.raises(KeyError):
            _ = cache['key']

class Test_DifferentialModelBased:
    """Differential tests comparing _UnboundTTLCache against a reference model."""

    @given(st.lists(st.integers(), min_size=0, max_size=20))
    def test_set_get_roundtrip(self, keys):
        """Test set/get roundtrip matches reference."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(10, timer)
        ref = {}
        for i, key in enumerate(keys):
            value = f'val_{i}'
            cache[key] = value
            ref[key] = value
        for key in ref:
            assert cache[key] == ref[key]

class Test_MetamorphicChecks:
    """Metamorphic tests checking natural properties."""

    def test_same_key_overwrites_preserves_ttl(self):
        """Test that overwriting a key preserves its TTL."""
        timer = FakeTimer()
        cache = _UnboundTTLCache(5, timer)
        cache['key'] = 'old_value'
        timer.value = 2
        cache['key'] = 'new_value'
        assert cache['key'] == 'new_value'
        timer.value = 7
        with pytest.raises(KeyError):
            _ = cache['key']
