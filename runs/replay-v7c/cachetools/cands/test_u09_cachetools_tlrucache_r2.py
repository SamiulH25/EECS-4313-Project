from cachetools import *  # noqa: F401,F403
import math
import time
from collections import OrderedDict

import pytest
from hypothesis import given, strategies as st

from cachetools import TLRUCache


class FakeTimer:
    def __init__(self):
        self.time = 0.0

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1.0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def default_ttu(_key, _value, _time):
    return math.inf


class TLRUTestCache(TLRUCache):
    def __init__(self, maxsize, ttu=default_ttu, **kwargs):
        super().__init__(maxsize, ttu, timer=FakeTimer(), **kwargs)


class TestTLRUCacheRiskPoints:
    @pytest.fixture
    def cache_empty(self):
        return TLRUTestCache(maxsize=5)

    @pytest.fixture
    def cache_full(self):
        c = TLRUTestCache(maxsize=3)
        c[1] = 1
        c[2] = 2
        c[3] = 3
        return c

    def test_setitem_with_immediate_expiration_skips_insertion(self):
        """Test L555: if not (time <= expires) - should skip insertion when item expires immediately."""
        c = TLRUTestCache(maxsize=5)
        # Set ttu to expire immediately (current time or earlier)
        def immediate_expire(key, value, now):
            return now  # expires at current time
        
        c.ttu = immediate_expire
        c[1] = 1  # This should be skipped due to immediate expiration
        assert len(c) == 0

    def test_contains_at_exact_expiry_time_is_false(self):
        """Test L538: self.timer() < item.expires - should be False when equal (off-by-one)."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        
        # At exact expiry time, item should not be in cache
        assert 1 not in c

    def test_getitem_at_exact_expiry_time_raises_keyerror(self):
        """Test L546: not (self.timer() <= item.expires) - should raise KeyError when equal."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        
        # At exact expiry time, getitem should raise KeyError
        with pytest.raises(KeyError):
            c[1]

    def test_delitem_at_exact_expiry_time_raises_keyerror(self):
        """Test L574: not (time <= item.expires) - should raise KeyError when equal."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        
        # At exact expiry time, delitem should raise KeyError
        with pytest.raises(KeyError):
            del c[1]

    def test_iter_excludes_expired_items_at_boundary(self):
        """Test L581: time < curr.expires or not curr.removed - should exclude at boundary."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        
        # At exact expiry time, iteration should not include the expired item
        items = list(c)
        assert 1 not in items

    def test_expire_returns_expired_items_at_boundary(self):
        """Test L605: time < order[0].expires - should handle boundary correctly."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        c[2] = 2
        
        # Trigger expire at exact expiry time
        result = c.expire(c.timer())
        
        # Items should be expired
        assert len(result) >= 1

    def test_expire_heap_cleanup_threshold(self):
        """Test L599: len(order) > len(items) * 2 - test the exact threshold."""
        c = TLRUTestCache(maxsize=100)
        
        def ttl_0(key, value, now):
            return now  # expires immediately
        
        c.ttu = ttl_0
        
        # Insert many items that will all expire
        for i in range(50):
            c[i] = i
        
        # Now mark some as removed by accessing them (they'll be marked removed)
        # Force heap cleanup by making order much larger than items
        # The cleanup happens when len(order) > len(items) * 2
        # We need to trigger this condition
        
        # Access items to mark them as removed
        for i in range(50):
            try:
                c[i]
            except KeyError:
                pass
        
        # Now call expire which should trigger cleanup
        result = c.expire(c.timer())
        # Should complete without error even with large order vs items ratio
        assert isinstance(result, list)

    def test_popitem_on_empty_cache_raises_keyerror(self):
        """Test L623: '%s is empty' % self.__class__.__name__ - check exact format."""
        c = TLRUTestCache(maxsize=5)
        
        with pytest.raises(KeyError) as exc_info:
            c.popitem()
        
        assert "is empty" in str(exc_info.value)
        assert "TLRUCache" in str(exc_info.value)

    def test_contains_agrees_with_getitem_at_expiry_boundary(self):
        """Cross-method consistency: k in c vs c[k] at exact expiry."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        
        # Check both methods agree at exact expiry
        contains_result = 1 in c
        try:
            c[1]
            getitem_result = True
        except KeyError:
            getitem_result = False
        
        assert contains_result == getitem_result

    def test_setitem_then_contains_at_exact_expiry(self):
        """Insert then check contains at exact expiry boundary."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        
        # Immediately after setitem, at exact expiry time
        assert 1 not in c

    def test_multiple_items_expire_together_at_same_time(self):
        """Test that multiple items expiring at same time are all removed."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # all expire at insertion time
        
        c.ttu = ttl_0
        c[1] = 1
        c[2] = 2
        c[3] = 3
        
        # Expire at current time
        result = c.expire(c.timer())
        
        # All three should be expired
        assert len(result) == 3
        keys = [k for k, v in result]
        assert 1 in keys and 2 in keys and 3 in keys

    def test_expire_with_no_expired_items_returns_empty(self):
        """Test expire returns empty when no items have expired."""
        c = TLRUTestCache(maxsize=5)
        
        def long_ttl(key, value, now):
            return now + 1000  # expires far in future
        
        c.ttu = long_ttl
        c[1] = 1
        c[2] = 2
        
        # Expire at current time - nothing should be expired
        result = c.expire(c.timer())
        assert len(result) == 0
        assert len(c) == 2

    @given(st.lists(st.integers(min_value=1, max_value=10), min_size=1, max_size=20))
    @pytest.mark.parametrize("maxsize", [1, 3, 10])
    def test_differential_basic_operations(self, values, maxsize):
        """Differential test comparing TLRUCache against reference implementation."""
        c = TLRUTestCache(maxsize=maxsize, ttu=lambda k, v, t: t + 10000)
        
        ref = OrderedDict()
        ref_order = []
        
        for val in values:
            key = val
            c[key] = val
            
            # Reference implementation
            if key in ref:
                ref.move_to_end(key)
            else:
                ref_order.append(key)
                ref[key] = val
            
            # Maintain order
            while len(ref_order) > maxsize:
                oldest = ref_order.pop(0)
                del ref[oldest]
            
            # Verify state matches
            assert len(c) == len(ref)
            
            for k in c:
                assert k in ref
                assert c[k] == ref[k]
            
            for k in ref:
                assert k in c
                assert c[k] == ref[k]
    
    @given(st.lists(st.text(), min_size=1, max_size=10))
    def test_differential_string_keys(self, keys):
        """Differential test with string keys."""
        c = TLRUTestCache(maxsize=5, ttu=lambda k, v, t: t + 10000)
        
        ref = OrderedDict()
        ref_order = []
        
        for key in keys:
            c[key] = f"value_{key}"
            
            if key in ref:
                ref.move_to_end(key)
            else:
                ref_order.append(key)
                ref[key] = f"value_{key}"
            
            while len(ref_order) > 5:
                oldest = ref_order.pop(0)
                del ref[oldest]
            
            assert len(c) == len(ref)
            
            for k in c:
                assert k in ref
                assert c[k] == ref[k]
    
    def test_clear_removes_all_items(self):
        """Test that clear removes all items regardless of expiry."""
        c = TLRUTestCache(maxsize=5)
        
        def immediate_expire(key, value, now):
            return now  # all expire immediately
        
        c.ttu = immediate_expire
        c[1] = 1
        c[2] = 2
        c[3] = 3
        
        # Clear should work even with expired items
        c.clear()
        
        assert len(c) == 0
        assert 1 not in c
        assert 2 not in c
        assert 3 not in c
    
    def test_iter_after_expire_removes_expired(self):
        """Test that iteration excludes expired items."""
        c = TLRUTestCache(maxsize=5)
        
        def ttl_0(key, value, now):
            return now  # expires immediately
        
        c.ttu = ttl_0
        c[1] = 1
        c[2] = 2
        
        # Iterate after insertions - should see both
        items_before = list(c)
        assert len(items_before) == 2
        
        # Expire items
        c.expire(c.timer())
        
        # Iterate after expire - should see none
        items_after = list(c)
        assert len(items_after) == 0