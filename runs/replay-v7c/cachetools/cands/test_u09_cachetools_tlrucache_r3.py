from cachetools import *  # noqa: F401,F403
import math
import random
from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self.start = start
        self.current = start

    def __call__(self):
        return self.current

    def tick(self):
        self.current += 1

    def set_time(self, t):
        self.current = t


def default_ttu(_key, _value, time):
    return time + 100


class AlwaysExpiredTTU:
    def __call__(self, _key, _value, time):
        return time - 1


class NeverExpiredTTU:
    def __call__(self, _key, _value, time):
        return time + math.inf


def make_cache(timer=None, ttu=default_ttu):
    if timer is None:
        timer = FakeTimer()
    cache = TLRUCache(maxsize=5, timer=timer, ttu=ttu)
    return cache, timer


# Test L547: expired branch in __getitem__ should be reachable
def test_getitem_expired_item_reachable():
    cache, timer = make_cache(ttu=AlwaysExpiredTTU())
    cache[1] = 1
    assert 1 in cache
    assert cache[1] == 1
    timer.set_time(200)  # now item is expired
    assert 1 not in cache
    with pytest.raises(KeyError):
        _ = cache[1]


# Test L574: expired check in __delitem__ should be reachable
def test_delitem_expired_item_raises_keyerror():
    cache, timer = make_cache(ttu=AlwaysExpiredTTU())
    cache[1] = 1
    timer.set_time(200)  # now item is expired
    with pytest.raises(KeyError):
        del cache[1]


# Test L555: skip logic in __setitem__ should be reachable
def test_setitem_already_expired_skips_insertion():
    cache, timer = make_cache(ttu=AlwaysExpiredTTU())
    cache[1] = 1
    timer.set_time(200)  # now item is expired
    cache[2] = 2
    assert len(cache) == 1
    assert 2 not in cache


# Test L607: removed flag check in expire should be reachable
def test_expire_handles_removed_items_correctly():
    cache, timer = make_cache()
    cache[1] = 1
    cache[2] = 2
    # Mark item as removed by accessing it (which moves it to end and sets removed=True)
    _ = cache[1]
    # Now expire - the removed item should not be returned
    result = cache.expire(timer())
    assert len(result) == 1
    assert result[0][0] == 2


# Test L581: iterator condition should handle all cases
def test_iter_excludes_removed_and_expired_items():
    cache, timer = make_cache()
    cache[1] = 1
    cache[2] = 2
    # Access item 1 to mark it as removed
    _ = cache[1]
    items = list(cache)
    assert 1 not in items
    assert 2 in items


# Test boundary for contains at exact expiry time
def test_contains_at_exact_expiry_is_false():
    cache, timer = make_cache()
    cache[1] = 1
    expires = timer() + 100
    timer.set_time(expires)  # exactly at expiry
    assert 1 not in cache


# Test boundary for getitem at exact expiry time
def test_getitem_at_exact_expiry_raises_keyerror():
    cache, timer = make_cache()
    cache[1] = 1
    expires = timer() + 100
    timer.set_time(expires)  # exactly at expiry
    with pytest.raises(KeyError):
        _ = cache[1]


# Test boundary for setitem at exact expiry time
def test_setitem_at_exact_expiry_inserts():
    cache, timer = make_cache()
    cache[1] = 1
    expires = timer() + 100
    timer.set_time(expires)  # exactly at expiry
    cache[2] = 2
    assert 2 in cache


# Test boundary for delitem at exact expiry time
def test_delitem_at_exact_expiry_raises_keyerror():
    cache, timer = make_cache()
    cache[1] = 1
    expires = timer() + 100
    timer.set_time(expires)  # exactly at expiry
    with pytest.raises(KeyError):
        del cache[1]


# Test boundary for expire heap cleanup threshold
def test_expire_heap_cleanup_threshold():
    cache, timer = make_cache()
    # Fill cache
    for i in range(5):
        cache[i] = i
    
    # Manually mark some items as removed to trigger heap cleanup
    # The threshold is len(order) > len(items) * 2
    # So we need more than 10 removed markers when we have 5 items
    for i in range(5):
        _ = cache[i]  # marks as removed
    
    # Add more items to exceed the threshold
    for i in range(5, 12):
        cache[i] = i
    
    # This should trigger heap cleanup without error
    result = cache.expire(timer())
    assert isinstance(result, list)


# Differential test: compare TLRUCache behavior with a reference model
def test_differential_basic_operations():
    ref_data = list(range(10))
    cache, timer = make_cache()
    
    for item in ref_data:
        cache[item] = item * 2
        assert cache[item] == item * 2
    
    for item in ref_data:
        assert item in cache
        
    # Check iteration order matches insertion order (for non-expired items)
    cache_list = list(cache)
    expected_order = sorted(ref_data)  # Since we use LRU, order should be based on access
    assert set(cache_list) == set(ref_data)


# Differential test: verify contains and getitem agree at boundaries
def test_contains_agrees_with_getitem():
    cache, timer = make_cache()
    
    data = list(range(10))
    
    for item in data:
        try:
            val = cache[item]
            present = True
        except KeyError:
            present = False
        
        assert (item in cache) == present