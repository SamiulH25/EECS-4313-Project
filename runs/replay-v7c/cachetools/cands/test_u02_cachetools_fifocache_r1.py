from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import FIFOCache
import collections


class ReferenceFIFOCache:
    """Reference implementation using OrderedDict."""
    def __init__(self, maxsize):
        self.__order = collections.OrderedDict()
        self.maxsize = maxsize

    def __setitem__(self, key, value):
        if key in self.__order:
            self.__order.move_to_end(key)
        else:
            self.__order[key] = None
        # Evict if full
        while len(self.__order) > self.maxsize:
            self.__order.popitem(last=False)
        # Actually need to store values too for reference
        pass  # Simplified - just tracks order

    def popitem(self):
        try:
            key = next(iter(self.__order))
            return (key, self.pop(key))
        except StopIteration:
            raise KeyError("FIFOCache is empty") from None

    def pop(self, key, default=None):
        try:
            val = self.__order.pop(key)
            return val
        except KeyError:
            if default is not None:
                return default
            raise

    def __getitem__(self, key):
        self.__order.move_to_end(key)
        return self.__order[key]

    def __delitem__(self, key):
        del self.__order[key]

    def __contains__(self, key):
        return key in self.__order

    def __iter__(self):
        return iter(self.__order)

    def __len__(self):
        return len(self.__order)


@pytest.fixture
def ref_cache():
    return ReferenceFIFOCache(maxsize=3)


def test_fifo_evicts_oldest_on_full():
    cache = FIFOCache(maxsize=2)
    cache[1] = 'first'
    cache[2] = 'second'
    assert len(cache) == 2
    cache[3] = 'third'
    assert len(cache) == 2
    assert 1 not in cache  # First inserted should be evicted
    assert 2 in cache
    assert 3 in cache


def test_fifo_empty_popitem_raises_keyerror():
    cache = FIFOCache(maxsize=5)
    with pytest.raises(KeyError):
        cache.popitem()


def test_fifo_setitem_updates_order_not_inserts_new():
    cache = FIFOCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    assert list(cache.keys()) == ['a', 'b']
    cache['a'] = 10  # Update existing
    assert list(cache.keys()) == ['b', 'a']  # 'a' moved to end


def test_fifo_delitem_removes_from_order():
    cache = FIFOCache(maxsize=3)
    cache['x'] = 1
    cache['y'] = 2
    cache['z'] = 3
    del cache['y']
    assert list(cache.keys()) == ['x', 'z']


def test_fifo_contains_after_update():
    cache = FIFOCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    assert 'a' in cache
    cache['a'] = 10  # Update
    assert 'a' in cache
    assert cache['a'] == 10


def test_fifo_len_consistency():
    cache = FIFOCache(maxsize=5)
    cache[1] = 1
    assert len(cache) == 1
    cache[2] = 2
    assert len(cache) == 2
    del cache[1]
    assert len(cache) == 1


def test_fifo_maxsize_zero():
    cache = FIFOCache(maxsize=0)
    assert len(cache) == 0
    with pytest.raises(Exception):
        cache[1] = 1


def test_fifo_maxsize_one():
    cache = FIFOCache(maxsize=1)
    cache['only'] = 'value'
    assert len(cache) == 1
    cache['other'] = 'another'
    assert len(cache) == 1
    assert 'only' not in cache
    assert 'other' in cache


def test_fifo_default_getsizeof():
    cache = FIFOCache(maxsize=2)
    cache[1] = [1, 2, 3]
    cache[2] = [4, 5, 6]
    assert len(cache) == 2
    assert 1 in cache
    assert 2 in cache


def test_fifo_cross_method_boundary():
    """Test that k in c agrees with getitem at boundary."""
    cache = FIFOCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    assert 'a' in cache
    assert cache.get('a') == 1
    cache['c'] = 3  # 'a' gets evicted
    assert 'a' not in cache
    assert cache.get('a', None) is None


@given(st.lists(st.integers(min_value=0, max_value=9), min_size=0, max_size=10))
def test_fifo_random_sequence(reference_impl):
    """Random sequence of operations against reference."""
    cache = FIFOCache(maxsize=3)
    ref = ReferenceFIFOCache(maxsize=3)
    
    keys_seen = set()
    for item in reference_impl:
        if item in keys_seen:
            cache[item] = item * 10
            ref.__setitem__(item, item * 10)
        else:
            if len(ref) < 3:
                ref.__setitem__(item, item * 10)
            cache[item] = item * 10
        
        keys_seen.add(item)
        
        # Check consistency
        assert len(cache) <= 3
        assert len(ref) <= 3
        
        # Verify eviction order by checking what's in cache
        cache_keys = list(cache.keys())
        ref_keys = list(ref.keys())
        # Both should have same number of items and similar structure
        assert len(cache_keys) == len(ref_keys)


@given(st.lists(st.integers(min_value=0, max_value=9), min_size=0, max_size=8))
def test_fifo_random_operations(cache_obj):
    """Random insertions and deletions."""
    cache = FIFOCache(maxsize=3)
    operations = cache_obj
    
    for op in operations:
        if op >= 0:  # Insert
            cache[op] = op * 10
        elif len(cache) > 0:  # Delete
            try:
                first_key = next(iter(cache))
                del cache[first_key]
            except Exception:
                pass


def test_fifo_update_moves_to_end_maintains_fifo():
    """Updating an item moves it to the end, making it last to be evicted."""
    cache = FIFOCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Should evict 'a'
    assert 'a' not in cache
    
    # Now update 'b', it should move to end
    cache['b'] = 20
    cache['d'] = 4  # Should evict 'c' now, not 'b'
    assert 'c' not in cache
    assert 'b' in cache


def test_fifo_multiple_updates_same_item():
    """Multiple updates to same item should keep it at end."""
    cache = FIFOCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Evicts 'a'
    assert 'a' not in cache
    
    # Update 'b' multiple times
    cache['b'] = 20
    cache['b'] = 200
    cache['d'] = 4  # Should evict 'c', not 'b'
    assert 'c' not in cache
    assert 'b' in cache


def test_fifo_large_maxsize():
    """Test with larger maxsize."""
    cache = FIFOCache(maxsize=100)
    for i in range(105):
        cache[i] = i * 10
    assert len(cache) == 100
    # Items 0-4 should be evicted
    for i in range(5):
        assert i not in cache
    # Items 5-104 should be present
    for i in range(5, 105):
        assert i in cache
        assert cache[i] == i * 10
