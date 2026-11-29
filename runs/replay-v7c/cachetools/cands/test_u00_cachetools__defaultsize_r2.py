from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import _DefaultSize

class FakeTimer:
    def __init__(self):
        self.time = 0.0
    def time(self):
        return self.time

def test_setitem_with_non_one_value_raises():
    cache = _DefaultSize()
    with pytest.raises(AssertionError):
        cache[1] = 2
    assert len(cache) == 0

def test_setitem_with_one_value_doesnt_raise():
    cache = _DefaultSize()
    cache[1] = 1
    assert len(cache) == 0

def test_getitem_returns_one_always():
    cache = _DefaultSize()
    for i in range(100):
        assert cache[i] == 1

def test_pop_returns_one_always():
    cache = _DefaultSize()
    cache["key"] = 1
    result = cache.pop("key")
    assert result == 1

def test_pop_with_default_returns_same_as_getitem():
    cache = _DefaultSize()
    cache["a"] = 1
    default_val = 42
    popped = cache.pop("a", default_val)
    got = cache["a"]
    assert popped == got

def test_pop_with_no_args_fails():
    cache = _DefaultSize()
    with pytest.raises(TypeError, match="missing 1 required"):
        cache.pop()

def test_pop_with_two_args_works():
    cache = _DefaultSize()
    cache["x"] = 1
    y = cache.pop("x", "default")
    assert y == 1

def test_pop_with_three_args_fails():
    cache = _DefaultSize()
    cache["z"] = 1
    with pytest.raises(TypeError, match="takes 2 positional arguments but 3 were given"):
        cache.pop("z", None, "extra")

def test_setitem_sequence_restores_state_after_pop():
    cache = _DefaultSize()
    cache["first"] = 1
    cache["second"] = 1
    val = cache.pop("first")
    assert val == 1
    assert cache["second"] == 1

def test_differential_random_operations():
    import random
    random.seed(42)
    cache = _DefaultSize()
    keys = [f"key{i}" for i in range(10)]
    values = [random.randint(0, 100) for _ in range(10)]
    expected_values = {}
    
    for k in keys:
        v = random.choice(values)
        try:
            cache[k] = v
        except AssertionError:
            pass
        if k in cache:
            expected_values[k] = 1
    
    for _ in range(50):
        k = random.choice(keys)
        if k in cache:
            d = random.choice([None, "default"])
            try:
                v = cache.pop(k, d)
            except KeyError:
                v = d
            expected_values.pop(k, None)
        else:
            v = random.choice(values)
            cache[k] = v
            expected_values[k] = 1

def test_cross_method_consistency_at_boundary():
    cache = _DefaultSize()
    cache["boundary"] = 1
    # Check that pop returns same value as getitem would have returned
    assert cache.pop("boundary") == cache["boundary"]
    # After pop, key should not be in cache
    assert "boundary" not in cache
    # Setting again should work
    cache["boundary"] = 1
    assert cache["boundary"] == 1