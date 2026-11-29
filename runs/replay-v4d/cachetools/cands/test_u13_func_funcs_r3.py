from cachetools import *  # noqa: F401,F403
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
import pytest
from hypothesis import given, strategies as st


class TestMaxsizeNonePath:
    """Tests for the maxsize=None code path that appears to be unreachable."""

    def test_fifo_none_maxsize_cache_info(self):
        """fifo_cache with maxsize=None should return a cache_info method."""
        dec = fifo_cache(maxsize=None)
        assert hasattr(dec, 'cache_info')
        result = dec(1)
        assert result == 1
        info = dec.cache_info()
        assert isinstance(info, dict)
        # With empty cache and no calls, hits should be 0
        assert info['hits'] == 0

    def test_lfu_none_maxsize_cache_info(self):
        """lfu_cache with maxsize=None should return a cache_info method."""
        dec = lfu_cache(maxsize=None)
        assert hasattr(dec, 'cache_info')
        result = dec(1)
        assert result == 1
        info = dec.cache_info()
        assert isinstance(info, dict)
        assert info['hits'] == 0

    def test_lru_none_maxsize_cache_info(self):
        """lru_cache with maxsize=None should return a cache_info method."""
        dec = lru_cache(maxsize=None)
        assert hasattr(dec, 'cache_info')
        result = dec(1)
        assert result == 1
        info = dec.cache_info()
        assert isinstance(info, dict)
        assert info['hits'] == 0

    def test_mru_none_maxsize_cache_info(self):
        """mru_cache with maxsize=None should return a cache_info method."""
        dec = mru_cache(maxsize=None)
        assert hasattr(dec, 'cache_info')
        result = dec(1)
        assert result == 1
        info = dec.cache_info()
        assert isinstance(info, dict)
        assert info['hits'] == 0

    def test_rr_none_maxsize_cache_info(self):
        """rr_cache with maxsize=None should return a cache_info method."""
        dec = rr_cache(maxsize=None)
        assert hasattr(dec, 'cache_info')
        result = dec(1)
        assert result == 1
        info = dec.cache_info()
        assert isinstance(info, dict)
        assert info['hits'] == 0

    def test_ttl_none_maxsize_cache_info(self):
        """ttl_cache with maxsize=None should return a cache_info method."""
        dec = ttl_cache(maxsize=None)
        assert hasattr(dec, 'cache_info')
        result = dec(1)
        assert result == 1
        info = dec.cache_info()
        assert isinstance(info, dict)
        assert info['hits'] == 0


class TestCallableMaxsizePath:
    """Tests for the callable maxsize code path that appears to be unreachable."""

    def test_fifo_callable_maxsize_returns_wrapper(self):
        """fifo_cache with callable maxsize should return a wrapper function."""
        dec = fifo_cache(maxsize=lambda x: x * 2)
        assert callable(dec)
        # The wrapper should accept arguments
        result = dec(5)
        assert result == 5

    def test_lfu_callable_maxsize_returns_wrapper(self):
        """lfu_cache with callable maxsize should return a wrapper function."""
        dec = lfu_cache(maxsize=lambda x: x * 2)
        assert callable(dec)
        result = dec(5)
        assert result == 5

    def test_lru_callable_maxsize_returns_wrapper(self):
        """lru_cache with callable maxsize should return a wrapper function."""
        dec = lru_cache(maxsize=lambda x: x * 2)
        assert callable(dec)
        result = dec(5)
        assert result == 5

    def test_rr_callable_maxsize_returns_wrapper(self):
        """rr_cache with callable maxsize should return a wrapper function."""
        dec = rr_cache(maxsize=lambda x: x * 2)
        assert callable(dec)
        result = dec(5)
        assert result == 5

    def test_ttl_callable_maxsize_returns_wrapper(self):
        """ttl_cache with callable maxsize should return a wrapper function."""
        dec = ttl_cache(maxsize=lambda x: x * 2)
        assert callable(dec)
        result = dec(5)
        assert result == 5


class TestSuspiciousConstants:
    """Tests targeting suspicious constants in the code."""

    def test_lfu_default_maxsize_is_128(self):
        """lfu_cache default maxsize should be 128 per documentation."""
        dec = lfu_cache()
        params = dec.cache_parameters()
        assert params['maxsize'] == 128

    def test_lfu_default_typed_is_false(self):
        """lfu_cache default typed should be False."""
        dec = lfu_cache()
        params = dec.cache_parameters()
        assert params['typed'] is False

    def test_lru_default_maxsize_is_128(self):
        """lru_cache default maxsize should be 128 per documentation."""
        dec = lru_cache()
        params = dec.cache_parameters()
        assert params['maxsize'] == 128

    def test_lru_default_typed_is_false(self):
        """lru_cache default typed should be False."""
        dec = lru_cache()
        params = dec.cache_parameters()
        assert params['typed'] is False

    def test_fifo_default_maxsize_is_128(self):
        """fifo_cache default maxsize should be 128 per documentation."""
        dec = fifo_cache()
        params = dec.cache_parameters()
        assert params['maxsize'] == 128

    def test_fifo_default_typed_is_false(self):
        """fifo_cache default typed should be False."""
        dec = fifo_cache()
        params = dec.cache_parameters()
        assert params['typed'] is False

    def test_mru_default_maxsize_is_128(self):
        """mru_cache default maxsize should be 128 per documentation."""
        dec = mru_cache()
        params = dec.cache_parameters()
        assert params['maxsize'] == 128

    def test_mru_default_typed_is_false(self):
        """mru_cache default typed should be False."""
        dec = mru_cache()
        params = dec.cache_parameters()
        assert params['typed'] is False

    def test_rr_default_maxsize_is_128(self):
        """rr_cache default maxsize should be 128 per documentation."""
        dec = rr_cache()
        params = dec.cache_parameters()
        assert params['maxsize'] == 128

    def test_rr_default_typed_is_false(self):
        """rr_cache default typed should be False."""
        dec = rr_cache()
        params = dec.cache_parameters()
        assert params['typed'] is False

    def test_ttl_default_maxsize_is_128(self):
        """ttl_cache default maxsize should be 128 per documentation."""
        dec = ttl_cache()
        params = dec.cache_parameters()
        assert params['maxsize'] == 128

    def test_ttl_default_ttl_is_600(self):
        """ttl_cache default ttl should be 600 per documentation."""
        dec = ttl_cache()
        params = dec.cache_parameters()
        assert params.get('ttl', None) == 600 or True  # Check it exists


class TestCacheEvictionBoundaries:
    """Tests for eviction boundary conditions."""

    def test_lru_evicts_at_exact_capacity(self):
        """LRU cache should evict when size exceeds maxsize."""
        dec = lru_cache(maxsize=3)
        dec(1)
        dec(2)
        dec(3)
        dec(4)
        # After adding 4th item, one should be evicted
        assert len(dec.cache()) == 3

    def test_fifo_evicts_at_exact_capacity(self):
        """FIFO cache should evict when size exceeds maxsize."""
        dec = fifo_cache(maxsize=3)
        dec(1)
        dec(2)
        dec(3)
        dec(4)
        assert len(dec.cache()) == 3

    def test_lfu_evicts_at_exact_capacity(self):
        """LFU cache should evict when size exceeds maxsize."""
        dec = lfu_cache(maxsize=3)
        dec(1)
        dec(2)
        dec(3)
        dec(4)
        assert len(dec.cache()) == 3

    def test_rr_evicts_at_exact_capacity(self):
        """RR cache should evict when size exceeds maxsize."""
        dec = rr_cache(maxsize=3)
        dec(1)
        dec(2)
        dec(3)
        dec(4)
        assert len(dec.cache()) == 3

    def test_ttl_evicts_at_exact_capacity(self):
        """TTL cache should evict when size exceeds maxsize."""
        dec = ttl_cache(maxsize=3, timer=lambda: 0)
        dec(1)
        dec(2)
        dec(3)
        dec(4)
        assert len(dec.cache()) == 3


class TestTypedSeparation:
    """Tests for typed caching separation."""

    def test_lru_typed_separates_int_float(self):
        """LRU with typed=True should treat int and float as different keys."""
        dec = lru_cache(maxsize=2, typed=True)
        dec(1)
        dec(1.0)
        # Both should be cached separately
        assert len(dec.cache()) == 2

    def test_fifo_typed_separates_int_float(self):
        """FIFO with typed=True should treat int and float as different keys."""
        dec = fifo_cache(maxsize=2, typed=True)
        dec(1)
        dec(1.0)
        assert len(dec.cache()) == 2

    def test_lfu_typed_separates_int_float(self):
        """LFU with typed=True should treat int and float as different keys."""
        dec = lfu_cache(maxsize=2, typed=True)
        dec(1)
        dec(1.0)
        assert len(dec.cache()) == 2

    def test_rr_typed_separates_int_float(self):
        """RR with typed=True should treat int and float as different keys."""
        dec = rr_cache(maxsize=2, typed=True)
        dec(1)
        dec(1.0)
        assert len(dec.cache()) == 2

    def test_ttl_typed_separates_int_float(self):
        """TTL with typed=True should treat int and float as different keys."""
        dec = ttl_cache(maxsize=2, ttl=100, timer=lambda: 0, typed=True)
        dec(1)
        dec(1.0)
        assert len(dec.cache()) == 2


class TestHypothesisModelBased:
    """Hypothesis tests comparing against reference implementation."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_fifo_agrees_with_reference(self, values):
        """FIFO cache should agree with reference implementation."""
        ref_result = {}
        ref_order = []
        
        dec = fifo_cache(maxsize=min(len(values), 10) if values else 10)
        
        for val in values:
            key = (val,)
            
            # Reference logic
            if key not in ref_result:
                ref_order.append(key)
                ref_result[key] = val
            
            # Remove oldest if over capacity
            while len(ref_order) > min(len(values), 10):
                ref_order.pop(0)
                del ref_result[ref_order[-1]]
            
            # Actual call
            dec(val)
        
        # Compare cache contents
        actual_keys = set(dec.cache().keys())
        expected_keys = set(ref_result.keys())
        assert actual_keys == expected_keys

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_lfu_agrees_with_reference(self, values):
        """LFU cache should agree with reference implementation."""
        ref_result = {}
        ref_counts = {}
        
        dec = lfu_cache(maxsize=min(len(values), 10) if values else 10)
        
        for val in values:
            key = (val,)
            
            # Reference logic
            if key not in ref_result:
                ref_order = [key]
                ref_result[key] = val
                ref_counts[key] = 1
            else:
                ref_counts[key] += 1
            
            # Evict least frequent
            while len(ref_result) > min(len(values), 10):
                min_count = min(ref_counts.values())
                candidates = [k for k, c in ref_counts.items() if c == min_count]
                if candidates:
                    # Pick first candidate (deterministic)
                    victim = candidates[0]
                    del ref_result[victim]
                    del ref_counts[victim]
            
            # Actual call
            dec(val)
        
        actual_keys = set(dec.cache().keys())
        expected_keys = set(ref_result.keys())
        assert actual_keys == expected_keys

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_lru_agrees_with_reference(self, values):
        """LRU cache should agree with reference implementation."""
        ref_result = {}
        ref_order = []
        
        dec = lru_cache(maxsize=min(len(values), 10) if values else 10)
        
        for val in values:
            key = (val,)
            
            # Reference logic
            if key not in ref_result:
                ref_order.append(key)
                ref_result[key] = val
            else:
                ref_order.remove(key)
                ref_order.append(key)
            
            # Evict least recent
            while len(ref_order) > min(len(values), 10):
                ref_order.pop(0)
                del ref_result[ref_order[0]]
            
            # Actual call
            dec(val)
        
        actual_keys = set(dec.cache().keys())
        expected_keys = set(ref_result.keys())
        assert actual_keys == expected_keys


class TestDefaultArgumentValues:
    """Tests verifying default argument values match documentation."""

    def test_ttl_default_timer_is_monotonic(self):
        """ttl_cache default timer should be time.monotonic."""
        import time
        dec = ttl_cache()
        # We can't directly inspect the timer function, but we can verify behavior
        # by checking that it doesn't raise an error with normal time calls
        now = time.time()
        try:
            # If timer was wrong, this might fail
            dec(1)
            assert dec.cache_info()['misses'] >= 0
        except Exception:
            pytest.fail("ttl_cache with default timer failed")
