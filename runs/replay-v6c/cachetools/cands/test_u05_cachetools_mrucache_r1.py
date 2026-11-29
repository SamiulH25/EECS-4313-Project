from cachetools import MRUCache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st


class ReferenceMRUCache:
    """Reference implementation that tracks access order correctly."""
    
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self.data = {}
        self.order = OrderedDict()  # Most recent at the end
    
    def __setitem__(self, key, value):
        self.data[key] = value
        self.order[key] = True  # Mark as present
    
    def __getitem__(self, key):
        self.order[key] = True
        return self.data[key]
    
    def __delitem__(self, key):
        del self.data[key]
        del self.order[key]
    
    def __contains__(self, key):
        return key in self.data
    
    def __iter__(self):
        return iter(self.data)
    
    def __len__(self):
        return len(self.data)
    
    def popitem(self):
        """Remove and return the (key, value) pair most recently used."""
        try:
            key = next(reversed(self.order.keys()))
        except StopIteration:
            raise KeyError("MRUCache is empty")
        value = self.data.pop(key)
        del self.order[key]
        return key, value
    
    def pop(self, key, default=None):
        if key not in self.data:
            return default
        value = self.data.pop(key)
        del self.order[key]
        return value


def test_init_warning():
    """Test that __init__ issues a deprecation warning."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        cache = MRUCache(maxsize=10)
    assert len(w) == 1
    assert issubclass(w[0].category, DeprecationWarning)
    assert "MRUCache is deprecated" in str(w[0].message)


def test_evict_writes_only_maxsize_2():
    """Test eviction when only writes occur with maxsize=2."""
    cache = MRUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3  # Should evict 1 (oldest insertion)
    
    assert len(cache) == 2
    assert 1 not in cache
    assert 2 in cache
    assert 3 in cache


def test_evict_with_access_maxsize_3():
    """Test eviction when access pattern affects MRU order."""
    cache = MRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Cache full: a,b,c. 'a' is oldest.
    
    # Access 'b' to make it most recently used
    _ = cache['b']
    
    # Now insert 'd', should evict 'a' (still oldest after access to b)
    cache['d'] = 4
    
    assert len(cache) == 3
    assert 'a' not in cache
    assert 'b' in cache
    assert 'c' in cache
    assert 'd' in cache


def test_popitem_returns_most_recently_used():
    """Test that popitem returns the most recently used item."""
    cache = MRUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # 'c' should be most recently used
    key, value = cache.popitem()
    assert key == 'c'
    assert value == 3


def test_popitem_empty_cache():
    """Test popitem on empty cache raises appropriate error."""
    cache = MRUCache(maxsize=2)
    with pytest.raises(KeyError) as excinfo:
        cache.popitem()
    assert "MRUCache is empty" in str(excinfo.value)


def test_update_moves_key_to_front():
    """Test that __update moves accessed key to front (most recent)."""
    cache = MRUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Access 'a' to move it to front
    _ = cache['a']
    
    # Pop items - should get c, b, then a (in reverse of insertion order after update)
    key1, val1 = cache.popitem()
    key2, val2 = cache.popitem()
    key3, val3 = cache.popitem()
    
    assert key1 == 'c'
    assert key2 == 'b'
    assert key3 == 'a'


def test_setitem_updates_order():
    """Test that setting an item updates its position in order."""
    cache = MRUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    
    # Set 'a' again - should move to front
    cache['a'] = 10
    
    # Pop should now return 'b' first (since 'a' was moved to front)
    key, value = cache.popitem()
    assert key == 'b'
    assert value == 2


def test_contains_and_getitem_consistency():
    """Test that k in cache agrees with c[k] success/failure."""
    cache = MRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    
    # Test existing key
    assert ('a' in cache) == True
    try:
        _ = cache['a']
        reachable = True
    except KeyError:
        reachable = False
    assert (cache.get('a') is not None) == reachable
    
    # Test non-existing key
    assert ('c' not in cache) == True
    try:
        _ = cache['c']
        reachable = True
    except KeyError:
        reachable = False
    assert (cache.get('c') is None) == (not reachable)


def test_differential_random_operations(hypothesis_max_examples=50):
    """Differential test comparing MRUCache against reference implementation."""
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_impl(keys):
        mru = MRUCache(maxsize=5)
        ref = ReferenceMRUCache(maxsize=5)
        
        for k in keys:
            v = k * 2
            mru[k] = v
            ref[k] = v
            
            # Check state consistency
            assert len(mru) == len(ref), f"Len mismatch after {k}={v}"
            
            # Try to access items
            for item in list(mru.keys()):
                mru[item]
            
            # Try to pop from both
            while len(mru) > 0 and len(ref) > 0:
                mru_key, mru_val = mru.popitem()
                ref_key, ref_val = ref.popitem()
                
                assert mru_key == ref_key, f"Popitem key mismatch: MRC={mru_key}, Ref={ref_key}"
                assert mru_val == ref_val, f"Popitem value mismatch: MRC={mru_val}, Ref={ref_val}"
        
        # Final states should match
        assert len(mru) == len(ref), f"Final len mismatch: MRC={len(mru)}, Ref={len(ref)}"
        assert set(mru.keys()) == set(ref.keys()), f"Final keys mismatch: MRC={set(mru.keys())}, Ref={set(ref.keys())}"
    
    test_impl()


def test_boundary_maxsize_zero():
    """Test behavior with maxsize=0 (edge case)."""
    cache = MRUCache(maxsize=0)
    cache['a'] = 1
    assert len(cache) == 0
    assert 'a' not in cache
    assert cache.get('a') is None


def test_cross_method_len_consistency():
    """Test that len() agrees with len(list(c)) for various operations."""
    cache = MRUCache(maxsize=10)
    
    # Empty
    assert len(cache) == len(list(cache)) == 0
    
    # After inserts
    cache['a'] = 1
    cache['b'] = 2
    assert len(cache) == len(list(cache)) == 2
    
    # After delete
    del cache['a']
    assert len(cache) == len(list(cache)) == 1
    
    # After popitem
    cache['c'] = 3
    cache.popitem()
    assert len(cache) == len(list(cache)) == 1


def test_default_args_equivalence():
    """Test that omitting default arguments behaves same as passing them."""
    cache1 = MRUCache(maxsize=5)
    cache2 = MRUCache(maxsize=5, getsizeof=None)
    
    cache1['a'] = 1
    cache2['a'] = 1
    
    assert len(cache1) == len(cache2)
    assert cache1['a'] == cache2['a']
    assert cache1.popitem()[1] == cache2.popitem()[1]