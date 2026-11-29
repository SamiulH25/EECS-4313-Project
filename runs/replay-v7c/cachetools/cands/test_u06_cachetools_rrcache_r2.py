from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import random

from cachetools import RRCache


# Reference model for differential testing
class RefRRCache:
    """Reference implementation of RR cache using a list and random.choice."""
    def __init__(self, maxsize, choice_func):
        self.maxsize = maxsize
        self._data = {}
        self._keys = []  # List of keys in insertion order (but we'll shuffle on pop)
        self._choice = choice_func

    def __setitem__(self, key, value):
        if key in self._data:
            self._data[key] = value
            return
        if len(self._data) >= self.maxsize:
            self._evict()
        self._data[key] = value
        self._keys.append(key)

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._data[key] = None  # Mark as accessed/updated
        return self._data[key]

    def __delitem__(self, key):
        del self._data[key]
        self._keys.remove(key)

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data.keys())

    def __len__(self):
        return len(self._data)

    def popitem(self):
        try:
            idx = random.randint(0, len(self._keys) - 1)
            key = self._keys.pop(idx)
            value = self._data.pop(key)
            return key, value
        except IndexError:
            raise KeyError("RRCache is empty") from None

    def _evict(self):
        while len(self._data) >= self.maxsize:
            try:
                self.popitem()
            except KeyError:
                break


@pytest.mark.parametrize("maxsize", [0, 1, 2, 5, 10])
def test_popitem_empty_raises_keyerror_with_correct_type(maxsize):
    """Test that popitem on empty cache raises KeyError with correct exception type."""
    cache = RRCache(maxsize=maxsize)
    with pytest.raises(KeyError) as exc_info:
        cache.popitem()
    assert isinstance(exc_info.value, KeyError)
    # Verify the error message contains the class name correctly
    assert "RRCache" in str(exc_info.value) or "RRCache" in str(exc_info.value)


@given(st.integers(min_value=-10, max_value=10), st.integers(min_value=0, max_value=10))
def test_popitem_returns_tuple_of_key_and_value(key, value):
    """Test that popitem returns a tuple (key, value) pair."""
    cache = RRCache(maxsize=5, choice=random.choice)
    cache[key] = value
    result = cache.popitem()
    assert isinstance(result, tuple)
    assert len(result) == 2
    assert result[0] == key
    assert result[1] == value


def test_popitem_removes_item_from_cache():
    """Test that popitem removes the item from the cache."""
    cache = RRCache(maxsize=3, choice=random.choice)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    key, val = cache.popitem()
    assert key in ['a', 'b', 'c']
    assert val in [1, 2, 3]
    assert key not in cache
    assert len(cache) == 2


def test_popitem_does_not_raise_on_partial_eviction():
    """Test that popitem doesn't raise when cache has items but eviction needed."""
    cache = RRCache(maxsize=1, choice=lambda x: x[0] if x else None)
    cache['a'] = 1
    # Evict 'a'
    cache.popitem()
    # Now add new item
    cache['b'] = 2
    # Should be able to pop again
    key, val = cache.popitem()
    assert key == 'b'
    assert val == 2


@given(st.lists(st.integers(), min_size=1, max_size=5))
@st.composite
def test_random_selection_equivalence(draw):
    """Test that RRCache's random selection matches reference behavior."""
    ref_keys = draw(st.lists(st.integers(), min_size=1, max_size=5))
    
    # Create both caches with same data
    ref_cache = RefRRCache(maxsize=10, choice_func=random.choice)
    real_cache = RRCache(maxsize=10, choice=random.choice)
    
    for k in ref_keys:
        ref_cache[k] = k * 10
        real_cache[k] = k * 10
    
    # Pop all items from both caches
    ref_items = []
    real_items = []
    
    while len(ref_cache) > 0:
        ref_items.append(ref_cache.popitem())
    
    while len(real_cache) > 0:
        real_items.append(real_cache.popitem())
    
    # Both should have popped the same number of items
    assert len(ref_items) == len(real_items)
    # The set of keys popped should be the same
    assert {k for k, v in ref_items} == {k for k, v in real_items}


def test_choice_property_returns_stored_function():
    """Test that the choice property returns the function passed to __init__."""
    my_choice = lambda x: x[0] if x else None
    cache = RRCache(maxsize=5, choice=my_choice)
    assert cache.choice is my_choice


def test_init_custom_choice_is_used_in_eviction():
    """Test that custom choice function is actually used during eviction."""
    called_with = []
    def tracking_choice(seq):
        called_with.append(seq.copy())
        return seq[0] if seq else None
    
    cache = RRCache(maxsize=2, choice=tracking_choice)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Triggers eviction
    
    assert len(called_with) > 0
    # The choice function should have been called with a non-empty sequence
    assert len(called_with[-1]) > 0


def test_maxsize_zero_no_items_can_be_added_or_popped():
    """Test that maxsize=0 cache cannot hold any items."""
    cache = RRCache(maxsize=0, choice=random.choice)
    assert len(cache) == 0
    
    # Adding an item should evict immediately (nothing to keep)
    cache['x'] = 1
    assert len(cache) == 0
    
    # Popping from empty should raise
    with pytest.raises(KeyError):
        cache.popitem()


def test_popitem_sequence_length_matches_cache_len():
    """Test that popitem can be called exactly len(cache) times before raising."""
    cache = RRCache(maxsize=5, choice=random.choice)
    for i in range(5):
        cache[i] = i
    
    assert len(cache) == 5
    
    # Should be able to pop 5 times
    for _ in range(5):
        cache.popitem()
    
    assert len(cache) == 0
    
    # Sixth pop should raise
    with pytest.raises(KeyError):
        cache.popitem()


def test_multiple_popitems_reduce_size_correctly():
    """Test that multiple popitem calls reduce size correctly."""
    cache = RRCache(maxsize=10, choice=random.choice)
    for i in range(10):
        cache[i] = i * 2
    
    initial_size = len(cache)
    num_pops = 7
    
    for _ in range(num_pops):
        cache.popitem()
    
    expected_size = initial_size - num_pops
    assert len(cache) == expected_size
    assert all(k not in cache for k in range(10) if k < 10 - num_pops is False)


def test_popitem_with_string_keys():
    """Test that popitem works correctly with string keys."""
    cache = RRCache(maxsize=3, choice=random.choice)
    cache['apple'] = 1
    cache['banana'] = 2
    cache['cherry'] = 3
    
    popped_keys = []
    for _ in range(3):
        key, _ = cache.popitem()
        popped_keys.append(key)
    
    assert len(popped_keys) == 3
    assert set(popped_keys) == {'apple', 'banana', 'cherry'}


def test_popitem_preserves_remaining_items():
    """Test that popitem preserves remaining items in the cache."""
    cache = RRCache(maxsize=5, choice=random.choice)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4
    cache['e'] = 5
    
    # Pop some items
    cache.popitem()
    cache.popitem()
    
    # Remaining items should still be accessible
    assert len(cache) == 3
    assert cache['a'] in (1, 2, 3, 4, 5)
    assert cache['b'] in (1, 2, 3, 4, 5)
    assert cache['c'] in (1, 2, 3, 4, 5)
    assert cache['d'] in (1, 2, 3, 4, 5)
    assert cache['e'] in (1, 2, 3, 4, 5)


def test_popitem_consistency_with_contains():
    """Test that items returned by popitem are no longer in cache."""
    cache = RRCache(maxsize=5, choice=random.choice)
    cache['x'] = 100
    
    key, val = cache.popitem()
    assert key not in cache
    assert val == 100
